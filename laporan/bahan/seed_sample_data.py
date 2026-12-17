"""
Script pembantu opsional untuk mengisi data simulasi pelamar (seed sample applicants)
lengkap dengan pembuatan file CV .docx di folder uploads/ dan perhitungan skor otomatis.
"""

import os
import docx
from datetime import datetime, timedelta
import sqlite3
from sorter import evaluate_cv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "recruitment.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

CANDIDATES = [
    {
        "name": "Budi Santoso",
        "contact": "0812-3456-7801",
        "content": (
            "Curriculum Vitae - Budi Santoso\n"
            "Posisi yang dilamar: Head Barista / Senior Barista di Kafe Kopi.\n"
            "Pengalaman kerja lebih dari 2 tahun di bidang coffee shop dan F&B.\n"
            "Keahlian teknis: mahir mengoperasikan mesin espresso, teknik latte art tulip dan swan, "
            "manual brew (V60, Aeropress), pengelolaan kasir POS, dan standar customer service hospitality tinggi.\n"
            "Sertifikasi: Memiliki sertifikat Barista Foundation dari SCA."
        )
    },
    {
        "name": "Siti Nurhaliza",
        "contact": "siti.barista@gmail.com",
        "content": (
            "Resume - Siti Nurhaliza\n"
            "Spesialis Barista Kafe dengan pengalaman 2 tahun di specialty coffee.\n"
            "Keahlian: kalibrasi espresso harian, latte art, manual brew pour over, kasir, dan customer service ramah.\n"
            "Memiliki sertifikat kejuaraan latte art daerah."
        )
    },
    {
        "name": "Rian Hidayat",
        "contact": "0857-1122-3344",
        "content": (
            "CV - Rian Hidayat\n"
            "Barista antusias dengan pengalaman 1 tahun di kedai kopi lokal.\n"
            "Terampil menyeduh manual brew dan espresso based drinks, kasir, hospitality ramah kepada pelanggan."
        )
    },
    {
        "name": "Dewi Anggraini",
        "contact": "dewi.ang@yahoo.com",
        "content": (
            "Profil Lamaran - Dewi Anggraini\n"
            "Berpengalaman sebagai kasir dan staf hospitality di restoran f&b dan coffee bistro selama 1 tahun (1 tahun).\n"
            "Memiliki pemahaman dasar tentang seduh kopi dan customer service ramah."
        )
    },
    {
        "name": "Fajar Ramadhan",
        "contact": "0813-9988-7766",
        "content": (
            "CV Fajar Ramadhan - Barista & Cafe Staff\n"
            "Pengalaman: 2 tahun di industri kafe dan coffee roasting.\n"
            "Keahlian: espresso extraction, manual brew single origin, latte art, kasir, dan service."
        )
    },
    {
        "name": "Maya Indah",
        "contact": "maya.indah@gmail.com",
        "content": (
            "Resume Maya Indah\n"
            "Lulusan hospitality perhotelan, berminat kerja di kafe sebagai kasir dan barista junior.\n"
            "Pengalaman magang f&b 1 tahun, menguasai customer service dan dasar espresso kopi."
        )
    },
    {
        "name": "Ahmad Fauzi",
        "contact": "0821-4455-6677",
        "content": (
            "Curriculum Vitae - Ahmad Fauzi\n"
            "Barista berpengalaman 2 tahun (pengalaman 2 tahun) di beberapa cafe ternama.\n"
            "Menguasai manual brew, espresso, latte art, kasir, dan bersertifikat SCA Barista Skills."
        )
    },
    {
        "name": "Citra Lestari",
        "contact": "citra.lestari@gmail.com",
        "content": (
            "CV Citra Lestari\n"
            "Staf Kafe Kopi dengan fokus pada customer service dan hospitality prima selama 1 tahun.\n"
            "Paham pengoperasian kasir dan pembuatan minuman coffee dasar."
        )
    },
    {
        "name": "Dimas Wicaksono",
        "contact": "0896-1234-5678",
        "content": (
            "Curriculum Vitae - Dimas Wicaksono\n"
            "Barista pemula dengan antusiasme tinggi di dunia coffee shop dan kafe.\n"
            "Menguasai dasar espresso dan manual brew."
        )
    },
    {
        "name": "Putri Ayu",
        "contact": "putri.ayu@gmail.com",
        "content": (
            "CV Putri Ayu\n"
            "Pengalaman 1 tahun di industri f&b dan kafe sebagai server dan kasir dengan hospitality tinggi."
        )
    },
    {
        "name": "Eko Prasetyo",
        "contact": "0819-8765-4321",
        "content": (
            "Curriculum Vitae - Eko Prasetyo\n"
            "Pengalaman: Teknisi Komputer dan Desain Grafis selama 3 tahun.\n"
            "Keahlian: Hardware PC, Jaringan LAN, Adobe Photoshop, Corel Draw.\n"
            "Tidak memiliki riwayat pekerjaan di bidang makanan minuman."
        )
    },
    {
        "name": "Gita Permata",
        "contact": "gita.permata@hotmail.com",
        "content": (
            "Resume - Gita Permata\n"
            "Akuntan Pajak dan Finance Staff selama 2 tahun di perusahaan manufaktur logam.\n"
            "Keahlian: Microsoft Excel, SAP, Laporan Keuangan, Audit Pajak."
        )
    }
]

def seed():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    print("Membuat file CV simulasi dan memasukkan data pelamar...")
    
    for idx, cand in enumerate(CANDIDATES, 1):
        # Buat dokumen DOCX
        doc = docx.Document()
        doc.add_heading(f"CV - {cand['name']}", level=1)
        for line in cand["content"].split("\n"):
            doc.add_paragraph(line)
            
        timestamp = (datetime.now() - timedelta(hours=idx * 2)).strftime("%Y%m%d_%H%M%S")
        safe_name = f"{timestamp}_{cand['name'].lower().replace(' ', '_')}_cv.docx"
        file_path = os.path.join(UPLOAD_FOLDER, safe_name)
        doc.save(file_path)
        
        # Hitung skor
        score, matched_kw = evaluate_cv(file_path)
        kw_str = ", ".join(matched_kw)
        uploaded_at = (datetime.now() - timedelta(hours=idx * 2)).strftime("%Y-%m-%d %H:%M:%S")
        
        cursor.execute("""
            INSERT INTO applicants (full_name, contact, filename, score, matched_keywords, uploaded_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (cand["name"], cand["contact"], safe_name, score, kw_str, uploaded_at))
        
        print(f"[{idx}/12] {cand['name']} -> Skor: {score} | Keywords: {len(matched_kw)}")

    conn.commit()
    conn.close()
    print("\n[SUCCESS] Berhasil memasukkan 12 data pelamar sampel ke recruitment.db!")

if __name__ == "__main__":
    seed()
