import os
import sqlite3
import tempfile
from datetime import datetime, timedelta
import docx
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

import app
from sorter import evaluate_cv, extract_cv_text

def run_tests():
    print("=== 1. CHECK DATABASE INTEGRITY ===")
    conn = sqlite3.connect("recruitment.db")
    c = conn.cursor()
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [r[0] for r in c.fetchall()]
    print("Tables found:", tables)
    assert "settings" in tables and "applicants" in tables, "Tables missing!"

    c.execute("SELECT COUNT(*) FROM applicants")
    app_count = c.fetchone()[0]
    print(f"Total applicants in DB: {app_count}")

    c.execute("SELECT deadline, is_closed FROM settings WHERE id = 1")
    setting = c.fetchone()
    print(f"Settings row: deadline={setting[0]}, is_closed={setting[1]}")
    conn.close()

    print("\n=== 2. CHECK SORTER ACCURACY & ROBUSTNESS ===")
    # Test 1: Corrupted / Non-existent file
    s0, kw0 = evaluate_cv("non_existent_file.pdf")
    assert s0 == 0 and kw0 == [], "Non-existent file failed error handling!"
    print("Non-existent file error handling: PASSED")

    # Test 2: Knockout Fail (no cafe keywords)
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
        f_path = f.name
    doc = docx.Document()
    doc.add_paragraph("Saya akuntan pajak berpengalaman mengurus perpustakaan.")
    doc.save(f_path)
    s_fail, kw_fail = evaluate_cv(f_path)
    os.remove(f_path)
    assert s_fail == 0 and kw_fail == [], "Knockout rule failed!"
    print("Knockout rule: PASSED")

    # Test 3: False positive check (escape vs sca)
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
        f_path = f.name
    doc = docx.Document()
    doc.add_paragraph("Saya barista di cafe dengan pengalaman panitia escape.")
    doc.save(f_path)
    s_esc, kw_esc = evaluate_cv(f_path)
    os.remove(f_path)
    assert not any("Sertifikasi/SCA" in k for k in kw_esc), "False positive SCA on escape detected!"
    print("Word boundary protection (escape != sca): PASSED")

    # Test 4: Full points Barista CV (.docx)
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
        f_path = f.name
    doc = docx.Document()
    doc.add_paragraph("Barista kafe kopi dengan pengalaman 2 tahun.")
    doc.add_paragraph("Keahlian: latte art, manual brew, espresso, kasir, customer service, hospitality.")
    doc.add_paragraph("Memiliki sertifikat kompetensi barista SCA.")
    doc.save(f_path)
    s_full, kw_full = evaluate_cv(f_path)
    os.remove(f_path)
    print(f"Full score candidate: {s_full} points, keywords: {len(kw_full)}")
    assert s_full == 97, f"Expected 97, got {s_full}"
    print("Full scoring (97 points): PASSED")

    # Test 5: Full points Barista CV (.pdf)
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        pdf_path = f.name
    c_pdf = canvas.Canvas(pdf_path, pagesize=letter)
    c_pdf.drawString(50, 700, "Barista kafe kopi dengan pengalaman 2 tahun.")
    c_pdf.drawString(50, 680, "Keahlian: latte art, manual brew, espresso, kasir, customer service, hospitality.")
    c_pdf.drawString(50, 660, "Memiliki sertifikat kompetensi barista SCA.")
    c_pdf.save()
    s_pdf, kw_pdf = evaluate_cv(pdf_path)
    os.remove(pdf_path)
    print(f"Full score candidate (PDF): {s_pdf} points, keywords: {len(kw_pdf)}")
    assert s_pdf == 97, f"Expected 97, got {s_pdf}"
    print("PDF full scoring (97 points): PASSED")

    print("\n=== 3. CHECK WEB SECURITY & ROUTES ===")
    client = app.app.test_client()

    # Unauthenticated access to /dashboard should redirect to /login
    res_dash_unauth = client.get("/dashboard")
    assert res_dash_unauth.status_code == 302 and "/login" in res_dash_unauth.headers["Location"]
    print("Route protection (/dashboard without auth -> /login): PASSED")

    # Bad credentials rejected
    res_bad_login = client.post("/login", data={"username": "admin", "password": "wrongpassword"})
    assert b"Username atau password salah" in res_bad_login.data
    print("Auth security (bad password rejected): PASSED")

    # Good credentials accepted
    with client:
        res_login = client.post("/login", data={"username": "admin", "password": "admin123"}, follow_redirects=True)
        assert res_login.status_code == 200
        assert b"Dasbor Manajemen Rekrutmen" in res_login.data
        print("Admin Login: PASSED")
        
        # Check dashboard content
        res_dash = client.get("/dashboard")
        assert b"Top 10" in res_dash.data
        assert b"Tabel Hasil Peringkat Kandidat" in res_dash.data
        print("Dashboard rendering & Top 10 badges: PASSED")

        # Test process-ranking endpoint
        res_re_rank = client.post("/dashboard/process-ranking", follow_redirects=True)
        assert res_re_rank.status_code == 200
        assert b"Penyortiran selesai" in res_re_rank.data
        print("Re-ranking trigger (/dashboard/process-ranking): PASSED")

    print("\n=== 4. CHECK DEADLINE CLOSURE BEHAVIOR ===")
    future_deadline = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%dT23:59")
    past_deadline = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%dT23:59")

    # Test expired deadline closure
    with client:
        client.post("/login", data={"username": "admin", "password": "admin123"})
        client.post("/dashboard/update-settings", data={"action_toggle": "open", "deadline": past_deadline})

    res_public_expired = client.get("/")
    assert b"Pendaftaran Telah Ditutup" in res_public_expired.data
    assert b"Batas waktu (deadline) pendaftaran telah berakhir" in res_public_expired.data
    print("Expired deadline lockdown: PASSED")

    # Test setting manual closure with valid future deadline
    with client:
        client.post("/login", data={"username": "admin", "password": "admin123"})
        client.post("/dashboard/update-settings", data={"action_toggle": "close", "deadline": future_deadline})
        
    # Check public page when closed
    res_public_closed = client.get("/")
    assert b"Pendaftaran Telah Ditutup" in res_public_closed.data
    assert b"Formulir Pengajuan Lamaran" not in res_public_closed.data
    print("Closed registration lockdown (form hidden when closed): PASSED")

    # Reopen registration with valid future deadline
    with client:
        client.post("/login", data={"username": "admin", "password": "admin123"})
        client.post("/dashboard/update-settings", data={"action_toggle": "open", "deadline": future_deadline})
        
    res_public_open = client.get("/")
    assert b"Formulir Pengajuan Lamaran" in res_public_open.data
    print("Open registration restored (future deadline): PASSED")

    print("\n=============================================")
    print("  HASIL: SEMUA KOMPONEN BERJALAN 100% AMAN!  ")
    print("=============================================")

if __name__ == "__main__":
    run_tests()
