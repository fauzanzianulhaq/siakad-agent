import hashlib
import json
import math
import os
import re
from collections import Counter
from typing import Dict, List, Tuple

import torch
import torch.nn.functional as F
from transformers import AutoModel, AutoModelForQuestionAnswering, AutoTokenizer

STOPWORDS_ID = {
    "yang", "yg", "dan", "di", "ke", "dari", "untuk", "buat", "pada", "dengan",
    "atau", "ini", "itu", "apa", "bagaimana", "gimana", "gmn", "kapan", "berapa",
    "siapa", "dimana", "apakah", "bisa", "boleh", "saya", "aku", "gue", "gw",
    "mau", "ingin", "pengen", "cara", "syarat", "kalau", "kalo", "jika", "adalah",
    "dalam", "oleh", "sebagai", "tersebut", "ya", "nya", "kah", "dong", "sih",
    "nih", "min", "pak", "bu", "kak", "tahu", "tau", "kaya", "kayak", "seperti",
    "tolong", "coba", "jelasin", "info", "tentang", "soal", "seputar",
    "tidak", "nggak", "gak", "ga", "gk", "belum", "kurang", "untuknya", "nya"
}

# Normalisasi typo, singkatan, dan frasa sehari-hari mahasiswa ke istilah dokumen kampus
PHRASE_SYNONYMS = {
    r"\bpenyesuaikan\b": "penyesuaian",
    r"\bnyesuain\b": "penyesuaian",
    r"\bawal masuk kuliah\b": "awal perkuliahan mulai perkuliahan jadwal perkuliahan",
    r"\bmasuk kuliah\b": "awal perkuliahan mulai perkuliahan jadwal perkuliahan",
    r"\bmulai kuliah\b": "awal perkuliahan mulai perkuliahan jadwal perkuliahan",
    r"\bkp\b": "kerja praktik",
    r"\bkolo\b": "kolokium",
    r"\bmuna\b": "munaqosah",
    r"\bsempro\b": "seminar proposal",
    r"\bdaftar wisuda\b": "pendaftaran wisuda pelaksanaan wisuda",
    r"\bcuti berapa hari\b": "cuti berapa lama maksimal semester batas waktu cuti",
}
def _load_pretrained_compat(loader_fn, model_name: str):
    """Muat model Hugging Face dengan aman di PyTorch 2.6+ (termasuk checkpoint lama < PyTorch 1.6)."""
    try:
        return loader_fn(model_name, use_safetensors=True)
    except Exception:
        pass

    orig_torch_load = torch.load

    def _compat_torch_load(*args, **kwargs):
        kwargs["weights_only"] = False
        kwargs.pop("mmap", None)
        return orig_torch_load(*args, **kwargs)

    torch.load = _compat_torch_load
    try:
        return loader_fn(model_name)
    finally:
        torch.load = orig_torch_load


