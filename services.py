"""Logika bisnis: validasi, perhitungan pencapaian, rekap, ekspor."""
import calendar, io, re
from datetime import date, datetime
import pandas as pd
from db import db, hash_password, verify_password

BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]
STATUS = ["Menunggu Validasi", "Disetujui", "Ditolak"]


def rp(n) -> str:
    if n is None or (isinstance(n, float) and pd.isna(n)):
        return "-"
    return ("-" if n < 0 else "") + "Rp" + f"{abs(int(n)):,}".replace(",", ".")


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(user_id, aksi, detail=""):
    with db() as c:
        c.execute("INSERT INTO activity_log(user_id,aksi,detail,waktu) VALUES(?,?,?,?)",
                  (user_id, aksi, detail, _now()))


# ---------- Autentikasi & pengguna ----------
def authenticate(username, password):
    with db() as c:
        r = c.execute("SELECT * FROM users WHERE username=?", ((username or "").strip(),)).fetchone()
    if r and r["aktif"] and verify_password(password or "", r["password_hash"]):
        log(r["id"], "Login")
        return dict(r)
    return None


def get_user(uid):
    with db() as c:
        r = c.execute("SELECT * FROM users WHERE id=? AND aktif=1", (uid,)).fetchone()
    return dict(r) if r else None


def list_users():
    with db() as c:
        return pd.read_sql_query("SELECT id,username,nama,role,aktif,created_at FROM users ORDER BY role,nama", c)


def __user(username, nama, password, role, actor):
    username, nama = (username or "").strip(), (nama or "").strip()
    if not username or not nama:
        return False, "Username dan nama wajib diisi."
    if len(password or "") < 8:
        return False, "Password minimal 8 karakter."
    if role not in ("Admin", "Staf"):
        return False, "Role tidak valid."
    try:
        with db() as c:
            c.execute("INSERT INTO users(username,nama,password_hash,role) VALUES(?,?,?,?)",
                      (username, nama, hash_password(password), role))
    except Exception:
        return False, "Username sudah dipakai."
    log(actor, "Tambah Akun", f"{username} ({role})")
    return True, "Akun berhasil ditambahkan."

def add_user(username, nama, password, role, actor):
    username = (username or "").strip()
    nama = (nama or "").strip()

    if not username or not nama:
        return False, "Username dan nama wajib diisi."

    if len(password or "") < 8:
        return False, "Password minimal 8 karakter."

    if role not in ("Admin", "Staf"):
        return False, "Role tidak valid."

    try:
        with db() as c:
            c.execute(
                """INSERT INTO users
                (username, nama, password_hash, role)
                VALUES (?, ?, ?, ?)""",
                (username, nama, hash_password(password), role)
            )
    except Exception as e:
        return False, f"Gagal menambahkan akun: {e}"

    log(actor, "Tambah Akun", f"{username} ({role})")
    return True, "Akun berhasil ditambahkan."
    
def update_user(uid, nama, aktif, password, role, actor):
    nama = (nama or "").strip()

    if not nama:
        return False, "Nama wajib diisi."

    if role not in ("Admin", "Staf"):
        return False, "Role tidak valid."

    if uid == actor and not aktif:
        return False, "Anda tidak dapat menonaktifkan akun sendiri."

    if password and len(password) < 8:
        return False, "Password baru minimal 8 karakter."

    with db() as c:
        r = c.execute(
            "SELECT id FROM users WHERE id=?", (uid,)
        ).fetchone()

        if not r:
            return False, "Akun tidak ditemukan."

        c.execute(
            "UPDATE users SET nama=?, aktif=?, role=? WHERE id=?",
            (nama, int(aktif), role, uid)
        )

        if password:
            c.execute(
                "UPDATE users SET password_hash=? WHERE id=?",
                (hash_password(password), uid)
            )

    log(actor, "Ubah Akun",
        f"id={uid}, role={role}, aktif={int(aktif)}, reset_password={bool(password)}")

    return True, "Akun berhasil diperbarui."

