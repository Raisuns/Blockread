import sqlite3

conn = sqlite3.connect("database.db")
c = conn.cursor()

# USERS
c.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT,
    username TEXT,
    password TEXT,
    role TEXT
)
""")

c.execute("""
INSERT INTO users (name, email, username, password, role)
VALUES (?, ?, ?, ?, ?)
""", ("Admin", "admin@mail.com", "admin", "admin123", "admin"))

# BOOKS
c.execute("""
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT,
    title TEXT,
    author TEXT,
    description TEXT,
    location TEXT,
    stock INTEGER
)
""")

# BORROWINGS
c.execute("""
CREATE TABLE IF NOT EXISTS borrowings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    book_id INTEGER,
    quantity INTEGER,
    borrow_date TEXT,
    return_date TEXT,
    status TEXT
)
""")

# BOOK'S COVER
c.execute("""
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT,
    title TEXT,
    author TEXT,
    description TEXT,
    location TEXT,
    stock INTEGER,
    cover TEXT
)
""")

# INSERT DATA DUMMY (BIAR LANGSUNG KELIHATAN)
c.execute("INSERT INTO books (code, title, author, stock) VALUES (?, ?, ?, ?)",
          ("BK-001", "Atomic Habits", "James Clear", 5))

c.execute("INSERT INTO books (code, title, author, stock) VALUES (?, ?, ?, ?)",
          ("BK-002", "Deep Work", "Cal Newport", 3))

c.execute("INSERT INTO books (code, title, author, stock) VALUES (?, ?, ?, ?)",
          ("BK-003", "Psychology of Money", "Morgan Housel", 4))

c.execute("INSERT INTO books (code, title, author, stock) VALUES (?, ?, ?, ?)",
          ("BK-004", "Start With Why", "Simon Sinek", 2))

conn.commit()
conn.close()

print("Database ready!")