class AcademicSOPNavigatorAgent:
    """
    Academic Rules & SOP Navigator Agent (100% Non-GenAI / Discriminative Transformers).
    - Semantic Router : indobenchmark/indobert-base-p1 (Dual-View + Lexical Stemming + Auto-Cache)
    - Extractive QA   : Rifky/Indobert-QA (Top-K Span Reading + QA Reranking)
    """

    def __init__(
        self,
        kb_path: str = "data/knowledge_base_sop.json",
        cache_path: str = "data/kb_embeddings_cache.pt",
        similarity_threshold: float = 0.50,
        ambiguity_margin: float = 0.03,
        use_hybrid: bool = True,
    ):
        self.kb_path = kb_path
        self.cache_path = cache_path
        self.similarity_threshold = similarity_threshold
        self.ambiguity_margin = ambiguity_margin
        self.use_hybrid = use_hybrid

        self.encoder_model_name = "indobenchmark/indobert-base-p1"
        self.qa_model_name = "Rifky/Indobert-QA"

        self.kb = self._load_knowledge_base(kb_path)

        # Load IndoBERT Encoder (Semantic Router)
        self.tokenizer = AutoTokenizer.from_pretrained(self.encoder_model_name)
        self.encoder = _load_pretrained_compat(
            AutoModel.from_pretrained, self.encoder_model_name
        )
        self.encoder.eval()

        # Load IndoBERT Extractive QA
        self.qa_tokenizer = AutoTokenizer.from_pretrained(self.qa_model_name)
        self.qa_model = _load_pretrained_compat(
            AutoModelForQuestionAnswering.from_pretrained, self.qa_model_name
        )
        self.qa_model.eval()

        # Dual-view text
        self.intent_texts = [
            f"{item['kategori']}. {item.get('intent_desc', '')}"
            for item in self.kb
        ]
        self.corpus_texts = [
            f"{item['kategori']}. {item.get('intent_desc', '')}. {item['context']}"
            for item in self.kb
        ]

        # Muat embedding dari cache lokal jika KB belum berubah (loading ~5 detik)
        self.intent_embeddings, self.kb_embeddings = self._load_or_build_embeddings()
        self._build_lexical_index(self.intent_texts, self.corpus_texts)

    def _load_knowledge_base(self, kb_path: str) -> List[Dict]:
        if not os.path.exists(kb_path):
            raise FileNotFoundError(
                f"File Knowledge Base tidak ditemukan di '{kb_path}'. "
                "Jalankan 'python scripts/build_kb_from_pdf.py' terlebih dahulu."
            )
        with open(kb_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list) or len(data) == 0:
            raise ValueError("Isi knowledge_base_sop.json harus berupa list SOP yang tidak kosong.")
        return data

    def _compute_kb_hash(self) -> str:
        with open(self.kb_path, "rb") as f:
            content_hash = hashlib.md5(f.read()).hexdigest()
        return f"{content_hash}_{self.encoder_model_name}"

    def _load_or_build_embeddings(self) -> Tuple[torch.Tensor, torch.Tensor]:
        kb_hash = self._compute_kb_hash()
        if os.path.exists(self.cache_path):
            try:
                cached = torch.load(self.cache_path, map_location="cpu", weights_only=False)
                if cached.get("kb_hash") == kb_hash:
                    return cached["intent_embeddings"], cached["kb_embeddings"]
            except Exception:
                pass

        intent_emb = self.encode_mean_pooling(self.intent_texts)
        kb_emb = self.encode_mean_pooling(self.corpus_texts)

        os.makedirs(os.path.dirname(self.cache_path), exist_ok=True)
        torch.save(
            {
                "kb_hash": kb_hash,
                "intent_embeddings": intent_emb,
                "kb_embeddings": kb_emb,
            },
            self.cache_path,
        )
        return intent_emb, kb_emb

    @staticmethod
    def normalize_query(text: str) -> str:
        """Memperbaiki typo umum & memperluas singkatan kampus."""
        normalized = text.lower().strip()
        for pattern, replacement in PHRASE_SYNONYMS.items():
            normalized = re.sub(pattern, replacement, normalized)
        return normalized

    @staticmethod
    def _light_stem_id(word: str) -> str:
        """Stemming ringan Bahasa Indonesia agar variasi imbuhan tetap cocok."""
        w = word.lower()
        if len(w) <= 4:
            return w
        # Hapus akhiran umum
        for suf in ("kannya", "annya", "nya", "kan", "an", "i"):
            if w.endswith(suf) and len(w) - len(suf) >= 4:
                w = w[: -len(suf)]
                break
        # Hapus awalan umum
        for pref in ("penye", "menye", "peng", "meng", "peny", "meny", "pemb", "memb", "pend", "mend", "per", "ber", "ter", "pen", "men", "pem", "mem", "pe", "me", "di"):
            if w.startswith(pref) and len(w) - len(pref) >= 4:
                w = w[len(pref) :]
                break
        return w

    @classmethod
    def _tokenize_keywords(cls, text: str) -> List[str]:
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        result = []
        for t in tokens:
            if len(t) > 1 and t not in STOPWORDS_ID:
                result.append(t)
                stem = cls._light_stem_id(t)
                if stem != t and len(stem) >= 4:
                    result.append(stem)
        return result

    def _build_lexical_index(self, intent_docs: List[str], full_docs: List[str]):
        self.intent_doc_tokens = [set(self._tokenize_keywords(d)) for d in intent_docs]
        self.doc_tokens = [set(self._tokenize_keywords(d)) for d in full_docs]
        num_docs = len(full_docs)
        df = Counter()
        for tokens in self.doc_tokens:
            for term in tokens:
                df[term] += 1
        self.idf = {
            term: math.log((num_docs + 1) / (freq + 1)) + 1.0
            for term, freq in df.items()
        }

    def _compute_lexical_scores(self, query: str, token_sets: List[set] = None) -> List[float]:
        target_sets = self.doc_tokens if token_sets is None else token_sets
        raw_words = [
            t for t in re.findall(r"[a-z0-9]+", query.lower())
            if len(t) > 1 and t not in STOPWORDS_ID
        ]
        if not raw_words:
            return [0.0] * len(self.kb)

        word_variants = []
        for w in set(raw_words):
            stem = self._light_stem_id(w)
            weight = max(self.idf.get(w, 1.0), self.idf.get(stem, 1.0))
            word_variants.append((w, stem, weight))

        max_possible = sum(weight for _, _, weight in word_variants)
        scores = []
        for d_set in target_sets:
            matched_weight = 0.0
            for w, stem, weight in word_variants:
                if w in d_set or stem in d_set:
                    matched_weight += weight
            scores.append(matched_weight / max(max_possible, 1e-9))
        return scores

    def encode_mean_pooling(self, texts: List[str], batch_size: int = 16) -> torch.Tensor:
        all_embeddings = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            encoded = self.tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=256,
                return_tensors="pt",
            )
            with torch.no_grad():
                outputs = self.encoder(**encoded)

            token_embeddings = outputs.last_hidden_state
            attention_mask = (
                encoded["attention_mask"]
                .unsqueeze(-1)
                .expand(token_embeddings.size())
                .float()
            )
            sum_embeddings = torch.sum(token_embeddings * attention_mask, dim=1)
            sum_mask = torch.clamp(attention_mask.sum(dim=1), min=1e-9)
            mean_pooled = sum_embeddings / sum_mask
            all_embeddings.append(F.normalize(mean_pooled, p=2, dim=1))
        return torch.cat(all_embeddings, dim=0)

    @staticmethod
    def clean_qa_span(text: str) -> str:
        if not text:
            return ""
        text = re.sub(r"(\d)\s*\.\s*(\d)", r"\1.\2", text)
        text = re.sub(r"(\d)\s*,\s*(\d)", r"\1,\2", text)
        text = re.sub(r"\s+([.,?!;:%\)])", r"\1", text)
        text = re.sub(r"\(\s+", "(", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text.strip(" ,;:-")

    @staticmethod
    def expand_to_sentence(context: str, answer_span: str) -> str:
        """Mengambil 1 kalimat utuh tempat span ditemukan agar jawaban prosedural lebih jelas."""
        if not answer_span or len(answer_span) < 2:
            return ""
        sentences = re.split(r"(?<=[.!?])\s+", context)
        low_span = answer_span.lower()
        for sent in sentences:
            if low_span in sent.lower():
                return sent.strip()
        return answer_span

    @staticmethod
    def highlight_answer_in_context(context: str, answer_span: str) -> str:
        if not answer_span or len(answer_span) < 2:
            return context
        pattern = re.compile(re.escape(answer_span), re.IGNORECASE)
        return pattern.sub(lambda m: f"**:blue-background[{m.group(0)}]**", context, count=1)

    def extract_answer_span(self, question: str, context: str) -> Tuple[str, float]:
        inputs = self.qa_tokenizer(
            question,
            context,
            truncation=True,
            max_length=384,
            return_tensors="pt",
        )
        with torch.no_grad():
            outputs = self.qa_model(**inputs)

        start_probs = torch.softmax(outputs.start_logits, dim=-1)[0]
        end_probs = torch.softmax(outputs.end_logits, dim=-1)[0]

        sep_positions = (
            inputs["input_ids"][0] == self.qa_tokenizer.sep_token_id
        ).nonzero(as_tuple=True)[0]
        context_start = int(sep_positions[0].item()) + 1 if len(sep_positions) > 0 else 1
        context_end = int(sep_positions[1].item()) if len(sep_positions) > 1 else len(start_probs) - 1

        best_score = -1.0
        best_start, best_end = context_start, context_start

        for s in range(context_start, context_end):
            for e in range(s, min(s + 40, context_end)):
                score = float(start_probs[s].item() * end_probs[e].item())
                if score > best_score:
                    best_score = score
                    best_start, best_end = s, e

        answer_ids = inputs["input_ids"][0][best_start : best_end + 1]
        raw_answer = self.qa_tokenizer.decode(answer_ids, skip_special_tokens=True)
        clean_answer = self.clean_qa_span(raw_answer)
        confidence = float((start_probs[best_start].item() + end_probs[best_end].item()) / 2.0)
        return clean_answer, confidence

    def inspect_tokenization(self, sentence: str) -> Dict:
        subword_tokens = self.tokenizer.tokenize(sentence)
        encoded = self.tokenizer(sentence, return_tensors="pt")
        input_ids = encoded["input_ids"][0].tolist()
        attn_mask = encoded["attention_mask"][0].tolist()
        all_tokens = self.tokenizer.convert_ids_to_tokens(input_ids)

        rows = []
        for idx, (tok, tid, mask) in enumerate(zip(all_tokens, input_ids, attn_mask)):
            if tok in ["[CLS]", "[SEP]", "[PAD]"]:
                ttype = "Special Token"
            elif tok.startswith("##"):
                ttype = "Subword (Imbuhan/Potongan)"
            else:
                ttype = "Root / Whole Word"
            rows.append(
                {
                    "No": idx,
                    "Token WordPiece": tok,
                    "Vocab ID": tid,
                    "Attention Mask": mask,
                    "Tipe Token": ttype,
                }
            )
        return {
            "subword_count": len(subword_tokens),
            "total_count": len(all_tokens),
            "tokens": all_tokens,
            "table": rows,
        }

    def run_agent(
        self,
        student_query: str,
        threshold: float = None,
        use_hybrid: bool = None,
        top_k: int = 4,
    ) -> Dict:
        active_threshold = self.similarity_threshold if threshold is None else threshold
        active_hybrid = self.use_hybrid if use_hybrid is None else use_hybrid

        expanded_query = self.normalize_query(student_query)
        query_emb = self.encode_mean_pooling([expanded_query])
        cos_intent = torch.mm(query_emb, self.intent_embeddings.transpose(0, 1))[0].tolist()
        cos_full = torch.mm(query_emb, self.kb_embeddings.transpose(0, 1))[0].tolist()
        lex_intent = self._compute_lexical_scores(expanded_query, self.intent_doc_tokens)
        lex_full = self._compute_lexical_scores(expanded_query, self.doc_tokens)

        candidates = []
        for idx, sop in enumerate(self.kb):
            sem = float(0.30 * cos_intent[idx] + 0.70 * cos_full[idx])
            # Prioritaskan kecocokan kata kunci di topik/kategori (60%) dibanding isi paragraf (40%)
            lex = float(0.60 * lex_intent[idx] + 0.40 * lex_full[idx])
            route_score = min(1.0, sem + (0.24 * lex)) if active_hybrid else sem
            candidates.append(
                {
                    "idx": idx,
                    "sop_id": sop["sop_id"],
                    "kategori": sop["kategori"],
                    "pasal_rujukan": sop.get("pasal_rujukan", sop.get("pasal", "-")),
                    "cosine_similarity": round(sem, 4),
                    "lexical_score": round(lex, 4),
                    "route_score": round(route_score, 4),
                    "final_score": round(route_score, 4),
                }
            )

        candidates.sort(key=lambda x: x["route_score"], reverse=True)
        top_candidates = candidates[: min(top_k, len(candidates))]
        best_route = top_candidates[0]

        # Out-of-Domain (OOD) Guard
        if best_route["route_score"] < active_threshold:
            return {
                "status": "OUT_OF_DOMAIN",
                "query": student_query,
                "best_score": best_route["route_score"],
                "threshold": active_threshold,
                "top_candidates": top_candidates,
                "message": (
                    "Maaf, pertanyaan Anda berada di luar cakupan Pedoman Akademik & SOP "
                    "yang tersedia pada sistem ini, atau kata kuncinya kurang spesifik."
                ),
            }

        # Tahap 2: Top-K QA Reranking (baca Top-4 kandidat lalu pilih yang paling akurat menjawab)
        reranked = []
        for cand in top_candidates:
            sop = self.kb[cand["idx"]]
            span, qa_conf = self.extract_answer_span(student_query, sop["context"])
            # Penalti kecil jika span kosong atau terlalu pendek (< 2 karakter)
            effective_qa = qa_conf if len(span) >= 2 else 0.0
            combined = 0.72 * cand["route_score"] + 0.28 * effective_qa

            cand_enriched = dict(cand)
            cand_enriched["qa_confidence"] = round(effective_qa, 4)
            cand_enriched["final_score"] = round(combined, 4)
            cand_enriched["_span"] = span
            reranked.append(cand_enriched)

        reranked.sort(key=lambda x: x["final_score"], reverse=True)
        best = reranked[0]

        is_ambiguous = False
        if len(reranked) > 1:
            margin = best["final_score"] - reranked[1]["final_score"]
            is_ambiguous = margin < self.ambiguity_margin

        matched_sop = self.kb[best["idx"]]
        extracted_span = best["_span"]
        qa_confidence = best["qa_confidence"]

        # Jika pertanyaan prosedural ("gimana/bagaimana/teknis") atau span terlalu singkat, tampilkan kalimat utuhnya
        is_procedural = bool(
            re.search(r"\b(gimana|bagaimana|cara|prosedur|teknis|alur|syarat|dimana)\b", student_query.lower())
        )
        display_answer = (
            self.expand_to_sentence(matched_sop["context"], extracted_span)
            if (is_procedural or len(extracted_span.split()) <= 3)
            else extracted_span
        )
        if not display_answer:
            display_answer = extracted_span

        highlighted_context = self.highlight_answer_in_context(
            matched_sop["context"], extracted_span
        )

        # Bersihkan key internal sebelum dikembalikan ke UI
        clean_top = [{k: v for k, v in c.items() if not k.startswith("_")} for c in reranked]

        return {
            "status": "MATCHED",
            "is_ambiguous": is_ambiguous,
            "query": student_query,
            "matched_sop_id": matched_sop["sop_id"],
            "kategori_sop": matched_sop["kategori"],
            "pasal_rujukan": matched_sop.get("pasal_rujukan", matched_sop.get("pasal", "-")),
            "sumber_dokumen": matched_sop.get("sumber_dokumen", "Buku Pedoman Akademik UIN SGD"),
            "cosine_similarity": best["cosine_similarity"],
            "lexical_score": best["lexical_score"],
            "final_score": best["final_score"],
            "extracted_answer": display_answer,
            "raw_span": extracted_span,
            "qa_confidence": qa_confidence,
            "full_context": matched_sop["context"],
            "highlighted_context": highlighted_context,
            "recommended_form": matched_sop.get("form_code", "-"),
            "file_formulir": matched_sop.get("file_formulir", ""),
            "action_url": matched_sop.get("action_url", ""),
            "action_label": matched_sop.get("action_label", "🔗 Buka Portal / Formulir Resmi"),
            "required_documents": matched_sop.get("syarat_berkas", []),
            "top_candidates": clean_top,
        }