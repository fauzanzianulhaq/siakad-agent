import json
import os
import re
import pdfplumber

RAW_DIR = "data/raw_pdf"
OUT_JSON = "data/knowledge_base_sop.json"

# Entri terkurasi khusus untuk PDF hasil SCAN (Skripsi) & layanan portal Linktree Prodi IF
CURATED_SCANNED_ENTRIES = [
    {
        "sop_id": "SKRIPSI-CORE-01",
        "kategori": "Format & Tata Letak Penulisan Proposal Skripsi",
        "intent_desc": "format proposal skripsi tata letak layout ukuran kertas margin font huruf spasi halaman judul abstrak",
        "pasal_rujukan": "Pedoman Penulisan Skripsi UIN SGD — Teknik Penulisan & Tata Letak",
        "sumber_dokumen": "Pedoman-Penulisan-Skripsi-Tesis-Disertasi-2020.pdf",
        "context": (
            "Penulisan proposal dan skripsi menggunakan kertas ukuran A4 (70-80 gram) dengan batas "
            "margin atas 4 cm, margin kiri 4 cm, margin kanan 3 cm, dan margin bawah 3 cm. "
            "Seluruh naskah diketik menggunakan jenis huruf Times New Roman ukuran 12 poin dengan "
            "jarak antarbaris 1,5 spasi, sedangkan abstrak proposal (bahasa Indonesia maksimal 250 kata), "
            "kutipan langsung panjang, dan judul tabel diketik 1 spasi. Panjang judul proposal maksimal 15 kata."
        ),
        "form_code": "Pedoman Penulisan Skripsi, Tesis & Disertasi UIN SGD",
        "file_formulir": "data/raw_pdf/Pedoman-Penulisan-Skripsi-Tesis-Disertasi-2020.pdf",
        "syarat_berkas": [
            "Draf Proposal Skripsi format A4 (Margin 4-4-3-3 cm, Times New Roman 12, spasi 1,5)",
            "Lembar persetujuan dosen pembimbing / penasihat akademik",
        ],
    },
    {
        "sop_id": "SKRIPSI-CORE-02",
        "kategori": "Sistematika & Struktur Isi Proposal Skripsi",
        "intent_desc": "sistematika proposal skripsi struktur susunan isi proposal bab 1 pendahuluan latar belakang rumusan masalah tujuan metodologi daftar pustaka",
        "pasal_rujukan": "Pedoman Penulisan Skripsi UIN SGD — Sistematika Proposal Penelitian",
        "sumber_dokumen": "Pedoman-Penulisan-Skripsi-Tesis-Disertasi-2020.pdf",
        "context": (
            "Sistematika proposal penelitian skripsi terdiri atas bagian awal (Halaman Sampul/Judul, "
            "Halaman Persetujuan, Kata Pengantar, Abstrak bahasa Indonesia, dan Daftar Isi), bagian inti "
            "yang memuat Pendahuluan (Latar Belakang Masalah, Rumusan Masalah, Tujuan Penelitian, Kegunaan "
            "Penelitian, Tinjauan Pustaka/Penelitian Terdahulu, Kerangka Pemikiran, serta Metodologi Penelitian), "
            "dan bagian akhir berupa Daftar Pustaka serta lampiran instrumen penelitian."
        ),
        "form_code": "Pedoman Penulisan Skripsi, Tesis & Disertasi UIN SGD",
        "file_formulir": "data/raw_pdf/Pedoman-Penulisan-Skripsi-Tesis-Disertasi-2020.pdf",
        "syarat_berkas": [
            "Naskah Proposal Skripsi lengkap Bab I & Daftar Pustaka",
            "Bukti cek kemiripan / plagiarisme (Turnitin)",
            "Formulir pendaftaran Seminar Proposal (Sempro)",
        ],
    },
    {
        "sop_id": "IF-KP-01",
        "kategori": "Panduan Teknis Kerja Praktik (KP) — Prodi IF",
        "intent_desc": "kerja praktik kp magang teknis prosedur panduan syarat laporan prodi if informatika",
        "pasal_rujukan": "Layanan Prodi Teknik Informatika — Manual Kerja Praktik (KP)",
        "sumber_dokumen": "Linktree Resmi Prodi IF (@muinnusa)",
        "context": (
            "Panduan teknis, alur pendaftaran, dan ketentuan pelaksanaan Kerja Praktik (KP) "
            "bagi mahasiswa Teknik Informatika tersedia langsung pada portal Manual Mahasiswa IF. "
            "Silakan buka tautan Manual Mahasiswa IF di panel kanan untuk mengakses dokumen dan form KP resmi."
        ),
        "form_code": "Portal Manual Kerja Praktik (KP) Prodi IF",
        "file_formulir": "",
        "action_url": "https://tr.ee/4VdaTywT7o",
        "action_label": "🔗 Buka Panduan & Form Kerja Praktik (KP)",
        "syarat_berkas": [
            "Akun / NIM mahasiswa aktif Teknik Informatika",
            "Formulir dan panduan KP pada portal resmi Prodi IF",
        ],
    },
    {
        "sop_id": "IF-LIBRARY-01",
        "kategori": "Panduan Akses Perpustakaan (Library) — Prodi IF",
        "intent_desc": "akses library perpustakaan digital jurnal buku referensi manual mahasiswa if informatika",
        "pasal_rujukan": "Layanan Prodi Teknik Informatika — Manual Akses Library",
        "sumber_dokumen": "Linktree Resmi Prodi IF (@muinnusa)",
        "context": (
            "Panduan cara mengakses layanan perpustakaan (library) dan sumber referensi digital "
            "bagi mahasiswa Teknik Informatika dapat dilihat langsung melalui tautan Manual Mahasiswa IF "
            "yang disediakan oleh Prodi IF."
        ),
        "form_code": "Portal Manual Akses Library Prodi IF",
        "file_formulir": "",
        "action_url": "https://tr.ee/4VdaTywT7o",
        "action_label": "🔗 Buka Panduan Akses Library IF",
        "syarat_berkas": [
            "Akun mahasiswa aktif Teknik Informatika",
        ],
    },
    {
        "sop_id": "IF-SIMILARITY-01",
        "kategori": "Cek Similarity Kolokium & Munaqosah (Prodi IF)",
        "intent_desc": "cek similarity turnitin plagiasi plagiarisme kolokium kolo munaqosah muna sidang skripsi prodi if",
        "pasal_rujukan": "Layanan Prodi Teknik Informatika — Cek Similarity Kolo & Muna",
        "sumber_dokumen": "Linktree Resmi Prodi IF (@muinnusa)",
        "context": (
            "Pengajuan pengecekan tingkat kemiripan naskah (cek similarity) untuk syarat "
            "Kolokium (Kolo) maupun Sidang Munaqosah (Muna) mahasiswa Teknik Informatika "
            "dilakukan melalui formulir resmi Cek Similarity Kolo dan Muna yang disediakan oleh prodi."
        ),
        "form_code": "Form Cek Similarity Kolo & Muna",
        "file_formulir": "",
        "action_url": "https://tr.ee/zdnvqQP845",
        "action_label": "🔗 Buka Form Cek Similarity Kolo & Muna",
        "syarat_berkas": [
            "File naskah Kolokium atau Munaqosah sesuai ketentuan form prodi",
        ],
    },
    {
        "sop_id": "IF-SYARAT-01",
        "kategori": "Persyaratan Seminar & Sidang (Prodi IF)",
        "intent_desc": "persyaratan syarat daftar seminar proposal sempro kolokium sidang munaqosah skripsi prodi if informatika",
        "pasal_rujukan": "Layanan Prodi Teknik Informatika — Persyaratan Seminar dan Sidang",
        "sumber_dokumen": "Linktree Resmi Prodi IF (@muinnusa)",
        "context": (
            "Informasi daftar kelengkapan dan persyaratan pendaftaran seminar maupun sidang "
            "bagi mahasiswa Teknik Informatika dapat diakses langsung melalui tautan resmi "
            "Persyaratan Sidang dan Seminar yang disediakan oleh Prodi IF."
        ),
        "form_code": "Portal Persyaratan Sidang & Seminar IF",
        "file_formulir": "",
        "action_url": "https://tr.ee/3AT0rd3qqv",
        "action_label": "🔗 Lihat Persyaratan Sidang & Seminar",
        "syarat_berkas": [
            "Berkas persyaratan seminar / sidang sesuai daftar pada portal resmi Prodi IF",
        ],
    },
    {
        "sop_id": "IF-FORM-01",
        "kategori": "Form Ibtitah, Seminar, dan Sidang (Prodi IF)",
        "intent_desc": "form formulir ibtitah seminar proposal sempro sidang munaqosah berkas pendaftaran prodi if informatika",
        "pasal_rujukan": "Layanan Prodi Teknik Informatika — Form Ibtitah, Seminar, dan Sidang",
        "sumber_dokumen": "Linktree Resmi Prodi IF (@muinnusa)",
        "context": (
            "Seluruh formulir administrasi akademik Prodi Teknik Informatika yang mencakup "
            "Form Ibtitah, formulir pendaftaran Seminar, serta formulir Sidang dapat diakses "
            "dan diunduh langsung melalui tautan resmi Form Ibtitah, Seminar, dan Sidang."
        ),
        "form_code": "Kumpulan Form Ibtitah, Seminar, dan Sidang",
        "file_formulir": "",
        "action_url": "https://tr.ee/Y5EF8oiM55",
        "action_label": "🔗 Buka Form Ibtitah, Seminar & Sidang",
        "syarat_berkas": [
            "Formulir Ibtitah / Seminar / Sidang yang telah diisi lengkap",
        ],
    },
]

