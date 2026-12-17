import os
import re
import pdfplumber
import docx

KITCHEN_KEYWORDS = [
    ("Cook / Kitchen Staff", 15, r"\b(?:cook|kitchen\s*staff?|staff?\s*dapur|juru\s*masak)\b"),
    ("Cooking", 12, r"\b(?:cooking|memasak)\b"),
    ("Plating", 7, r"\b(?:plating|penyajian\s+makanan)\b"),
]

# Syarat Eliminasi Wajib (Knockout Rule)
# Minimal salah satu kata berikut harus ada di CV
KNOCKOUT_PATTERNS = [
    r"\bkopi\b",
    r"\bcoffee\b",
    r"\bbarista\b",
    r"\bcafe\b",
    r"\bkafe\b",
    r"\bf\s*&\s*b\b",
    r"\bfood\s*(?:and|&)\s*beverage\b",
    *(pattern for _, _, pattern in KITCHEN_KEYWORDS),
]

# Bobot Kata Kunci Utama
KEYWORD_DEFINITIONS = [
    ("Barista", 15, r"\bbarista\b"),
    ("Latte Art", 12, r"\blatte\s*art\b"),
    ("Manual Brew", 10, r"\bmanual\s*brew\b"),
    ("Espresso", 8, r"\bespresso\b"),
    ("Customer Service", 7, r"\bcustomer\s*service\b|\bpelayanan\s*pelanggan\b"),
    ("Kasir", 5, r"\bkasir\b|\bcashier\b"),
    ("Hospitality", 5, r"\bhospitality\b"),
    *KITCHEN_KEYWORDS,
]

def extract_text_from_pdf(file_path: str) -> str:
    """Ekstraksi teks dari file PDF menggunakan pdfplumber dengan error handling."""
    extracted_text = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                extracted_text.append(text)
    return "\n".join(extracted_text)

def extract_text_from_docx(file_path: str) -> str:
    """Ekstraksi teks dari file DOCX menggunakan python-docx (paragraf & tabel)."""
    doc = docx.Document(file_path)
    extracted_text = []
    
    # Ekstraksi paragraf
    for para in doc.paragraphs:
        if para.text.strip():
            extracted_text.append(para.text)
            
    # Ekstraksi isi tabel (biasanya dalam template CV)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    extracted_text.append(cell.text)
                    
    return "\n".join(extracted_text)

def extract_cv_text(file_path: str) -> str:
    """Mendeteksi format file (.pdf/.docx) dan mengekstrak teks dengan aman."""
    if not os.path.exists(file_path):
        return ""

    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    elif ext in [".docx", ".doc"]:
        return extract_text_from_docx(file_path)
    return ""

def evaluate_cv(file_path: str) -> tuple[int, list[str]]:
    """
    Mengevaluasi dokumen CV berdasarkan Knockout Rule, Bobot Kata Kunci, dan Bonus.
    Mengembalikan tuple: (total_score, matched_keywords_list)
    """
    try:
        raw_text = extract_cv_text(file_path)
    except Exception as e:
        print(f"Error mengekstrak teks dari {file_path}: {e}")
        return 0, []

    if not raw_text or not raw_text.strip():
        return 0, []

    # Normalisasi teks ke lowercase
    text = raw_text.lower()

    # 1. KNOCKOUT RULE
    # CV wajib mengandung minimal satu kata kunci kafe, F&B, atau dapur.
    has_knockout_match = any(re.search(pat, text, re.IGNORECASE) for pat in KNOCKOUT_PATTERNS)
    if not has_knockout_match:
        # Jika tidak ditemukan satu pun, langsung kembalikan skor 0 dan daftar kosong
        return 0, []

    total_score = 0
    matched_keywords = []

    # 2. KEYWORD WEIGHTS (Menggunakan word boundary regex agar akurat)
    for label, weight, pattern in KEYWORD_DEFINITIONS:
        if re.search(pattern, text, re.IGNORECASE):
            total_score += weight
            matched_keywords.append(f"{label} (+{weight})")

    # 3. BONUS RULES
    # Bonus Pengalaman (diprioritaskan 2+ tahun terlebih dahulu)
    if (re.search(r"\b(?:pengalaman|pengalaman kerja)?\s*(?:lebih dari\s*)?2\s*tahun\b", text, re.IGNORECASE) 
            or "lebih dari 2 tahun" in text 
            or "2+ tahun" in text):
        total_score += 20
        matched_keywords.append("Pengalaman 2+ Tahun (+20)")
    elif (re.search(r"\b(?:pengalaman|pengalaman kerja)?\s*1\s*tahun\b", text, re.IGNORECASE) 
            or "1 tahun" in text):
        total_score += 10
        matched_keywords.append("Pengalaman 1 Tahun (+10)")

    # Bonus Sertifikasi (SCA / Sertifikat)
    # Gunakan \bsca\b agar tidak salah mendeteksi kata 'escape', 'scale', dsb.
    if re.search(r"\bsertifikat\b|\bsertifikasi\b|\bsca\b", text, re.IGNORECASE):
        total_score += 15
        matched_keywords.append("Sertifikasi/SCA (+15)")

    return total_score, matched_keywords
