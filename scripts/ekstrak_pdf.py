import os
import re
import pdfplumber

RAW_DIR = "data/raw_pdf"
OUT_DIR = "data/extracted_txt"
os.makedirs(OUT_DIR, exist_ok=True)

def clean_text(text: str) -> str:
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

print(f"{'Nama File':<45} | {'Hal':<4} | {'Karakter':<9} | {'Status'}")
print("-" * 85)

for filename in sorted(os.listdir(RAW_DIR)):
    if not filename.lower().endswith(".pdf"):
        continue

    pdf_path = os.path.join(RAW_DIR, filename)
    pages_text = []

    with pdfplumber.open(pdf_path) as pdf:
        num_pages = len(pdf.pages)
        for idx, page in enumerate(pdf.pages, start=1):
            txt = page.extract_text() or ""
            if txt.strip():
                pages_text.append(f"--- HALAMAN {idx} ---\n{txt}")

    full_text = clean_text("\n\n".join(pages_text))
    char_count = len(full_text)

    if char_count < 100:
        status = "SCAN/GAMBAR (Perlu OCR / ketik manual)"
    else:
        status = "OK (Teks siap dipakai)"
        out_name = os.path.splitext(filename)[0] + ".txt"
        with open(os.path.join(OUT_DIR, out_name), "w", encoding="utf-8") as f:
            f.write(full_text)

    short_name = (filename[:42] + "...") if len(filename) > 45 else filename
    print(f"{short_name:<45} | {num_pages:<4} | {char_count:<9} | {status}")