DOC_PROFILES = [
    {
        "match": "cuti",
        "prefix": "CUTI",
        "kategori": "Petunjuk Teknis Cuti Kuliah",
        "keywords": "cuti kuliah cuti akademik berhenti sementara aktif kembali nonaktif syarat batas waktu maksimal semester",
        "form_code": "Juknis & Prosedur Cuti Kuliah",
        "syarat_berkas": [
            "Surat permohonan cuti kuliah",
            "Bukti pembayaran UKT semester sebelumnya",
            "Persetujuan Dosen Wali / Ketua Prodi",
        ],
    },
    {
        "match": "63116",
        "prefix": "UKT-SK",
        "kategori": "SK Pedoman Penyesuaian Kategori UKT 2026",
        "keywords": "ukt penyesuaian kategori keringanan penurunan golongan biaya kuliah sk rektor",
        "form_code": "SK Penyesuaian UKT 2026",
        "syarat_berkas": [
            "Surat permohonan penyesuaian UKT",
            "Dokumen bukti penghasilan orang tua",
            "Kartu Keluarga",
        ],
    },
    {
        "match": "63134",
        "prefix": "UKT-LAMP",
        "kategori": "Lampiran Mekanisme Penyesuaian UKT 2026",
        "keywords": "mekanisme alur berkas syarat pengajuan penyesuaian keringanan cicilan ukt",
        "form_code": "Lampiran Mekanisme Penyesuaian UKT 2026",
        "syarat_berkas": [
            "Formulir pengajuan penyesuaian UKT",
            "SKTM / slip gaji",
            "Foto rumah & Kartu Keluarga",
        ],
    },
    {
        "match": "kkn",
        "prefix": "KKN",
        "kategori": "Juknis Kuliah Kerja Nyata (KKN) 2026",
        "keywords": "kkn kuliah kerja nyata pengabdian masyarakat lokasi kelompok sks syarat laporan pendaftaran",
        "form_code": "Juknis KKN UIN SGD 2026",
        "syarat_berkas": [
            "Bukti pendaftaran KKN di sistem kampus",
            "KRS semester berjalan mencantumkan KKN",
            "Laporan kegiatan / logbook KKN",
        ],
    },
    {
        "match": "kalender",
        "prefix": "KAL",
        "kategori": "Kalender Akademik UIN SGD",
        "keywords": "kalender akademik jadwal tanggal awal perkuliahan mulai perkuliahan masuk kuliah uts uas krs herregistrasi libur semester",
        "form_code": "SK Kalender Akademik UIN SGD",
        "syarat_berkas": [
            "Akses portal SALAM untuk jadwal KRS & pembayaran",
        ],
    },
    {
        "match": "pbak",
        "prefix": "PBAK",
        "kategori": "Pedoman PBAK Mahasiswa Baru",
        "keywords": "pbak ospek mahasiswa baru pengenalan budaya akademik tata tertib kehadiran sertifikat sanksi",
        "form_code": "Pedoman PBAK UIN SGD",
        "syarat_berkas": [
            "Bukti registrasi mahasiswa baru",
            "Kehadiran peserta & sertifikat kelulusan PBAK",
        ],
    },
    {
        "match": "skripsi",
        "prefix": "SKRIPSI",
        "kategori": "Pedoman Penulisan Skripsi, Tesis & Disertasi",
        "keywords": "skripsi tugas akhir proposal format sistematika penulisan margin spasi font kertas bab 1 pendahuluan kutipan daftar pustaka plagiasi",
        "form_code": "Pedoman Penulisan Skripsi, Tesis & Disertasi",
        "syarat_berkas": [
            "Draf Proposal / Naskah Skripsi sesuai format pedoman",
            "Lembar persetujuan dosen pembimbing",
        ],
    },
    {
        "match": "wisuda",
        "prefix": "WISUDA",
        "kategori": "Surat Edaran Pelaksanaan Wisuda 2026",
        "keywords": "wisuda kelulusan yudisium syarat daftar pendaftaran pelaksanaan ijazah toga jadwal sidang munaqosah",
        "form_code": "SE Pelaksanaan Wisuda 2026",
        "syarat_berkas": [
            "Berita acara lulus sidang munaqosah",
            "Surat bebas tanggungan perpustakaan",
        ],
    },
    {
        "match": "perkuliahan",
        "prefix": "KULIAH",
        "kategori": "Surat Edaran Penyelenggaraan Perkuliahan",
        "keywords": "perkuliahan awal perkuliahan mulai perkuliahan jadwal perkuliahan tatap muka daring luring absensi kehadiran dosen semester ganjil aturan kelas",
        "form_code": "SE Penyelenggaraan Perkuliahan",
        "syarat_berkas": [
            "KRS semester berjalan yang telah disetujui Dosen Wali",
        ],
    },
]