# ---------- Produk ----------
def list_produk(only_active=False):
    with db() as c:
        return pd.read_sql_query("SELECT id,nama,aktif FROM produk" + (" WHERE aktif=1" if only_active else "") + " ORDER BY nama", c)


def add_produk(nama, actor):
    nama = (nama or "").strip()
    if not nama:
        return False, "Nama produk wajib diisi."
    try:
        with db() as c:
            c.execute("INSERT INTO produk(nama) VALUES(?)", (nama,))
    except Exception:
        return False, "Nama produk sudah ada."
    log(actor, "Tambah Produk", nama)
    return True, "Produk ditambahkan."


def update_produk(pid, nama, aktif, actor):
    if not (nama or "").strip():
        return False, "Nama produk wajib diisi."
    try:
        with db() as c:
            c.execute("UPDATE produk SET nama=?,aktif=? WHERE id=?", (nama.strip(), int(aktif), pid))
    except Exception:
        return False, "Nama produk sudah ada."
    log(actor, "Ubah Produk", f"id={pid}, aktif={int(aktif)}")
    return True, "Produk diperbarui."


# ---------- Laporan ----------
_BASE = """SELECT l.id, l.tanggal_deal, l.kode_nasabah, u.nama AS staf, l.staf_id, p.nama AS produk,
 l.produk_id, l.nominal, l.keterangan, l.status_transaksi, l.status_validasi, l.alasan_tolak,
 l.waktu_input, l.waktu_ubah FROM laporan_deal l
 JOIN users u ON u.id=l.staf_id JOIN produk p ON p.id=l.produk_id WHERE 1=1"""


def get_laporan(tahun=None, bulan=None, staf_id=None, produk_id=None, status=None, q=None):
    sql, p = _BASE, []
    if tahun:
        sql += " AND strftime('%Y',l.tanggal_deal)=?"; p.append(f"{int(tahun):04d}")
    if bulan:
        sql += " AND strftime('%m',l.tanggal_deal)=?"; p.append(f"{int(bulan):02d}")
    if staf_id:
        sql += " AND l.staf_id=?"; p.append(int(staf_id))
    if produk_id:
        sql += " AND l.produk_id=?"; p.append(int(produk_id))
    if status:
        sql += " AND l.status_validasi=?"; p.append(status)
    if q:
        sql += " AND (l.kode_nasabah LIKE ? OR l.keterangan LIKE ?)"; p += [f"%{q}%"] * 2
    sql += " ORDER BY l.tanggal_deal DESC, l.id DESC"
    with db() as c:
        return pd.read_sql_query(sql, c, params=p)


def hanya_valid(df):
    """Satu-satunya definisi 'laporan valid' untuk seluruh perhitungan."""
    return df[(df["status_validasi"] == "Disetujui") & (df["status_transaksi"] == "Deal")]



def _cek(tanggal, kode, produk_id, nominal, ket):
    kode = (kode or "").strip().upper()
    ket = (ket or "").strip()

    if not kode:
        return "Kode nasabah wajib diisi.", None

    if not re.fullmatch(r"NSB-\d{4}", kode):
        return "Format kode nasabah harus NSB-0001 (NSB- diikuti 4 angka).", None

    if not produk_id:
        return "Produk wajib dipilih.", None

    try:
        nominal = int(nominal)
    except (TypeError, ValueError):
        return "Nominal tidak valid.", None

    if nominal <= 0:
        return "Nominal deal harus lebih dari 0.", None

    if not isinstance(tanggal, date) or tanggal > date.today():
        return "Tanggal deal kosong atau berada di masa depan.", None

    if re.search(r"\d{12,}", kode + " " + ket):
        return "Isian diduga memuat NIK/nomor rekening/telepon. Gunakan kode samaran.", None

    return None, (tanggal.isoformat(), kode, int(produk_id), nominal, ket)

def _duplikat(c, tgl, kode, pid, exclude_id=0):
    return c.execute("""SELECT id FROM laporan_deal WHERE tanggal_deal=? AND kode_nasabah=? AND produk_id=?
        AND status_validasi!='Ditolak' AND id!=?""", (tgl, kode, pid, exclude_id)).fetchone()


