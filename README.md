# Sistem Penyortiran & Pemeringkatan CV Otomatis untuk Rekrutmen Staf Kafe

Aplikasi web modern berbasis **Python (Flask)**, **SQLite**, dan **Tailwind CSS (CDN)** untuk otomatisasi proses penyortiran, pembacaan, penilaian skor (scoring), dan pemeringkatan berkas Curriculum Vitae (.pdf & .docx) calon staf kafe / barista.

---

## 📁 Struktur Direktori & File

```
d:/KP FINAL/
│
├── requirements.txt         # Daftar pustaka (Flask, pdfplumber, python-docx, Werkzeug)
├── sorter.py                # Algoritma ekstraksi teks CV, Knockout Rule, dan pembobotan skor
├── app.py                   # Server utama Flask, routing, database SQLite, auth session admin
├── seed_sample_data.py      # Script simulasi data 12 pelamar contoh dengan CV otomatis
├── recruitment.db           # Database SQLite (tabel settings & applicants)
├── uploads/                 # Direktori penyimpanan file CV pelamar (.pdf / .docx)
└── templates/
    ├── index.html           # Halaman publik formulir pengiriman lamaran CV
    ├── login.html           # Halaman autentikasi login administrator
    └── dashboard.html       # Dasbor admin: manajemen deadline, re-rank, dan tabel Top 10
```

---

## ⚡ Fitur Utama

1. **Halaman Publik Pelamar (`/`)**:
   - Informasi batas waktu (deadline) pendaftaran dinamis.
   - Pengecekan otomatis status pendaftaran. Jika waktu telah melewati deadline atau ditutup manual oleh admin, formulir terkunci secara otomatis.
   - Formulir pendaftaran pelamar: Nama Lengkap, Nomor Kontak (WhatsApp/Email), dan unggah berkas CV (.pdf & .docx).
   - Penamaan berkas aman dengan `secure_filename` dan prefix timestamp.

2. **Logika Algoritma Penilaian CV (`sorter.py`)**:
   - **Ekstraksi Teks Case-Insensitive**: Mendukung file `.pdf` (via `pdfplumber`) dan `.docx` (via `python-docx` termasuk isi tabel dan paragraf).
   - **Knockout Rule**: CV wajib mengandung minimal salah satu kata kunci: `["kopi", "coffee", "barista", "cafe", "kafe", "f&b"]`. Jika tidak ditemukan, langsung gugur dengan skor `0` dan daftar kata kunci kosong.
   - **Keyword Weights**:
     - `barista`: 15 poin
     - `latte art`: 12 poin
     - `manual brew`: 10 poin
     - `espresso`: 8 poin
     - `customer service`: 7 poin
     - `kasir`: 5 poin
     - `hospitality`: 5 poin
   - **Bonus Rules**:
     - `pengalaman 2 tahun` / `lebih dari 2 tahun`: +20 poin
     - `pengalaman 1 tahun` / `1 tahun`: +10 poin
     - `sertifikat` / `sca`: +15 poin

3. **Dasbor Manajemen Admin (`/dashboard`)**:
   - Proteksi sesi Flask login (Kredensial: Username: `admin`, Password: `admin123`).
   - Panel kontrol deadline (ubah tanggal & jam) serta saklar buka/tutup pendaftaran manual.
   - Tombol **"Proses & Ranking Semua CV"** untuk mengevaluasi ulang semua CV pelamar.
   - Tabel pemeringkatan kandidat dengan badge detail kata kunci terdeteksi dan skor.
   - **Penanda Khusus Top 10**: Baris kandidat peringkat 1 hingga 10 dengan skor > 0 otomatis diberi highlight warna hijau muda (`bg-green-50`) dan badge `"Top 10"`.
   - Tombol akses cepat **"Lihat CV"** untuk membuka berkas asli kandidat.

---

## 🚀 Panduan Instalasi & Menjalankan Aplikasi

### 1. Instalasi Dependensi
Buka terminal (Command Prompt / PowerShell) di folder proyek:
```bash
pip install -r requirements.txt
```

### 2. (Opsional) Mengisi Data Contoh Pelamar
Untuk langsung mencoba dasbor dengan 12 pelamar simulasi (lengkap dengan CV berformat .docx):
```bash
python seed_sample_data.py
```

### 3. Menjalankan Server Flask
Jalankan perintah berikut:
```bash
python app.py
```
Aplikasi akan berjalan di:
- **Portal Pelamar**: [http://127.0.0.1:5000/](http://127.0.0.1:5000/)
- **Halaman Login Admin**: [http://127.0.0.1:5000/login](http://127.0.0.1:5000/login)
  - Username: `admin`
  - Password: `admin123`
- **Dasbor Admin**: [http://127.0.0.1:5000/dashboard](http://127.0.0.1:5000/dashboard)