def get_profile(filename: str) -> dict:
    low = filename.lower()
    for p in DOC_PROFILES:
        if p["match"] in low:
            return p
    base = os.path.splitext(filename)[0]
    return {
        "prefix": "SOP",
        "kategori": base.replace("-", " ").replace("_", " "),
        "keywords": base.lower().replace("-", " ").replace("_", " "),
        "form_code": base,
        "syarat_berkas": ["Sesuai ketentuan pada dokumen resmi terkait"],
    }


def clean_page_text(text: str) -> str:
    text = re.sub(r"-\s*\n\s*", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_tables_as_sentences(page) -> str:
    """Mengubah baris tabel PDF Kalender Akademik menjadi kalimat terstruktur."""
    lines = []
    for table in (page.extract_tables() or []):
        for row in table:
            cells = [re.sub(r"\s+", " ", (c or "")).strip() for c in row]
            cells = [c for c in cells if c]
            if len(cells) < 2:
                continue
            low_row = " ".join(cells).lower()
            if "kegiatan" in low_row and ("tanggal" in low_row or "waktu" in low_row):
                continue
            if re.fullmatch(r"\d+\.?", cells[0]) and len(cells) >= 3:
                cells = cells[1:]
            lines.append(" : ".join(cells) + ".")
    return " ".join(lines)


def is_toc_or_noise(text: str) -> bool:
    low = text.lower()
    if len(text.split()) < 25:
        return True
    if len(re.findall(r"\.{4,}", text)) >= 3:
        return True
    if "daftar isi" in low[:120]:
        return True
    # Buang chunk konsiderans hukum murni ("Menimbang/Mengingat") yang tidak memuat aturan isi
    if (
        ("mengingat :" in low or "mengingat:" in low)
        and "memutuskan" not in low
        and "pasal" not in low
        and "ketentuan" not in low
    ):
        return True
    return False


def extract_heading_hint(raw_page_text: str) -> str:
    for line in raw_page_text.splitlines():
        s = line.strip()
        if re.match(r"^(BAB\s+[IVX0-9]+|PASAL\s+\d+|[A-Z]\.\s+[A-Z]|[0-9]+\.\s+[A-Z])", s):
            if 5 <= len(s) <= 85:
                return s
    return ""


def chunk_words(text: str, chunk_size: int = 165, overlap: int = 25):
    words = text.split()
    if len(words) <= chunk_size:
        return [text]
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk = " ".join(words[start:end])
        if len(chunk.split()) >= 25:
            chunks.append(chunk)
        if end == len(words):
            break
        start += chunk_size - overlap
    return chunks


def main():
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    kb_entries = list(CURATED_SCANNED_ENTRIES)

    print(f"{'Nama File PDF':<48} | {'Hal':<4} | {'Chunk':<5} | {'Status'}")
    print("-" * 85)

    for filename in sorted(os.listdir(RAW_DIR)):
        if not filename.lower().endswith(".pdf"):
            continue

        pdf_path = os.path.join(RAW_DIR, filename)
        profile = get_profile(filename)
        file_chunks = 0
        total_chars = 0
        last_heading = ""

        with pdfplumber.open(pdf_path) as pdf:
            num_pages = len(pdf.pages)
            for page_idx, page in enumerate(pdf.pages, start=1):
                raw_txt = page.extract_text() or ""
                total_chars += len(raw_txt.strip())

                heading = extract_heading_hint(raw_txt)
                if heading:
                    last_heading = heading

                # Khusus PDF Kalender Akademik, prioritaskan ekstraksi tabel agar jadwal rapi
                if profile["prefix"] == "KAL":
                    table_txt = extract_tables_as_sentences(page)
                    if len(table_txt.split()) >= 15:
                        raw_txt = table_txt

                cleaned = clean_page_text(raw_txt)
                if is_toc_or_noise(cleaned):
                    continue

                for chunk in chunk_words(cleaned, chunk_size=165, overlap=25):
                    file_chunks += 1
                    rujukan = f"Hal. {page_idx}"
                    if last_heading:
                        rujukan += f" ({last_heading})"

                    kb_entries.append(
                        {
                            "sop_id": f"{profile['prefix']}-{file_chunks:02d}",
                            "kategori": profile["kategori"],
                            "intent_desc": f"{profile['keywords']} {last_heading.lower()}".strip(),
                            "pasal_rujukan": rujukan,
                            "sumber_dokumen": filename,
                            "context": chunk,
                            "form_code": profile["form_code"],
                            "file_formulir": pdf_path.replace("\\", "/"),
                            "syarat_berkas": profile["syarat_berkas"],
                        }
                    )

        short_name = (filename[:45] + "...") if len(filename) > 48 else filename
        if total_chars < 100:
            status = "SCAN (tercakup via CURATED_ENTRIES)"
        else:
            status = "OK (Digital PDF)"

        print(f"{short_name:<48} | {num_pages:<4} | {file_chunks:<5} | {status}")

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(kb_entries, f, ensure_ascii=False, indent=2)

    print("-" * 85)
    print(f"SELESAI! Total {len(kb_entries)} entri tersimpan ke '{OUT_JSON}'.")


if __name__ == "__main__":
    main()