def add_laporan(staf_id, tanggal, kode, produk_id, nominal, ket):
    err, v = _cek(tanggal, kode, produk_id, nominal, ket)
    if err:
        return False, err
    tgl, kode, pid, nom, ket = v
    with db() as c:
        if not c.execute("SELECT 1 FROM produk WHERE id=? AND aktif=1", (pid,)).fetchone():
            return False, "Produk tidak tersedia."
        d = _duplikat(c, tgl, kode, pid)
        if d:
            return False, f"Kemungkinan laporan ganda (sama dengan laporan #{d['id']}: kode, produk, dan tanggal sama)."
        now = _now()
        c.execute("""INSERT INTO laporan_deal(tanggal_deal,kode_nasabah,produk_id,nominal,keterangan,staf_id,
            status_transaksi,status_validasi,waktu_input,waktu_ubah) VALUES(?,?,?,?,?,?, 'Deal','Menunggu Validasi',?,?)""",
                  (tgl, kode, pid, nom, ket, staf_id, now, now))
    log(staf_id, "Input Laporan", f"{kode} {tgl} {nom}")
    return True, "Laporan tersimpan dengan status Menunggu Validasi."


def update_laporan(laporan_id, staf_id, tanggal, kode, produk_id, nominal, ket):
    err, v = _cek(tanggal, kode, produk_id, nominal, ket)
    if err:
        return False, err
    tgl, kode, pid, nom, ket = v
    with db() as c:
        r = c.execute("SELECT staf_id,status_validasi FROM laporan_deal WHERE id=?", (laporan_id,)).fetchone()
        if not r or r["staf_id"] != staf_id:
            return False, "Anda hanya dapat mengubah laporan milik sendiri."
        if r["status_validasi"] == "Disetujui":
            return False, "Laporan yang sudah disetujui tidak dapat diubah."
        if _duplikat(c, tgl, kode, pid, laporan_id):
            return False, "Kemungkinan laporan ganda dengan laporan lain."
        c.execute("""UPDATE laporan_deal SET tanggal_deal=?,kode_nasabah=?,produk_id=?,nominal=?,keterangan=?,
            status_validasi='Menunggu Validasi',alasan_tolak='',validator_id=NULL,waktu_validasi=NULL,waktu_ubah=?
            WHERE id=?""", (tgl, kode, pid, nom, ket, _now(), laporan_id))
    log(staf_id, "Ubah Laporan", f"id={laporan_id}")
    return True, "Laporan diperbarui dan dikirim ulang untuk validasi."


def validasi_laporan(laporan_id, admin_id, setuju, alasan=""):
    alasan = (alasan or "").strip()
    if not setuju and not alasan:
        return False, "Alasan penolakan wajib diisi."
    with db() as c:
        r = c.execute("SELECT status_validasi FROM laporan_deal WHERE id=?", (laporan_id,)).fetchone()
        if not r or r["status_validasi"] != "Menunggu Validasi":
            return False, "Laporan tidak berstatus Menunggu Validasi."
        c.execute("""UPDATE laporan_deal SET status_validasi=?,alasan_tolak=?,validator_id=?,waktu_validasi=?,waktu_ubah=?
            WHERE id=?""", ("Disetujui" if setuju else "Ditolak", "" if setuju else alasan, admin_id, _now(), _now(), laporan_id))
    log(admin_id, "Setujui Laporan" if setuju else "Tolak Laporan", f"id={laporan_id} {alasan}")
    return True, "Laporan disetujui." if setuju else "Laporan ditolak."


# ---------- Target ----------
def get_target(tahun, bulan):
    with db() as c:
        r = c.execute("SELECT * FROM target_bulanan WHERE tahun=? AND bulan=?", (tahun, bulan)).fetchone()
    return dict(r) if r else None


