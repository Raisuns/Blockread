from flask import Flask, render_template, request, redirect, session
import sqlite3
import os
from werkzeug.utils import secure_filename
from datetime import date
from flask import flash
from datetime import datetime, timedelta

app = Flask(__name__, static_folder='static')
app.secret_key = os.environ.get("SECRET_KEY", "fallback-secret")

# ========================
# DATABASE CONNECTION
# ========================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def get_db_connection():
    conn = sqlite3.connect(os.path.join(BASE_DIR, "database.db"))
    conn.row_factory = sqlite3.Row
    return conn


# ========================
# USER ROUTES
# ========================
@app.route("/")
def landing():
    conn = get_db_connection()
    books = conn.execute("SELECT * FROM books LIMIT 3").fetchall()
    conn.close()

    if "user_id" in session:
        return redirect("/home")

    return render_template("landing.html", books=books)

@app.route("/home")
def home():
    conn = get_db_connection()
    books = conn.execute("SELECT * FROM books LIMIT 6").fetchall()
    conn.close()

    return render_template("home.html", books=books)

# ========================
# LOGIN
# ========================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()

        user = conn.execute("""
            SELECT * FROM users WHERE username = ?
        """, (username,)).fetchone()

        conn.close()

        # ❌ USER TIDAK ADA
        if not user:
            flash("Akun belum terdaftar nih, buat akun dulu yaa!", "error")
            return redirect("/login")

        # ❌ PASSWORD SALAH
        if user["password"] != password:
            flash("Oops sepertinya username atau password salah deh, coba cek lagi ya!", "error")
            return redirect("/login")

        # ✔ LOGIN BERHASIL
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["role"] = user["role"]

        flash("Login berhasil! Selamat datang 👋", "success")

        return redirect("/")

    return render_template("login.html")


# ========================
# REGISTER
# ========================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()

        # 🔍 CEK USERNAME
        existing_user = conn.execute("""
            SELECT * FROM users WHERE username = ?
        """, (username,)).fetchone()

        # 🔍 CEK EMAIL
        existing_email = conn.execute("""
            SELECT * FROM users WHERE email = ?
        """, (email,)).fetchone()

        if existing_user or existing_email:
            conn.close()
            flash("Oops username/gmail sudah terdaftar nih, pilih opsi yang lain yaa!", "error")
            return redirect("/register")

        # ✔ SIMPAN USER
        conn.execute("""
            INSERT INTO users (name, email, username, password, role)
            VALUES (?, ?, ?, ?, ?)
        """, (name, email, username, password, "user"))

        conn.commit()
        conn.close()

        flash("Registrasi berhasil! Silakan login 🎉", "success")
        return redirect("/login")

    return render_template("register.html")


# ========================
# KOLEKSI (SEARCH + DATA)
# ========================
@app.route("/koleksi")
def koleksi():
    search = request.args.get("search")

    conn = get_db_connection()

    if search:
        books = conn.execute(
            "SELECT * FROM books WHERE title LIKE ?",
            ('%' + search + '%',)
        ).fetchall()
    else:
        books = conn.execute("SELECT * FROM books").fetchall()

    conn.close()

    return render_template("koleksi.html", books=books)


# ========================
# DETAIL
# ========================
@app.route("/detail/<int:id>")
def detail(id):
    conn = get_db_connection()

    book = conn.execute("SELECT * FROM books WHERE id = ?", (id,)).fetchone()

    conn.close()

    return render_template("detail_buku.html", book=book)


# ========================
# PROFILE (PINJAMAN USER)
# ========================
@app.route("/profile", methods=["GET", "POST"])
def profile():
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()

    # UPDATE PROFILE
    if request.method == "POST":
        name = request.form["name"]
        phone = request.form["phone"]
        address = request.form["address"]

        conn.execute("""
            UPDATE users
            SET name = ?, phone = ?, address = ?
            WHERE id = ?
        """, (name, phone, address, session["user_id"]))

        conn.commit()
        flash("Profile berhasil diupdate!", "success")
        return redirect("/profile")

    # GET USER
    user = conn.execute("""
        SELECT * FROM users WHERE id = ?
    """, (session["user_id"],)).fetchone()

    # 🔥 TAMBAHKAN INI
    borrowings = conn.execute("""
        SELECT borrowings.*, books.title, books.cover,
        CASE
            WHEN borrowings.status = 'returned' THEN 'returned'
            WHEN date(borrowings.return_date) < date('now') THEN 'overdue'
            ELSE 'active'
        END as status_label
        FROM borrowings
        JOIN books ON borrowings.book_id = books.id
        WHERE borrowings.user_id = ?
        ORDER BY borrowings.id DESC
    """, (session["user_id"],)).fetchall()

    conn.close()

    return render_template("profile.html", user=user, borrowings=borrowings)    

@app.route("/admin/user")
def admin_user():
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    conn = get_db_connection()

    users = conn.execute("SELECT * FROM users").fetchall()

    conn.close()

    return render_template("admin/user.html", users=users, active_page="user")

@app.route("/admin/user/delete/<int:id>", methods=["POST"])
def delete_user(id):
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    # ❗ CEK: jangan hapus diri sendiri
    if session["user_id"] == id:
        return "❌ Kamu tidak bisa menghapus akun sendiri!"

    conn = get_db_connection()

    conn.execute("DELETE FROM users WHERE id = ?", (id,))

    conn.commit()
    conn.close()

    return redirect("/admin/user")


# ========================
# ADMIN ROUTES (PROTECTED)
# ========================
@app.route("/admin")
def admin_dashboard():
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    conn = get_db_connection()

    total_books = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    active_borrowings = conn.execute(
        "SELECT COUNT(*) FROM borrowings WHERE status = 'active'"
    ).fetchone()[0]

    conn.close()

    return render_template("admin/dashboard.html",
                       total_books=total_books,
                       total_users=total_users,
                       active_borrowings=active_borrowings,
                       active_page="dashboard")
    


