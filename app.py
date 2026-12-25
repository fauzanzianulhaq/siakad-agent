import html
import os
import re
import pandas as pd
import streamlit as st
from agent_engine import AcademicSOPNavigatorAgent

st.set_page_config(
    page_title="SiAkad-Bot | Academic Rules & SOP Navigator",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

KB_PATH = "data/knowledge_base_sop.json"

# ==============================================================================
# CUSTOM CSS (Modern Academic SaaS Dashboard)
# ==============================================================================
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Rapikan ruang atas & sembunyikan tombol Deploy bawaan */
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    [data-testid="stToolbar"] {visibility: hidden;}

    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #E2E8F0;
    }
    section[data-testid="stSidebar"] .block-container {
        padding-top: 1.25rem;
    }

    /* Hero Banner */
    .hero-card {
        background: linear-gradient(135deg, #064E3B 0%, #0F766E 55%, #0D9488 100%);
        padding: 1.75rem 2rem;
        border-radius: 16px;
        color: #FFFFFF;
        margin-bottom: 1.5rem;
        box-shadow: 0 10px 25px -5px rgba(15, 118, 110, 0.22);
    }
    .hero-title {
        font-size: 1.85rem;
        font-weight: 800;
        margin: 0 0 0.35rem 0;
        letter-spacing: -0.02em;
        line-height: 1.2;
    }
    .hero-subtitle {
        font-size: 0.95rem;
        color: #CCFBF1;
        margin: 0 0 1rem 0;
        line-height: 1.5;
    }
    .badge-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
    .hero-badge {
        background: rgba(255, 255, 255, 0.14);
        border: 1px solid rgba(255, 255, 255, 0.25);
        color: #F0FDFA;
        padding: 0.28rem 0.72rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        backdrop-filter: blur(4px);
    }

    /* Card containers */
    .ui-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 1.35rem 1.5rem;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        margin-bottom: 1rem;
    }
    .answer-card {
        background: linear-gradient(180deg, #F0FDFA 0%, #FFFFFF 100%);
        border: 1px solid #99F6E4;
        border-left: 5px solid #0F766E;
        border-radius: 14px;
        padding: 1.35rem 1.5rem;
        margin-bottom: 1rem;
    }
    .answer-label {
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #0F766E;
        margin-bottom: 0.45rem;
    }
    .answer-text {
        font-size: 1.12rem;
        font-weight: 600;
        color: #0F172A;
        line-height: 1.6;
        margin: 0;
    }
    .raw-span-pill {
        display: inline-block;
        margin-top: 0.65rem;
        background: #CCFBF1;
        color: #115E59;
        font-size: 0.78rem;
        font-weight: 600;
        padding: 0.22rem 0.65rem;
        border-radius: 8px;
    }

    /* Metric mini cards */
    .metric-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 0.75rem;
        margin-bottom: 1rem;
    }
    .metric-box {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 0.9rem 1rem;
    }
    .metric-label {
        font-size: 0.75rem;
        font-weight: 600;
        color: #64748B;
        margin-bottom: 0.2rem;
    }
    .metric-val {
        font-size: 1.4rem;
        font-weight: 800;
        color: #0F172A;
        line-height: 1.2;
    }
    .metric-bar-bg {
        height: 5px;
        background: #E2E8F0;
        border-radius: 99px;
        margin-top: 0.5rem;
        overflow: hidden;
    }
    .metric-bar-fill {
        height: 100%;
        background: linear-gradient(90deg, #0F766E, #14B8A6);
        border-radius: 99px;
    }

    /* Context citation box */
    .context-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 1.25rem 1.4rem;
        margin-bottom: 1rem;
    }
    .section-kicker {
        font-size: 0.8rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #475569;
        margin-bottom: 0.6rem;
    }
    .context-body {
        font-size: 0.93rem;
        line-height: 1.72;
        color: #334155;
        text-align: justify;
    }
    mark.qa-hl {
        background-color: #FEF08A;
        color: #0F172A;
        padding: 0.1rem 0.28rem;
        border-radius: 4px;
        font-weight: 600;
    }
    .meta-footer {
        margin-top: 0.9rem;
        padding-top: 0.75rem;
        border-top: 1px dashed #CBD5E1;
        font-size: 0.82rem;
        color: #64748B;
    }

    /* Action Dispatch Card */
    .action-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 4px solid #0F766E;
        border-radius: 14px;
        padding: 1.3rem 1.4rem;
        margin-bottom: 0.85rem;
    }
    .sop-pill {
        display: inline-block;
        background: #0F766E;
        color: #FFFFFF;
        font-size: 0.74rem;
        font-weight: 700;
        padding: 0.2rem 0.6rem;
        border-radius: 6px;
        margin-bottom: 0.4rem;
    }
    .action-title {
        font-size: 1.05rem;
        font-weight: 700;
        color: #0F172A;
        margin: 0 0 0.75rem 0;
    }
    .checklist-item {
        display: flex;
        align-items: flex-start;
        gap: 0.5rem;
        font-size: 0.88rem;
        color: #334155;
        padding: 0.35rem 0;
        border-bottom: 1px solid #F1F5F9;
    }
    .checklist-item:last-child {
        border-bottom: none;
    }

    /* OOD Warning Card */
    .ood-card {
        background: #FFFBEB;
        border: 1px solid #FDE68A;
        border-left: 5px solid #D97706;
        border-radius: 14px;
        padding: 1.25rem 1.4rem;
        margin-bottom: 1rem;
    }
    .ood-title {
        font-weight: 700;
        color: #92400E;
        font-size: 1rem;
        margin-bottom: 0.35rem;
    }
    .ood-desc {
        color: #78350F;
        font-size: 0.92rem;
        margin: 0;
    }

    /* Sidebar doc list */
    .sidebar-kpi {
        background: linear-gradient(135deg, #F0FDFA, #ECFEFF);
        border: 1px solid #99F6E4;
        border-radius: 12px;
        padding: 0.85rem 1rem;
        margin-bottom: 1rem;
    }
    .doc-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 0.5rem;
        padding: 0.42rem 0;
        border-bottom: 1px solid #F1F5F9;
        font-size: 0.82rem;
        color: #334155;
    }
    .doc-count {
        background: #F1F5F9;
        color: #0F766E;
        font-weight: 700;
        font-size: 0.74rem;
        padding: 0.12rem 0.5rem;
        border-radius: 99px;
        white-space: nowrap;
    }

    /* WordPiece Token Chips */
    .token-wrap {
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
        padding: 1rem;
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        margin: 0.75rem 0 1rem 0;
    }
    .tok-chip {
        padding: 0.25rem 0.6rem;
        border-radius: 8px;
        font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
        font-size: 0.83rem;
        font-weight: 600;
    }
    .tok-special { background: #EDE9FE; color: #5B21B6; border: 1px solid #DDD6FE; }
    .tok-subword { background: #FEF3C7; color: #92400E; border: 1px solid #FDE68A; }
    .tok-root    { background: #CCFBF1; color: #115E59; border: 1px solid #99F6E4; }

    /* Tombol contoh cepat lebih rapi */
    div.stButton > button {
        border-radius: 10px;
        font-weight: 600;
        transition: all 0.15s ease;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner="Memuat model Pre-trained IndoBERT...")
def load_agent(kb_path: str, kb_mtime: float):
    return AcademicSOPNavigatorAgent(kb_path=kb_path)


def render_highlighted_html(context: str, span: str) -> str:
    """Sorot span jawaban dengan tag <mark> aman dari karakter HTML."""
    safe_ctx = html.escape(context)
    safe_span = html.escape(span or "").strip()
    if not safe_span or len(safe_span) < 2:
        return safe_ctx
    pattern = re.compile(re.escape(safe_span), re.IGNORECASE)
    return pattern.sub(lambda m: f'<mark class="qa-hl">{m.group(0)}</mark>', safe_ctx, count=1)


def build_fallback_form_text(res: dict) -> str:
    berkas = "\n".join([f"[ ] {doc}" for doc in res["required_documents"]])
    return (
        f"LEMBAR PANDUAN & CEKLIS PENGAJUAN LAYANAN AKADEMIK\n"
        f"{'=' * 55}\n"
        f"Kode SOP       : {res['matched_sop_id']} - {res['kategori_sop']}\n"
        f"Formulir       : {res['recommended_form']}\n"
        f"Rujukan Aturan : {res['pasal_rujukan']}\n"
        f"Sumber Dokumen : {res['sumber_dokumen']}\n\n"
        f"RINGKASAN KETENTUAN:\n{res['full_context']}\n\n"
        f"CEKLIS BERKAS PERSYARATAN:\n{berkas}\n"
    )


# --- LOAD AGENT (Auto-reload saat JSON berubah) ---
try:
    kb_mtime = os.path.getmtime(KB_PATH) if os.path.exists(KB_PATH) else 0.0
    agent = load_agent(KB_PATH, kb_mtime)
except Exception as e:
    st.error(f"Gagal memuat Knowledge Base: {e}")
    st.info("Jalankan `python scripts/build_kb_from_pdf.py` terlebih dahulu.")
    st.stop()

doc_counts = pd.Series([sop["kategori"] for sop in agent.kb]).value_counts()

# --- SIDEBAR ---
with st.sidebar:
    st.markdown("### 🎓 SiAkad-Bot")
    st.caption("Academic Rules & SOP Navigator")

    st.markdown(
        f"""
        <div class="sidebar-kpi">
            <div style="font-size:0.75rem; color:#0F766E; font-weight:700; text-transform:uppercase;">
                Status Basis Pengetahuan
            </div>
            <div style="font-size:1.35rem; font-weight:800; color:#0F172A; margin-top:2px;">
                {len(agent.kb)} Bagian SOP
            </div>
            <div style="font-size:0.8rem; color:#475569;">
                Dari {len(doc_counts)} dokumen & portal resmi aktif
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("#### ⚙️ Pengaturan Model")
    threshold = st.slider(
        "Ambang Batas OOD Guard",
        min_value=0.40,
        max_value=0.80,
        value=0.50,
        step=0.01,
        help="Pertanyaan dengan skor routing di bawah nilai ini akan ditolak sebagai Out-of-Domain.",
    )
    use_hybrid = st.toggle(
        "Hybrid Lexical Boost",
        value=True,
        help="Menggabungkan Cosine Similarity IndoBERT dengan pembobotan kata kunci & stemming kampus.",
    )

    st.divider()
    st.markdown("#### 📚 Sumber Dokumen Aktif")
    doc_rows_html = ""
    for kategori, count in doc_counts.items():
        safe_kat = html.escape(str(kategori))
        doc_rows_html += (
            f'<div class="doc-row">'
            f'<span>{safe_kat}</span>'
            f'<span class="doc-count">{count}</span>'
            f'</div>'
        )
    st.markdown(doc_rows_html, unsafe_allow_html=True)

    st.divider()
    st.markdown(
        """
        <div style="font-size:0.78rem; color:#475569; line-height:1.6;">
            <b>Arsitektur 100% Non-GenAI</b><br>
            • Router: <code>indobert-base-p1</code><br>
            • QA Span: <code>Rifky/Indobert-QA</code><br>
            • Reranking: Top-4 Extractive QA
        </div>
        """,
        unsafe_allow_html=True,
    )

# --- HERO HEADER ---
st.markdown(
    f"""
    <div class="hero-card">
        <div class="hero-title">🎓 SiAkad-Bot: Academic Rules &amp; SOP Navigator</div>
        <div class="hero-subtitle">
            Asisten pencarian aturan akademik, kalender perkuliahan, dan formulir layanan Prodi Teknik Informatika
            berbasis <b>Discriminative Transformers</b> — akurat merujuk pasal resmi dan bebas halusinasi.
        </div>
        <div class="badge-row">
            <span class="hero-badge">🛡️ 0% Generative AI</span>
            <span class="hero-badge">🧠 indobenchmark/indobert-base-p1</span>
            <span class="hero-badge">🎯 Rifky/Indobert-QA</span>
            <span class="hero-badge">📄 {len(agent.kb)} Entri Primer Terindeks</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- TABS ---
tab_agent, tab_token = st.tabs(
    ["💬 Tanya Agent (Demo Produk)", "🔬 Inspektor Tokenisasi WordPiece"]
)

# ================= TAB 1: TANYA AGENT =================
with tab_agent:
    # Inisialisasi state
    if "user_query" not in st.session_state:
        st.session_state["user_query"] = ""
    if "trigger_search" not in st.session_state:
        st.session_state["trigger_search"] = False

    # Form pencarian (mendukung tekan Enter langsung!)
    with st.form("search_form", clear_on_submit=False):
        q_col, btn_col = st.columns([5, 1.35], vertical_alignment="bottom")
        with q_col:
            query_input = st.text_input(
                "Ajukan pertanyaan seputar aturan akademik, jadwal, atau layanan Prodi IF:",
                value=st.session_state["user_query"],
                placeholder="Contoh: Kapan batas pengajuan cuti kuliah? / Dimana form cek similarity?",
            )
        with btn_col:
            submitted = st.form_submit_button(
                "🔍 Cari Aturan", type="primary", use_container_width=True
            )

    if submitted:
        st.session_state["user_query"] = query_input
        st.session_state["trigger_search"] = True

    # Contoh cepat (1 klik langsung mencari)
    sample_qs = [
        ("📄 Format Proposal", "Bagaimana format dan tata letak penulisan proposal skripsi?"),
        ("🔎 Cek Similarity IF", "Dimana link cek similarity untuk kolokium dan munaqosah?"),
        ("📝 Cuti Kuliah", "Bagaimana syarat dan prosedur pengajuan cuti kuliah?"),
        ("💰 Penyesuaian UKT", "Apa syarat pengajuan penyesuaian atau keringanan UKT?"),
        ("🚫 Uji Di Luar Topik", "Bagaimana resep cara memasak nasi goreng spesial?"),
    ]
    st.caption("Coba skenario cepat (1 klik langsung memproses):")
    chip_cols = st.columns(len(sample_qs))
    for i, (label, q_text) in enumerate(sample_qs):
        if chip_cols[i].button(label, key=f"chip_{i}", use_container_width=True):
            st.session_state["user_query"] = q_text
            st.session_state["trigger_search"] = True
            st.rerun()

    st.write("")

    # Eksekusi Agent
    active_query = st.session_state["user_query"].strip()
    if st.session_state["trigger_search"] and active_query:
        with st.spinner("Menganalisis intent semantik & mengekstraksi jawaban dari dokumen resmi..."):
            res = agent.run_agent(active_query, threshold=threshold, use_hybrid=use_hybrid)

        if res["status"] == "OUT_OF_DOMAIN":
            st.markdown(
                f"""
                <div class="ood-card">
                    <div class="ood-title">⚠️ Pertanyaan Di Luar Cakupan (Out-of-Domain Guard Aktif)</div>
                    <p class="ood-desc">
                        {html.escape(res['message'])}<br>
                        <span style="font-size:0.82rem; opacity:0.85;">
                            Skor kemiripan tertinggi: <b>{res['best_score']:.4f}</b>
                            (di bawah ambang batas <b>{res['threshold']:.2f}</b>).
                        </span>
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            with st.expander("🔍 Lihat Skor Kandidat Terdekat (Bukti OOD Guard)"):
                df_cand = pd.DataFrame(res["top_candidates"]).drop(columns=["idx"], errors="ignore")
                st.dataframe(df_cand, use_container_width=True, hide_index=True)

        else:
            if res["is_ambiguous"] and len(res["top_candidates"]) > 1:
                runner_up = res["top_candidates"][1]
                st.info(
                    f"ℹ️ Pertanyaan ini juga dekat dengan **{runner_up['sop_id']} — "
                    f"{runner_up['kategori']}** (skor: `{runner_up['final_score']}`). "
                    "Buka panel transparansi di bawah jika ingin membandingkan kandidat."
                )

            col_left, col_right = st.columns([3.1, 2.0], gap="large")

            with col_left:
                # 1. Kartu Jawaban Utama
                ans_text = res.get("extracted_answer", "") or "Silakan baca kutipan pasal lengkap di bawah ini."
                raw_span = res.get("raw_span", "")
                raw_badge = ""
                if raw_span and raw_span.lower() != ans_text.lower():
                    raw_badge = f'<div class="raw-span-pill">🎯 Span Ekstraksi Inti: "{html.escape(raw_span)}"</div>'

                st.markdown(
                    f"""
                    <div class="answer-card">
                        <div class="answer-label">✅ Jawaban Ekstraktif (IndoBERT-QA)</div>
                        <p class="answer-text">"{html.escape(ans_text)}"</p>
                        {raw_badge}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # 2. Tiga Kartu Metrik dengan Bar Visual
                f_score = res["final_score"]
                c_score = res["cosine_similarity"]
                q_score = res["qa_confidence"]
                st.markdown(
                    f"""
                    <div class="metric-grid">
                        <div class="metric-box">
                            <div class="metric-label">Skor Final (Reranked)</div>
                            <div class="metric-val">{f_score:.4f}</div>
                            <div class="metric-bar-bg"><div class="metric-bar-fill" style="width:{min(100, int(f_score*100))}%"></div></div>
                        </div>
                        <div class="metric-box">
                            <div class="metric-label">Cosine IndoBERT</div>
                            <div class="metric-val">{c_score:.4f}</div>
                            <div class="metric-bar-bg"><div class="metric-bar-fill" style="width:{min(100, int(c_score*100))}%"></div></div>
                        </div>
                        <div class="metric-box">
                            <div class="metric-label">QA Confidence</div>
                            <div class="metric-val">{q_score:.4f}</div>
                            <div class="metric-bar-bg"><div class="metric-bar-fill" style="width:{min(100, int(q_score*100))}%"></div></div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # 3. Kartu Kutipan Pasal Lengkap dengan Highlight
                span_for_hl = raw_span if raw_span else ans_text
                hl_html = render_highlighted_html(res["full_context"], span_for_hl)
                st.markdown(
                    f"""
                    <div class="context-card">
                        <div class="section-kicker">📖 Kutipan Dokumen / Pasal Rujukan</div>
                        <div class="context-body">{hl_html}</div>
                        <div class="meta-footer">
                            <b>Rujukan:</b> {html.escape(str(res['pasal_rujukan']))} &nbsp;|&nbsp;
                            <b>Sumber:</b> {html.escape(str(res['sumber_dokumen']))}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            with col_right:
                # Panel Action Dispatch
                berkas_html = ""
                if res["required_documents"]:
                    for doc in res["required_documents"]:
                        berkas_html += (
                            f'<div class="checklist-item">'
                            f'<span>☑️</span><span>{html.escape(str(doc))}</span>'
                            f'</div>'
                        )
                else:
                    berkas_html = '<div class="checklist-item"><span>ℹ️</span><span>Tidak ada berkas khusus tercantum.</span></div>'

                st.markdown(
                    f"""
                    <div class="action-card">
                        <div class="section-kicker">⚡ Tindak Lanjut Agent (Action Dispatch)</div>
                        <span class="sop-pill">{html.escape(str(res['matched_sop_id']))}</span>
                        <div class="action-title">{html.escape(str(res['kategori_sop']))}</div>
                        <div style="font-size:0.84rem; color:#475569; margin-bottom:0.85rem;">
                            <b>Dokumen / Formulir Terkait:</b><br>{html.escape(str(res['recommended_form']))}
                        </div>
                        <div class="section-kicker" style="margin-bottom:0.3rem;">📋 Berkas Persyaratan</div>
                        {berkas_html}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                action_url = res.get("action_url", "")
                if action_url:
                    st.link_button(
                        label=res.get("action_label", "🔗 Buka Portal / Formulir Resmi"),
                        url=action_url,
                        type="primary",
                        use_container_width=True,
                    )

                form_path = res.get("file_formulir", "")
                if form_path and os.path.exists(form_path):
                    with open(form_path, "rb") as f:
                        st.download_button(
                            label=f"⬇️ Unduh PDF ({res['recommended_form']})",
                            data=f.read(),
                            file_name=os.path.basename(form_path),
                            mime="application/pdf",
                            type="secondary" if action_url else "primary",
                            use_container_width=True,
                        )
                elif not action_url:
                    fallback_txt = build_fallback_form_text(res)
                    st.download_button(
                        label="⬇️ Unduh Lembar Panduan & Ceklis (.txt)",
                        data=fallback_txt.encode("utf-8"),
                        file_name=f"Ceklis_{res['matched_sop_id']}.txt",
                        mime="text/plain",
                        use_container_width=True,
                    )

            with st.expander("🔍 Transparansi Pipeline NLP (Top-4 Kandidat & Reranking IndoBERT)"):
                df_top = pd.DataFrame(res["top_candidates"]).drop(columns=["idx"], errors="ignore")
                st.dataframe(df_top, use_container_width=True, hide_index=True)

# ================= TAB 2: INSPEKTOR TOKENISASI =================
with tab_token:
    st.markdown("#### 🔬 Demonstrasi Tokenisasi WordPiece (`indobenchmark/indobert-base-p1`)")
    st.caption(
        "Menampilkan pemecahan kalimat mahasiswa menjadi subword token, Vocabulary ID, "
        "dan Attention Mask sebelum diproses oleh 12-layer Transformer Encoder."
    )

    with st.form("tok_form"):
        sample_tok_input = st.text_area(
            "Masukkan kalimat uji:",
            value="Bagaimana prosedur pengajuan cuti akademik dan cara menonaktifkan atau mengaktifkan kembali status kemahasiswaan?",
            height=85,
        )
        run_tok = st.form_submit_button("🔎 Jalankan Tokenisasi WordPiece", type="primary")

    if run_tok and sample_tok_input.strip():
        tok_res = agent.inspect_tokenization(sample_tok_input.strip())
        c1, c2, c3 = st.columns(3)
        c1.metric("Subword Tokens", tok_res["subword_count"])
        c2.metric("Total Tokens (+ [CLS] & [SEP])", tok_res["total_count"])
        sub_only = sum(1 for t in tok_res["tokens"] if t.startswith("##"))
        c3.metric("Potongan Subword (##)", sub_only)

        # Visualisasi Token Chip warna-warni
        chips = []
        for row in tok_res["table"]:
            tok = html.escape(row["Token WordPiece"])
            if row["Tipe Token"] == "Special Token":
                cls = "tok-special"
            elif row["Tipe Token"].startswith("Subword"):
                cls = "tok-subword"
            else:
                cls = "tok-root"
            chips.append(f'<span class="tok-chip {cls}">{tok}</span>')

        st.markdown(
            '<div style="font-size:0.8rem; color:#64748B; margin-top:0.5rem;">'
            '<b>Legenda:</b> '
            '<span class="tok-chip tok-special" style="font-size:0.72rem;">Special Token</span> '
            '<span class="tok-chip tok-root" style="font-size:0.72rem;">Whole Word</span> '
            '<span class="tok-chip tok-subword" style="font-size:0.72rem;">##Subword</span>'
            '</div>'
            f'<div class="token-wrap">{"".join(chips)}</div>',
            unsafe_allow_html=True,
        )

        st.dataframe(
            pd.DataFrame(tok_res["table"]),
            use_container_width=True,
            hide_index=True,
        )