def get_target_produk(tahun, bulan):
    with db() as c:
        return pd.read_sql_query("""SELECT tp.produk_id, p.nama AS produk, tp.target_nominal FROM target_produk tp
            JOIN produk p ON p.id=tp.produk_id WHERE tahun=? AND bulan=? ORDER BY p.nama""", c, params=(tahun, bulan))


def set_target(tahun, bulan, nominal, nasabah, ket, actor):
    nominal = int(nominal or 0)
    if nominal <= 0:
        return False, "Target nominal harus lebih dari 0."
    nasabah = int(nasabah) if nasabah else None
    with db() as c:
        sum_p = c.execute("SELECT COALESCE(SUM(target_nominal),0) FROM target_produk WHERE tahun=? AND bulan=?", (tahun, bulan)).fetchone()[0]
        if sum_p > nominal:
            return False, f"Total target produk ({rp(sum_p)}) melebihi target divisi. Turunkan target produk dahulu."
        old = c.execute("SELECT target_nominal,target_nasabah FROM target_bulanan WHERE tahun=? AND bulan=?", (tahun, bulan)).fetchone()
        c.execute("""INSERT INTO target_bulanan(tahun,bulan,target_nominal,target_nasabah,keterangan,updated_at)
            VALUES(?,?,?,?,?,?) ON CONFLICT(tahun,bulan) DO UPDATE SET target_nominal=excluded.target_nominal,
            target_nasabah=excluded.target_nasabah,keterangan=excluded.keterangan,updated_at=excluded.updated_at""",
                  (tahun, bulan, nominal, nasabah, ket or "", _now()))
        c.execute("""INSERT INTO target_riwayat(tahun,bulan,jenis,nominal_lama,nominal_baru,nasabah_lama,nasabah_baru,keterangan,diubah_oleh,waktu)
            VALUES(?,?,'Divisi',?,?,?,?,?,?,?)""", (tahun, bulan, old["target_nominal"] if old else None, nominal,
                                                   old["target_nasabah"] if old else None, nasabah, ket or "", actor, _now()))
    log(actor, "Ubah Target" if old else "Tambah Target", f"{tahun}-{bulan:02d} {nominal}")
    return True, "Target divisi disimpan."


def set_target_produk(tahun, bulan, produk_id, nominal, actor):
    nominal = int(nominal or 0)
    t = get_target(tahun, bulan)
    if not t:
        return False, "Isi target divisi terlebih dahulu."
    with db() as c:
        lain = c.execute("SELECT COALESCE(SUM(target_nominal),0) FROM target_produk WHERE tahun=? AND bulan=? AND produk_id!=?",
                         (tahun, bulan, produk_id)).fetchone()[0]
        if lain + nominal > t["target_nominal"]:
            return False, f"Total target produk ({rp(lain + nominal)}) tidak boleh melebihi target divisi ({rp(t['target_nominal'])})."
        old = c.execute("SELECT target_nominal FROM target_produk WHERE tahun=? AND bulan=? AND produk_id=?", (tahun, bulan, produk_id)).fetchone()
        c.execute("""INSERT INTO target_produk(tahun,bulan,produk_id,target_nominal) VALUES(?,?,?,?)
            ON CONFLICT(tahun,bulan,produk_id) DO UPDATE SET target_nominal=excluded.target_nominal""", (tahun, bulan, produk_id, nominal))
        c.execute("""INSERT INTO target_riwayat(tahun,bulan,jenis,produk_id,nominal_lama,nominal_baru,diubah_oleh,waktu)
            VALUES(?,?,'Produk',?,?,?,?,?)""", (tahun, bulan, produk_id, old["target_nominal"] if old else None, nominal, actor, _now()))
    log(actor, "Ubah Target Produk", f"{tahun}-{bulan:02d} produk={produk_id} {nominal}")
    return True, "Target produk disimpan (bagian dari target divisi, tidak dijumlahkan lagi)."


