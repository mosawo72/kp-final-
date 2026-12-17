import os
import sqlite3
from datetime import datetime, timedelta
from functools import wraps
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    send_from_directory
)
from werkzeug.utils import secure_filename
from sorter import evaluate_cv

app = Flask(__name__)
app.secret_key = "kafe_rekrutmen_super_secret_key_2026"

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "recruitment.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = {"pdf", "docx"}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # Maksimal 16MB per file

# Pastikan direktori uploads tersedia
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def get_db():
    """Membuka koneksi ke SQLite database dengan row_factory dictionary."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Inisialisasi tabel settings dan applicants jika belum ada."""
    with get_db() as conn:
        cursor = conn.cursor()
        
        # 1. Tabel settings
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY,
                deadline TEXT NOT NULL,
                is_closed INTEGER DEFAULT 0
            )
        """)
        
        # 2. Tabel applicants
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS applicants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                contact TEXT NOT NULL,
                filename TEXT NOT NULL,
                score INTEGER DEFAULT 0,
                matched_keywords TEXT DEFAULT '',
                uploaded_at TEXT NOT NULL
            )
        """)
        
        # Cek apakah settings sudah memiliki data default
        cursor.execute("SELECT COUNT(*) FROM settings")
        if cursor.fetchone()[0] == 0:
            default_deadline = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%dT23:59")
            cursor.execute(
                "INSERT INTO settings (id, deadline, is_closed) VALUES (1, ?, 0)",
                (default_deadline,)
            )
        conn.commit()


