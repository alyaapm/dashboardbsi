import db

conn = db.get_conn()
c = conn.cursor()

# Cek akun sebelum perubahan
print("Akun sebelum perubahan:")
c.execute("SELECT username, nama, role, aktif FROM users")
for row in c.fetchall():
    print(dict(row))

# Ubah username svacfm menjadi svbsi
c.execute("""
    UPDATE users
    SET username = ?
    WHERE username = ?
""", ("svbsi", "svacfm"))

conn.commit()

if c.rowcount > 0:
    print("\nUsername berhasil diubah!")
else:
    print("\nUsername svacfm tidak ditemukan.")

# Cek akun setelah perubahan
print("\nAkun setelah perubahan:")
c.execute("SELECT username, nama, role, aktif FROM users")
for row in c.fetchall():
    print(dict(row))

conn.close()