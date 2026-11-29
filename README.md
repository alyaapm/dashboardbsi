# Sistem Pelaporan Harian ACFM

**Prototipe simulasi untuk dokumentasi PKL/portofolio. Bukan sistem resmi BSI dan tidak terhubung ke sistem operasional BSI.** Seluruh akun dan catatan yang dibuat otomatis merupakan data dummy.

## Menjalankan secara lokal

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Pada startup pertama, aplikasi membuat database SQLite, akun demo, produk contoh, target bulan berjalan, dan 30 laporan dummy. Seed hanya dijalankan jika tabel laporan masih kosong.

## Akun demo

| Peran | Username | Password |
|---|---|---|
| Admin | `admin` | `Admin#123` |
| Staf | `staf1` | `Staf#123` |
| Staf | `staf2` | `Staf#123` |
| Staf | `staf3` | `Staf#123` |

Akun ini hanya untuk demo publik. Jangan gunakan password atau data pribadi/operasional.

## Deploy ke Streamlit Community Cloud

1. Buat repository GitHub baru dan unggah file aplikasi (jangan unggah database lokal atau file data PKL asli).
2. Pastikan `app.py`, `db.py`, `services.py`, `theme.py`, `seed_demo.py`, `requirements.txt`, dan `config.toml` berada di root repository.
3. Di Streamlit Community Cloud, pilih repository tersebut, branch utama, dan Main file path `app.py`.
4. Deploy. Database dan data dummy dibuat otomatis saat aplikasi pertama kali dijalankan.

**Batasan penyimpanan:** versi demo memakai SQLite lokal. Perubahan yang dilakukan pengunjung dapat hilang ketika instance Streamlit Cloud dihentikan, dibangun ulang, atau dimulai ulang. Jangan gunakan versi ini untuk pencatatan operasional atau data penting. Untuk penggunaan berkelanjutan, pindahkan database ke layanan database terkelola yang persisten.

## Pengujian

```bash
python -m unittest test_manual -v
```

## Catatan perhitungan

- Total deal dihitung dari laporan berstatus `Disetujui` dan transaksi `Deal`.
- Nominal yang ditampilkan adalah nominal deal, bukan nominal pencairan.
- Target produk merupakan rincian dari target divisi, bukan target tambahan.
