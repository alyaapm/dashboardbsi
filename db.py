"""Koneksi, skema, migrasi aman (hanya menambah), dan seed awal SQLite."""
import hashlib, hmac, os, secrets, shutil, sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(os.environ.get("ACFM_DB", Path(__file__).with_name("acfm.db")))

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 username TEXT NOT NULL UNIQUE,
 nama TEXT NOT NULL,
 password_hash TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('Admin','Staf')),
 aktif INTEGER NOT NULL DEFAULT 1,
 created_at TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE IF NOT EXISTS produk(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 nama TEXT NOT NULL UNIQUE,
 aktif INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS laporan_deal(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 tanggal_deal TEXT NOT NULL,
 kode_nasabah TEXT NOT NULL,
 produk_id INTEGER NOT NULL REFERENCES produk(id),
 nominal INTEGER NOT NULL CHECK(nominal>0),
 keterangan TEXT DEFAULT '',
 staf_id INTEGER NOT NULL REFERENCES users(id),
 status_transaksi TEXT NOT NULL DEFAULT 'Deal',
 status_validasi TEXT NOT NULL DEFAULT 'Menunggu Validasi'
   CHECK(status_validasi IN ('Menunggu Validasi','Disetujui','Ditolak')),
 alasan_tolak TEXT DEFAULT '',
 validator_id INTEGER REFERENCES users(id),
 waktu_validasi TEXT,
 waktu_input TEXT DEFAULT (datetime('now','localtime')),
 waktu_ubah TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE IF NOT EXISTS target_bulanan(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 tahun INTEGER NOT NULL,
 bulan INTEGER NOT NULL CHECK(bulan BETWEEN 1 AND 12),
 target_nominal INTEGER NOT NULL CHECK(target_nominal>=0),
 target_nasabah INTEGER,
 keterangan TEXT DEFAULT '',
 updated_at TEXT DEFAULT (datetime('now','localtime')),
 UNIQUE(tahun,bulan));
CREATE TABLE IF NOT EXISTS target_produk(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 tahun INTEGER NOT NULL, bulan INTEGER NOT NULL,
 produk_id INTEGER NOT NULL REFERENCES produk(id),
 target_nominal INTEGER NOT NULL CHECK(target_nominal>=0),
 UNIQUE(tahun,bulan,produk_id));
CREATE TABLE IF NOT EXISTS target_riwayat(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 tahun INTEGER, bulan INTEGER, jenis TEXT, produk_id INTEGER,
 nominal_lama INTEGER, nominal_baru INTEGER,
 nasabah_lama INTEGER, nasabah_baru INTEGER, keterangan TEXT,
 diubah_oleh INTEGER REFERENCES users(id),
 waktu TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE IF NOT EXISTS activity_log(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 user_id INTEGER REFERENCES users(id),
 aksi TEXT NOT NULL, detail TEXT DEFAULT '',
 waktu TEXT DEFAULT (datetime('now','localtime')));
"""
INDEXES = "CREATE INDEX IF NOT EXISTS ix_lap_tgl ON laporan_deal(tanggal_deal);"

# Kolom yang ditambahkan bila database lama belum memilikinya (tidak pernah drop/ubah).
ADD_COLUMNS = {
    "laporan_deal": {
        "status_transaksi": "TEXT DEFAULT 'Deal'",
        "status_validasi": "TEXT DEFAULT 'Menunggu Validasi'",
        "alasan_tolak": "TEXT DEFAULT ''", "validator_id": "INTEGER",
        "waktu_validasi": "TEXT", "waktu_input": "TEXT", "waktu_ubah": "TEXT",
        "keterangan": "TEXT DEFAULT ''"},
    "users": {"aktif": "INTEGER DEFAULT 1", "created_at": "TEXT"},
    "produk": {"aktif": "INTEGER DEFAULT 1"},
    "target_bulanan": {"target_nasabah": "INTEGER", "keterangan": "TEXT DEFAULT ''", "updated_at": "TEXT"},
}

PRODUK_AWAL = ["BSI Griya", "BSI Mitraguna Berkah", "BSI Mitraguna Online",
               "BSI Pensiun Berkah", "BSI Pra Pensiun Berkah", "BSI OTO"]  # nama generik, bukan produk resmi
DEMO_USERS = [
    ("svbsi", "Supervisor", "SvBsi", "Supervisor"),
    ("staf1", "Staf 1", "Staf1#2026", "Staf"),
    ("staf2", "Staf 2", "Staf2#2026", "Staf"),
    ("staf3", "Staf 3", "Staf3#2026", "Staf"),
    ("staf4", "Staf 4", "Staf4#2026", "Staf"),
    ("staf5", "Staf 5", "Staf5#2026", "Staf"),
]


def hash_password(pw: str) -> str:
    salt = secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()
    return f"pbkdf2_sha256$200000${salt}${h}"


def verify_password(pw: str, stored: str) -> bool:
    try:
        _, it, salt, h = stored.split("$")
        calc = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), int(it)).hex()
        return hmac.compare_digest(calc, h)
    except Exception:
        return False


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def db():
    conn = get_conn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    existed = DB_PATH.exists() and DB_PATH.stat().st_size > 0
    if existed:
        with db() as c:
            version = c.execute("PRAGMA user_version").fetchone()[0]
        if version < 1:  # cadangkan database lama sebelum migrasi pertama
            shutil.copy2(DB_PATH, DB_PATH.with_suffix(".db.bak"))
    with db() as c:
        c.executescript(SCHEMA)
        for tbl, cols in ADD_COLUMNS.items():
            have = {r["name"] for r in c.execute(f"PRAGMA table_info({tbl})")}
            for col, ddl in cols.items():
                if col not in have:
                    c.execute(f"ALTER TABLE {tbl} ADD COLUMN {col} {ddl}")
        c.execute(INDEXES)
        c.execute("PRAGMA user_version=1")
        if c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            for u, n, p, r in DEMO_USERS:
                c.execute("INSERT INTO users(username,nama,password_hash,role) VALUES(?,?,?,?)",
                          (u, n, hash_password(p), r))
        if c.execute("SELECT COUNT(*) FROM produk").fetchone()[0] == 0:
            c.executemany("INSERT INTO produk(nama) VALUES(?)", [(p,) for p in PRODUK_AWAL])