@app.route("/admin/buku")
def admin_buku():
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    conn = get_db_connection()
    books = conn.execute("SELECT * FROM books").fetchall()
    conn.close()

    return render_template("admin/buku.html",
                       books=books,
                       active_page="buku")

@app.route("/admin/peminjaman")
def admin_peminjaman():
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    conn = get_db_connection()

    borrowings = conn.execute("""
        SELECT borrowings.*, users.username, books.title,
        CASE
            WHEN borrowings.status = 'returned' THEN 'returned'
            WHEN date(borrowings.return_date) < date('now') THEN 'overdue'
            ELSE 'active'
        END as status_label
        FROM borrowings
        JOIN users ON borrowings.user_id = users.id
        JOIN books ON borrowings.book_id = books.id
        ORDER BY borrowings.id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "admin/peminjaman.html",
        borrowings=borrowings
    )


@app.route("/admin/buku/tambah", methods=["POST"])
def tambah_buku():
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    code = request.form["code"]
    title = request.form["title"]
    author = request.form["author"]
    location = request.form["location"]
    description = request.form["description"]
    stock = int(request.form["stock"])

    file = request.files["cover"]

    filename = None

    if file:
        filename = secure_filename(file.filename)
        file.save(os.path.join("static/img", filename))

    conn = get_db_connection()

    conn.execute("""
        INSERT INTO books (code, title, author, description, location, stock, cover)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (code, title, author, description, location, stock, filename))

    conn.commit()
    conn.close()

    return redirect("/admin/buku")

@app.route("/admin/buku/tambah", methods=["GET"])
def halaman_tambah_buku():
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    return render_template("admin/tambah_buku.html")

@app.route("/admin/buku/delete/<int:id>", methods=["POST"])
def delete_buku(id):
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    conn = get_db_connection()
    conn.execute("DELETE FROM books WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    return redirect("/admin/buku")

@app.route("/admin/buku/edit/<int:id>")
def edit_buku(id):
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    conn = get_db_connection()
    book = conn.execute("SELECT * FROM books WHERE id = ?", (id,)).fetchone()
    conn.close()

    return render_template("admin/edit_buku.html", book=book)

@app.route("/admin/buku/update/<int:id>", methods=["POST"])
def update_buku(id):
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    code = request.form["code"]
    title = request.form["title"]
    author = request.form["author"]
    location = request.form["location"]
    description = request.form["description"]
    stock = int(request.form["stock"])

    file = request.files["cover"]

    conn = get_db_connection()

    # ambil cover lama
    old_book = conn.execute(
        "SELECT cover FROM books WHERE id = ?",
        (id,)
    ).fetchone()

    filename = old_book["cover"]

    # kalau upload baru
    if file and file.filename != "":
        filename = secure_filename(file.filename)
        file.save(os.path.join("static/img", filename))

    conn.execute("""
        UPDATE books
        SET code=?, title=?, author=?, location=?, description=?, stock=?, cover=?
        WHERE id=?
    """, (code, title, author, location, description, stock, filename, id))

    conn.commit()
    conn.close()

    return redirect("/admin/buku")

# ========================
# PINJAM BUKU
# ========================
@app.route("/pinjam/<int:id>", methods=["POST"])
def pinjam(id):
    if "user_id" not in session:
        return redirect("/login")

    borrow_date = request.form.get("borrow_date")
    return_date = request.form.get("return_date")
    note = request.form.get("note", "")

    # ❗ VALIDASI INPUT
    if not borrow_date or not return_date:
        return redirect("/koleksi")

    conn = get_db_connection()

    # 🔥 CEK BUKU + STOCK
    book = conn.execute(
        "SELECT stock FROM books WHERE id = ?", 
        (id,)
    ).fetchone()

    if not book:
        conn.close()
        return redirect("/koleksi")

    if book["stock"] <= 0:
        conn.close()
        return redirect("/koleksi")

    # 🔥 CEK DUPLIKAT PINJAM (biar gak spam)
    existing = conn.execute("""
        SELECT * FROM borrowings 
        WHERE user_id=? AND book_id=? AND status='active'
    """, (session["user_id"], id)).fetchone()

    if existing:
        conn.close()
        return redirect("/koleksi")

    # 🔥 INSERT DATA PINJAMAN
    conn.execute("""
        INSERT INTO borrowings (user_id, book_id, borrow_date, return_date, note, status)
        VALUES (?, ?, ?, ?, ?, 'active')
    """, (session["user_id"], id, borrow_date, return_date, note))

    # 🔥 KURANGI STOCK
    conn.execute(
        "UPDATE books SET stock = stock - 1 WHERE id = ?", 
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect("/profile")

@app.route("/admin/return/<int:id>", methods=["POST"])
def return_book(id):
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    conn = get_db_connection()

    # ambil data peminjaman
    borrowing = conn.execute(
        "SELECT * FROM borrowings WHERE id = ?",
        (id,)
    ).fetchone()

    # cek biar gak double return
    if borrowing and borrowing["status"] != "returned":

        # ubah status jadi returned
        conn.execute(
            "UPDATE borrowings SET status = 'returned' WHERE id = ?",
            (id,)
        )

        # balikin stock buku
        conn.execute(
            "UPDATE books SET stock = stock + 1 WHERE id = ?",
            (borrowing["book_id"],)
        )

    conn.commit()
    conn.close()

    return redirect("/admin/peminjaman")




# ========================
# LOGOUT
# ========================
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ========================
# RUN APP
# ========================
if __name__ == "__main__":
    app.run()