def allowed_file(filename: str) -> bool:
    """Validasi ekstensi file hanya .pdf dan .docx."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def get_recruitment_status():
    """
    Mengambil status rekrutmen terkini.
    Return: (is_open: bool, deadline_str: str, reason: str)
    """
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT deadline, is_closed FROM settings WHERE id = 1")
        setting = cursor.fetchone()

    if not setting:
        return False, "", "Pengaturan rekrutmen belum diatur."

    deadline_str = setting["deadline"]
    is_closed = setting["is_closed"] == 1

    if is_closed:
        return False, deadline_str, "Pendaftaran telah ditutup manual oleh Administrator."

    try:
        clean_deadline = deadline_str.replace("T", " ")
        if len(clean_deadline) == 16:
            deadline_dt = datetime.strptime(clean_deadline, "%Y-%m-%d %H:%M")
        else:
            deadline_dt = datetime.strptime(clean_deadline, "%Y-%m-%d %H:%M:%S")

        if datetime.now() > deadline_dt:
            return False, deadline_str, "Batas waktu (deadline) pendaftaran telah berakhir."
    except Exception as e:
        print(f"Error parsing deadline: {e}")

    return True, deadline_str, ""


def admin_required(f):
    """Decorator untuk memproteksi endpoint admin."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("logged_in"):
            flash("Silakan login sebagai admin untuk mengakses halaman ini.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


# ------------------- PUBLIC ROUTES -------------------

@app.route("/", methods=["GET", "POST"])
def index():
    """Halaman publik pendaftaran untuk pelamar mengunggah CV."""
    is_open, deadline_str, close_reason = get_recruitment_status()

    formatted_deadline = deadline_str
    try:
        clean_deadline = deadline_str.replace("T", " ")
        if len(clean_deadline) == 16:
            dt = datetime.strptime(clean_deadline, "%Y-%m-%d %H:%M")
        else:
            dt = datetime.strptime(clean_deadline, "%Y-%m-%d %H:%M:%S")
        formatted_deadline = dt.strftime("%d %B %Y jam %H:%M WIB")
    except Exception:
        pass

    if request.method == "POST":
        if not is_open:
            flash(f"Pendaftaran tidak dapat diproses: {close_reason}", "danger")
            return redirect(url_for("index"))

        full_name = request.form.get("full_name", "").strip()
        contact = request.form.get("contact", "").strip()
        file = request.files.get("cv_file")

        if not full_name or not contact:
            flash("Nama Lengkap dan Kontak wajib diisi!", "warning")
            return redirect(url_for("index"))

        if not file or file.filename == "":
            flash("Silakan pilih file CV dalam format .pdf atau .docx!", "warning")
            return redirect(url_for("index"))

        if not allowed_file(file.filename):
            flash("Format file tidak didukung! Hanya diperbolehkan format .pdf dan .docx.", "danger")
            return redirect(url_for("index"))

        # Penamaan file aman dengan timestamp prefix
        safe_name = secure_filename(file.filename)
        timestamp_prefix = datetime.now().strftime("%Y%m%d_%H%M%S")
        saved_filename = f"{timestamp_prefix}_{safe_name}"
        destination_path = os.path.join(app.config["UPLOAD_FOLDER"], saved_filename)

        file.save(destination_path)

        # Evaluasi langsung isi berkas CV secara otomatis
        score, matched_keywords = evaluate_cv(destination_path)
        keywords_str = ", ".join(matched_keywords)

        # Simpan ke database beserta hasil skor dan kata kunci
        uploaded_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO applicants (full_name, contact, filename, score, matched_keywords, uploaded_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (full_name, contact, saved_filename, score, keywords_str, uploaded_at))
            conn.commit()

        flash("Lamaran dan berkas CV Anda berhasil dikirim! Sistem telah selesai menganalisis CV Anda.", "success")
        return redirect(url_for("index"))

    return render_template(
        "index.html",
        is_open=is_open,
        deadline=formatted_deadline,
        raw_deadline=deadline_str,
        close_reason=close_reason
    )


# ------------------- AUTH ROUTES -------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    """Halaman login khusus admin."""
    if session.get("logged_in"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        # Kredensial spesifikasi: admin / admin123
        if username == "admin" and password == "admin123":
            session["logged_in"] = True
            session["username"] = username
            flash("Login berhasil! Selamat datang di Dasbor Rekrutmen.", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Username atau password salah! Silakan coba lagi.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    """Keluar dari sesi admin."""
    session.clear()
    flash("Anda telah berhasil logout.", "info")
    return redirect(url_for("login"))


# ------------------- ADMIN DASHBOARD ROUTES -------------------

@app.route("/dashboard")
@admin_required
def dashboard():
    """Dasbor admin untuk pengelolaan pendaftaran dan melihat peringkat CV."""
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Pengaturan rekrutmen
        cursor.execute("SELECT deadline, is_closed FROM settings WHERE id = 1")
        setting = cursor.fetchone()
        
        # Seluruh pelamar diurutkan dari skor tertinggi
        cursor.execute("""
            SELECT id, full_name, contact, filename, score, matched_keywords, uploaded_at 
            FROM applicants 
            ORDER BY score DESC, uploaded_at ASC, id ASC
        """)
        raw_applicants = cursor.fetchall()

    applicants = []
    processed_count = 0
    for row in raw_applicants:
        app_dict = dict(row)
        raw_kw = app_dict.get("matched_keywords") or ""
        app_dict["keywords_list"] = [k.strip() for k in raw_kw.split(",") if k.strip()]
        if app_dict["score"] > 0 or raw_kw:
            processed_count += 1
        applicants.append(app_dict)

    is_open, _, _ = get_recruitment_status()

    return render_template(
        "dashboard.html",
        setting=setting,
        applicants=applicants,
        total_applicants=len(applicants),
        processed_count=processed_count,
        is_open=is_open
    )


@app.route("/dashboard/update-settings", methods=["POST"])
@admin_required
def update_settings():
    """Memperbarui batas waktu (deadline) dan status buka/tutup pendaftaran."""
    new_deadline = request.form.get("deadline", "").strip()
    is_closed_action = request.form.get("action_toggle")

    with get_db() as conn:
        cursor = conn.cursor()
        if new_deadline:
            cursor.execute("UPDATE settings SET deadline = ? WHERE id = 1", (new_deadline,))
        
        if is_closed_action == "close":
            cursor.execute("UPDATE settings SET is_closed = 1 WHERE id = 1")
            flash("Pendaftaran rekrutmen berhasil DITUTUP secara manual.", "info")
        elif is_closed_action == "open":
            cursor.execute("UPDATE settings SET is_closed = 0 WHERE id = 1")
            flash("Pendaftaran rekrutmen berhasil DIBUKA kembali.", "success")
        else:
            flash("Pengaturan batas waktu (deadline) berhasil diperbarui.", "success")
            
        conn.commit()

    return redirect(url_for("dashboard"))


@app.route("/dashboard/process-ranking", methods=["POST"])
@admin_required
def process_ranking():
    """Mengeksekusi evaluate_cv() untuk semua pelamar dan memperbarui ranking di database."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, filename, full_name FROM applicants")
        applicants = cursor.fetchall()

        if not applicants:
            flash("Belum ada pelamar yang mendaftar untuk diproses.", "warning")
            return redirect(url_for("dashboard"))

        processed_total = 0
        for applicant in applicants:
            app_id = applicant["id"]
            filename = applicant["filename"]
            file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)

            # Eksekusi fungsi evaluator
            score, matched_keywords = evaluate_cv(file_path)
            keywords_str = ", ".join(matched_keywords)

            cursor.execute("""
                UPDATE applicants 
                SET score = ?, matched_keywords = ? 
                WHERE id = ?
            """, (score, keywords_str, app_id))
            processed_total += 1

        conn.commit()

    flash(f"Penyortiran selesai! Sebanyak {processed_total} berkas CV telah berhasil dinilai dan diperingkatkan.", "success")
    return redirect(url_for("dashboard"))


@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    """Menampilkan atau mengunduh berkas CV yang diunggah."""
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename, as_attachment=False)


# Inisialisasi Database SQLite
with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
