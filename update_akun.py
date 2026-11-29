
from db import db, hash_password

accounts = [
    ("svacfm", "Supervisor", "Svacfm#1", "Admin"),
    ("staf1", "Staf 1", "Staf1#2026", "Staf"),
    ("staf2", "Staf 2", "Staf2#2026", "Staf"),
    ("staf3", "Staf 3", "Staf3#2026", "Staf"),
    ("staf4", "Staf 4", "Staf4#2026", "Staf"),
    ("staf5", "Staf 5", "Staf5#2026", "Staf"),
]

with db() as c:
    for username, nama, password, role in accounts:
        password_hash = hash_password(password)

        existing = c.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,)
        ).fetchone()

        if existing:
            c.execute("""
                UPDATE users
                SET nama = ?, password_hash = ?, role = ?, aktif = 1
                WHERE username = ?
            """, (nama, password_hash, role, username))
        else:
            c.execute("""
                INSERT INTO users
                (username, nama, password_hash, role, aktif)
                VALUES (?, ?, ?, ?, 1)
            """, (username, nama, password_hash, role))

print("Enam akun berhasil diperbarui.")