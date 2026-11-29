"""Opsional: isi data contoh (hanya jika tabel laporan kosong). Jalankan: python seed_demo.py"""
import random
from datetime import date, timedelta
import db, services as sv

def seed_demo():
    db.init_db()
    with db.db() as c:
        if c.execute("SELECT COUNT(*) FROM laporan_deal").fetchone()[0]:
            return 0  # data sudah tersedia; jangan seed ulang saat aplikasi restart
        staf = [r["id"] for r in c.execute("SELECT id FROM users WHERE role='Staf'")]
        admin = c.execute("SELECT id FROM users WHERE role='Admin'").fetchone()["id"]
        prod = [r["id"] for r in c.execute("SELECT id FROM produk")]
    random.seed(7)
    today = date.today()
    sv.set_target(today.year, today.month, 2_000_000_000, 40, "Target contoh (simulasi)", admin)
    n = 0
    for i in range(30):
        d = today - timedelta(days=random.randint(0, max(0, today.day - 1)))
        ok, _ = sv.add_laporan(random.choice(staf), d, f"NSB-{i + 1:04d}", random.choice(prod), random.randint(5, 150) * 1_000_000, "data contoh")
        n += ok
    with db.db() as c:
        ids = [r["id"] for r in c.execute("SELECT id FROM laporan_deal")]
    for k, lid in enumerate(ids):
        if k % 5 == 4:
            sv.validasi_laporan(lid, admin, False, "Data contoh ditolak")
        elif k % 5 != 3:
            sv.validasi_laporan(lid, admin, True)
    print(f"{n} laporan dibuat.")
    return n


if __name__ == "__main__":
    seed_demo()