def get_target_riwayat(tahun, bulan):
    with db() as c:
        return pd.read_sql_query("""SELECT r.waktu, r.jenis, COALESCE(p.nama,'-') produk, r.nominal_lama, r.nominal_baru,
            r.nasabah_lama, r.nasabah_baru, r.keterangan, u.nama AS diubah_oleh FROM target_riwayat r
            LEFT JOIN produk p ON p.id=r.produk_id LEFT JOIN users u ON u.id=r.diubah_oleh
            WHERE r.tahun=? AND r.bulan=? ORDER BY r.id DESC""", c, params=(tahun, bulan))


# ---------- Pencapaian ----------
def ringkasan_bulan(tahun, bulan):
    ym = f"{tahun:04d}-{bulan:02d}"
    t = get_target(tahun, bulan)
    with db() as c:
        r = c.execute("""SELECT COALESCE(SUM(nominal),0) n, COUNT(*) k FROM laporan_deal
            WHERE strftime('%Y-%m',tanggal_deal)=? AND status_validasi='Disetujui' AND status_transaksi='Deal'""", (ym,)).fetchone()
        pend = c.execute("SELECT COUNT(*) FROM laporan_deal WHERE strftime('%Y-%m',tanggal_deal)=? AND status_validasi='Menunggu Validasi'", (ym,)).fetchone()[0]
    target = t["target_nominal"] if t else 0
    total = int(r["n"])
    return dict(target=target, target_nasabah=t["target_nasabah"] if t else None, total=total, nasabah=int(r["k"]),
                pending=pend, persen=(total / target * 100) if target else None, sisa=(target - total) if t else None)


def _valid(tahun=None, bulan=None, staf_id=None, produk_id=None):
    return hanya_valid(get_laporan(tahun, bulan, staf_id, produk_id))


def _grup(v, kolom, label):
    cols = [label, "Jumlah Deal", "Total Nominal Deal (Rp)"]
    if v.empty:
        return pd.DataFrame(columns=cols)
    g = v.groupby(kolom, as_index=False).agg(**{"Jumlah Deal": ("id", "count"), "Total Nominal Deal (Rp)": ("nominal", "sum")})
    return g.rename(columns={kolom: label}).sort_values(label).reset_index(drop=True)


def rekap_harian(tahun, bulan, staf_id=None):
    return _grup(_valid(tahun, bulan, staf_id), "tanggal_deal", "Tanggal Deal")


def rekap_bulanan(tahun, staf_id=None):
    v = _valid(tahun, None, staf_id).copy()
    v["bulan_"] = v["tanggal_deal"].str[:7]
    return _grup(v, "bulan_", "Bulan")


def rekap_staf(tahun, bulan):
    return _grup(_valid(tahun, bulan), "staf", "Staf")


def rekap_produk(tahun, bulan, staf_id=None):
    return _grup(_valid(tahun, bulan, staf_id), "produk", "Produk")


def target_vs_realisasi(tahun):
    v = _valid(tahun)
    rows = []
    for m in range(1, 13):
        real = int(v[v["tanggal_deal"].str[5:7] == f"{m:02d}"]["nominal"].sum()) if not v.empty else 0
        t = get_target(tahun, m)
        tgt = t["target_nominal"] if t else None
        rows.append({"Bulan": BULAN[m - 1], "Target Nominal (Rp)": tgt, "Realisasi Deal (Rp)": real,
                     "Pencapaian (%)": round(real / tgt * 100, 2) if tgt else None,
                     "Sisa Target (Rp)": (tgt - real) if tgt else None})
    return pd.DataFrame(rows)


def get_log(limit=500):
    with db() as c:
        return pd.read_sql_query("""SELECT a.waktu, COALESCE(u.nama,'-') pengguna, a.aksi, a.detail FROM activity_log a
            LEFT JOIN users u ON u.id=a.user_id ORDER BY a.id DESC LIMIT ?""", c, params=(limit,))


# ---------- Ekspor ----------
def to_xlsx(sheets: dict) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for name, df in sheets.items():
            df.to_excel(w, sheet_name=name[:31], index=False)
            ws = w.sheets[name[:31]]
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = min(45, max(12, max(len(str(c.value or "")) for c in col) + 2))
    return buf.getvalue()


def to_csv(df) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")
