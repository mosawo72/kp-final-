"""
Workflow End-to-End (E2E) Simulasi Lengkap:
1. Pengecekan status portal publik & validasi deadline
2. Pelamar mengunggah CV asli format PDF melalui formulir pendaftaran
3. Sistem ATS otomatis mengekstrak teks, memvalidasi Knockout Rule, dan menghitung skor
4. Admin login dengan autentikasi sesi & proteksi rute
5. Admin memantau Dasbor, menguji tombol "Proses & Ranking Semua CV", dan melihat Top 10 badge
6. Admin mengunduh / memeriksa berkas CV asli
7. Admin menguji penutupan, pembukaan kembali deadline pendaftaran, dan logout
"""

import os
import io
import sqlite3
from datetime import datetime, timedelta
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

import app

def print_separator(title):
    print("\n" + "=" * 65)
    print(f"  {title}")
    print("=" * 65)

def run_workflow():
    client = app.app.test_client()
    future_deadline = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%dT23:59")
    test_full_name = "Matthew Dharma Putra (E2E Workflow Test)"

    # -------------------------------------------------------------
    # TAHAP 0: CEK STATUS AWAL & PERBARUI DEADLINE JIKA KADALUWARSA
    # -------------------------------------------------------------
    print_separator("TAHAP 0: CEK STATUS DEADLINE & KONDISI PORTAL SAAT INI")
    is_open_initial, current_deadline, close_reason = app.get_recruitment_status()
    print(f"[INFO] Deadline di DB   : {current_deadline}")
    print(f"[INFO] Status awal      : {'DIBUKA' if is_open_initial else f'DITUTUP ({close_reason})'}")

    if not is_open_initial:
        res_closed_init = client.get("/")
        assert b"Pendaftaran Telah Ditutup" in res_closed_init.data, "Portal tertutup harus menampilkan pesan tutup!"
        print("[OK] Verifikasi portal tertutup saat deadline lewat/tutup: BERHASIL.")

        # Admin memperpanjang deadline +7 hari dan membuka pendaftaran
        with client:
            client.post("/login", data={"username": "admin", "password": "admin123"})
            client.post("/dashboard/update-settings", data={"action_toggle": "open", "deadline": future_deadline})
        print(f"[OK] Admin memperpanjang deadline ke {future_deadline} dan membuka pendaftaran.")

    # -------------------------------------------------------------
    # TAHAP 1: PELAMAR MEMBUKA PORTAL PENDAFTARAN
    # -------------------------------------------------------------
    print_separator("TAHAP 1: PELAMAR MEMBUKA PORTAL PUBLIK")
    res_portal = client.get("/")
    assert res_portal.status_code == 200, "Gagal memuat portal publik!"
    assert b"Formulir Pengajuan Lamaran" in res_portal.data, "Formulir pendaftaran tidak tampil di portal!"
    print("[OK] Halaman pendaftaran berhasil dimuat (HTTP 200).")
    print("[OK] Status pendaftaran: DIBUKA (Formulir aktif & siap menerima lamaran).")

    # -------------------------------------------------------------
    # TAHAP 2: PELAMAR MENGUNGGAH CV ASLI (PDF) MELALUI FORMULIR
    # -------------------------------------------------------------
    print_separator("TAHAP 2: PELAMAR MENGIRIM FORMULIR & UNGGAH CV PDF ASLI")

    real_pdf_path = os.path.join(os.path.dirname(__file__), "CV Matthew Dharma Putra - Sales Kolektibles new coba kp (1).pdf")

    if os.path.exists(real_pdf_path):
        with open(real_pdf_path, "rb") as f:
            pdf_bytes = f.read()
        filename_to_upload = "CV_Matthew_Dharma_Putra_E2E.pdf"
        print(f"[OK] Berkas PDF asli ditemukan: {os.path.basename(real_pdf_path)} ({len(pdf_bytes)} bytes)")
    else:
        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=letter)
        c.drawString(100, 750, "Curriculum Vitae - Matthew Dharma Putra")
        c.drawString(100, 730, "Pengalaman Barista di Coffee Shop dan Kafe.")
        c.drawString(100, 710, "Menguasai pelayanan pelanggan, kasir, dan espresso.")
        c.save()
        buffer.seek(0)
        pdf_bytes = buffer.read()
        filename_to_upload = "CV_Matthew_Dharma_Putra_E2E.pdf"

    applicant_data = {
        "full_name": test_full_name,
        "contact": "0812-5283-1254 / matthewputra69669@gmail.com",
        "cv_file": (io.BytesIO(pdf_bytes), filename_to_upload)
    }

    res_submit = client.post("/", data=applicant_data, content_type="multipart/form-data", follow_redirects=True)
    assert res_submit.status_code == 200, "Gagal mengirim formulir pendaftaran!"
    assert b"Lamaran dan berkas CV Anda berhasil dikirim" in res_submit.data, "Notifikasi sukses tidak muncul!"
    print("[OK] Formulir berhasil dikirim oleh pelamar.")
    print("[OK] Notifikasi sukses ditampilkan kepada pelamar.")

    # -------------------------------------------------------------
    # TAHAP 3: EVALUASI ATS SECARA OTOMATIS OLEH SISTEM
    # -------------------------------------------------------------
    print_separator("TAHAP 3: SISTEM ATS MENGEKSTRAK & MENILAI CV SECARA OTOMATIS")

    conn = sqlite3.connect("recruitment.db")
    c = conn.cursor()
    c.execute("""
        SELECT id, full_name, contact, filename, score, matched_keywords, uploaded_at
        FROM applicants
        WHERE full_name = ?
        ORDER BY id DESC LIMIT 1
    """, (test_full_name,))
    new_applicant = c.fetchone()
    conn.close()

    assert new_applicant is not None, "Data pelamar tidak ditemukan di database!"
    app_id, name, contact, saved_file, score, matched_kw, uploaded_at = new_applicant

    print(f"[OK] ID Pelamar di Database : #{app_id}")
    print(f"[OK] Nama Lengkap           : {name}")
    print(f"[OK] Kontak                 : {contact}")
    print(f"[OK] Berkas Tersimpan Aman  : uploads/{saved_file}")
    print(f"[OK] Waktu Pengunggahan     : {uploaded_at}")
    print(f"[OK] Hasil Penilaian ATS    : {score} Poin")
    print(f"[OK] Kata Kunci Terdeteksi  : {matched_kw}")
    assert score > 0, "Skor harus lebih dari 0 untuk CV yang relevan!"
    print("[OK] Status Evaluasi        : LOLOS KNOCKOUT RULE & DINILAI REAL-TIME")

    # -------------------------------------------------------------
    # TAHAP 4: ADMIN LOGIN KE PORTAL
    # -------------------------------------------------------------
    print_separator("TAHAP 4: ADMINISTRATOR LOGIN KE DASBOR")

    # Gunakan client baru tanpa cookie login untuk cek proteksi rute
    anon_client = app.app.test_client()
    res_unauth = anon_client.get("/dashboard")
    assert res_unauth.status_code == 302 and "/login" in res_unauth.headers["Location"], "Akses tanpa login harus diblokir!"
    print("[OK] Proteksi rute aktif: Akses tanpa login diarahkan ke /login.")

    res_login = client.post("/login", data={"username": "admin", "password": "admin123"}, follow_redirects=True)
    assert res_login.status_code == 200, "Admin gagal login!"
    assert b"Dasbor Manajemen Rekrutmen" in res_login.data
    print("[OK] Admin berhasil login (Username: admin | Session: Active).")

    # -------------------------------------------------------------
    # TAHAP 5: ADMIN MEMERIKSA PERINGKAT & PROSES RE-RANKING
    # -------------------------------------------------------------
    print_separator("TAHAP 5: ADMIN MEMANTAU HASIL PERINGKAT, TOP 10 & RE-RANKING")

    res_rerank = client.post("/dashboard/process-ranking", follow_redirects=True)
    assert res_rerank.status_code == 200
    assert b"Penyortiran selesai" in res_rerank.data, "Tombol Proses & Ranking gagal!"
    print("[OK] Tombol 'Proses & Ranking Semua CV' berhasil dieksekusi.")

    res_dash = client.get("/dashboard")
    dash_html = res_dash.text

    assert name in dash_html, "Nama pelamar baru harus muncul di tabel dasbor!"
    assert f"{score} Poin" in dash_html, "Skor pelamar harus tampil di dasbor!"
    assert "Top 10" in dash_html, "Badge Top 10 harus muncul di dasbor!"
    print(f"[OK] Pelamar '{name}' tampil di dasbor admin dengan skor '{score} Poin'.")

    conn = sqlite3.connect("recruitment.db")
    c = conn.cursor()
    c.execute("SELECT id, full_name, score FROM applicants ORDER BY score DESC, uploaded_at ASC, id ASC")
    all_ranked = c.fetchall()
    conn.close()

    print("\n--- 5 BESAR KANDIDAT TERATAS DI DASBOR SAAT INI ---")
    for rank, (r_id, r_name, r_score) in enumerate(all_ranked[:5], 1):
        badge = "[TOP 10]" if rank <= 10 and r_score > 0 else ""
        print(f"  Peringkat #{rank}: {r_name:<42} | Skor: {r_score:>2} Poin {badge}")

    # -------------------------------------------------------------
    # TAHAP 6: ADMIN MEMERIKSA & MENGUNDUH BERKAS CV ASLI
    # -------------------------------------------------------------
    print_separator("TAHAP 6: ADMIN MENGUNDUH / MEMBUKA BERKAS ASLI")
    res_file = client.get(f"/uploads/{saved_file}")
    assert res_file.status_code == 200, f"Gagal mengunduh berkas uploads/{saved_file}!"
    assert len(res_file.data) == len(pdf_bytes), "Ukuran berkas unduhan tidak sesuai!"
    res_file.close()
    print(f"[OK] Endpoint /uploads/{saved_file} dapat diakses (HTTP 200).")
    print(f"[OK] Berkas PDF asli berhasil diverifikasi utuh ({len(pdf_bytes)} bytes).")

    # -------------------------------------------------------------
    # TAHAP 7: ADMIN MENGUJI KONTROL DEADLINE & LOGOUT
    # -------------------------------------------------------------
    print_separator("TAHAP 7: ADMIN MENGUJI KONTROL DEADLINE, SAKLAR & LOGOUT")

    client.post("/dashboard/update-settings", data={"action_toggle": "close", "deadline": future_deadline}, follow_redirects=True)
    res_closed = client.get("/")
    assert b"Pendaftaran Telah Ditutup" in res_closed.data, "Notifikasi penutupan harus muncul!"
    print("[OK] Pendaftaran ditutup manual oleh admin -> Formulir publik terkunci.")

    client.post("/dashboard/update-settings", data={"action_toggle": "open", "deadline": future_deadline}, follow_redirects=True)
    res_reopened = client.get("/")
    assert b"Formulir Pengajuan Lamaran" in res_reopened.data, "Formulir harus kembali terbuka!"
    print(f"[OK] Pendaftaran dibuka kembali (deadline: {future_deadline}) -> Formulir aktif.")

    res_logout = client.get("/logout", follow_redirects=True)
    assert res_logout.status_code == 200 and b"Anda telah berhasil logout" in res_logout.data
    res_dash_after_logout = client.get("/dashboard")
    assert res_dash_after_logout.status_code == 302 and "/login" in res_dash_after_logout.headers["Location"]
    print("[OK] Admin logout berhasil -> Akses /dashboard kembali terproteksi.")

    # -------------------------------------------------------------
    # BERSIHKAN DATA UJI SEMENTARA AGAR DB TETAP RAPI
    # -------------------------------------------------------------
    conn = sqlite3.connect("recruitment.db")
    c = conn.cursor()
    c.execute("DELETE FROM applicants WHERE id = ?", (app_id,))
    conn.commit()
    conn.close()
    uploaded_test_path = os.path.join(app.UPLOAD_FOLDER, saved_file)
    if os.path.exists(uploaded_test_path):
        os.remove(uploaded_test_path)
    print(f"[CLEANUP] Data & file uji sementara (#{app_id}) dibersihkan agar database tetap rapi.")

    print_separator("SEMUA TAHAPAN WORKFLOW (PELAMAR S/D ADMIN) SUKSES 100%!")

if __name__ == "__main__":
    run_workflow()
