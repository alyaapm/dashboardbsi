"""Pengujian perhitungan manual. Jalankan: python test_manual.py"""
import os, tempfile, unittest
from datetime import date
os.environ["ACFM_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")
import db, services as sv

db.init_db()


def uid(name):
    with db.db() as c:
        return c.execute("SELECT id FROM users WHERE username=?", (name,)).fetchone()["id"]


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a, cls.s1, cls.s2 = uid("admin"), uid("staf1"), uid("staf2")
        with db.db() as c:
            cls.p1, cls.p2 = [r["id"] for r in c.execute("SELECT id FROM produk ORDER BY id LIMIT 2")]
        sv.set_target(2026, 6, 1_000_000_000, 10, "uji", cls.a)
        data = [  # (tanggal, kode, produk, nominal, staf, keputusan)
            (date(2026, 6, 1), "NSB-0001", cls.p1, 250_000_000, cls.s1, True),
            (date(2026, 6, 2), "NSB-0002", cls.p2, 150_000_000, cls.s2, True),
            (date(2026, 6, 3), "NSB-0003", cls.p1, 500_000_000, cls.s1, None),   # menunggu
            (date(2026, 6, 4), "NSB-0004", cls.p1, 300_000_000, cls.s2, False),  # ditolak
            (date(2026, 5, 31), "NSB-0005", cls.p1, 100_000_000, cls.s1, True),  # bulan lain
        ]
        for t, k, p, n, s, ok in data:
            r, m = sv.add_laporan(s, t, k, p, n, "")
            assert r, m
        with db.db() as c:
            ids = {r["kode_nasabah"]: r["id"] for r in c.execute("SELECT id,kode_nasabah FROM laporan_deal")}
        for t, k, p, n, s, ok in data:
            if ok is True:
                sv.validasi_laporan(ids[k], cls.a, True)
            elif ok is False:
                sv.validasi_laporan(ids[k], cls.a, False, "salah")
        cls.ids = ids

    def test_1_ringkasan(self):  # manual: 250+150 = 400 jt dari target 1 M
        s = sv.ringkasan_bulan(2026, 6)
        self.assertEqual((s["total"], s["nasabah"], s["pending"]), (400_000_000, 2, 1))
        self.assertAlmostEqual(s["persen"], 40.0)
        self.assertEqual(s["sisa"], 600_000_000)

    def test_2_rekap_sama_dengan_ringkasan(self):
        self.assertEqual(sv.rekap_harian(2026, 6)["Total Nominal Deal (Rp)"].sum(), 400_000_000)
        self.assertEqual(sv.rekap_staf(2026, 6).set_index("Staf")["Total Nominal Deal (Rp)"].sum(), 400_000_000)
        pr = sv.rekap_produk(2026, 6).set_index("Produk")["Total Nominal Deal (Rp)"]
        self.assertEqual(pr.sum(), 400_000_000)
        tr = sv.target_vs_realisasi(2026)
        self.assertEqual(tr.loc[5, "Realisasi Deal (Rp)"], 400_000_000)
        self.assertEqual(tr.loc[4, "Realisasi Deal (Rp)"], 100_000_000)

    def test_3_duplikat_dan_validasi(self):
        self.assertFalse(sv.add_laporan(self.s1, date(2026, 6, 1), "a", self.p1, 1, "")[0])
        self.assertFalse(sv.add_laporan(self.s1, date(2026, 6, 1), "Z", self.p1, 0, "")[0])
        self.assertFalse(sv.add_laporan(self.s1, date(2026, 6, 1), "", self.p1, 5, "")[0])
        self.assertFalse(sv.add_laporan(self.s1, date(2026, 6, 1), "Z1", self.p1, 5, "rek 1234567890123")[0])

    def test_4_hak_ubah(self):
        self.assertFalse(sv.update_laporan(self.ids["NSB-0001"], self.s1, date(2026, 6, 1), "NSB-0001", self.p1, 1, "")[0])  # sudah disetujui
        self.assertFalse(sv.update_laporan(self.ids["NSB-0004"], self.s1, date(2026, 6, 4), "NSB-0004", self.p1, 1, "")[0])  # milik staf2
        ok, _ = sv.update_laporan(self.ids["NSB-0004"], self.s2, date(2026, 6, 4), "NSB-0004", self.p1, 310_000_000, "")
        self.assertTrue(ok)  # ditolak boleh diperbaiki -> kembali menunggu
        self.assertEqual(sv.ringkasan_bulan(2026, 6)["total"], 400_000_000)
        self.assertEqual(sv.ringkasan_bulan(2026, 6)["pending"], 2)

    def test_5_target_produk_tidak_ganda(self):
        self.assertTrue(sv.set_target_produk(2026, 6, self.p1, 600_000_000, self.a)[0])
        self.assertFalse(sv.set_target_produk(2026, 6, self.p2, 500_000_000, self.a)[0])  # 1,1 M > 1 M
        self.assertFalse(sv.set_target(2026, 6, 500_000_000, None, "", self.a)[0])
        self.assertEqual(len(sv.get_target_riwayat(2026, 6)), 2)

    def test_6_login_dan_ekspor(self):
        self.assertIsNotNone(sv.authenticate("admin", "Admin#123"))
        self.assertIsNone(sv.authenticate("admin", "salah"))
        self.assertGreater(len(sv.to_xlsx({"x": sv.rekap_staf(2026, 6)})), 1000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
