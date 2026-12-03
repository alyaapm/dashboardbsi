# Sistem Pelaporan Harian BSI Area Yogyakarta

## Akses
### Web: dashboardbsi.streamlit.app
### Menjalankan di Windows

1. Ekstrak ZIP ini ke folder baru yang kosong. Jangan menimpa folder proyek asli yang berisi database lokal.
2. Buka Command Prompt pada folder hasil ekstrak, yaitu folder yang langsung berisi `app.py`.
3. Periksa versi Python yang terpasang:

   ```bat
   py -0p
   ```

4. Gunakan Python 3.12. Jika Python 3.12 tersedia, jalankan perintah berikut satu per satu:

   ```bat
   py -3.12 -m venv .venv
   .venv\Scripts\python.exe -m pip install --upgrade pip
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   .venv\Scripts\python.exe -m streamlit run app.py
   ```
   Tidak perlu mengetik `streamlit run app.py` secara langsung. Menjalankan `python -m streamlit` memastikan Streamlit dipanggil dari Python environment yang sama dengan tempat library dipasang.

5. Jika `py -0p` tidak menampilkan Python 3.12, pasang Python 3.12 terlebih dahulu dari https://www.python.org/downloads/ lalu buka Command Prompt baru.

6. Jika pembuatan `.venv` gagal dengan pesan `Unable to copy ... venvlauncher.exe`, hapus folder `.venv` yang gagal dibuat (`rmdir /s /q .venv`) dan coba dengan instalasi Python 3.12. Jangan lanjut ke instalasi library sampai perintah pembuatan venv berhasil.

## Batasan

Versi demo memakai SQLite lokal. Perubahan yang dilakukan pengunjung dapat hilang ketika instance Streamlit Cloud dihentikan, dibangun ulang, atau dimulai ulang. Jangan gunakan untuk pencatatan operasional atau data penting. Untuk penggunaan berkelanjutan, database harus dipindahkan ke layanan penyimpanan persisten.

## Catatan perhitungan

- Total deal dihitung dari laporan berstatus `Disetujui` dan transaksi `Deal`.
- Nominal yang ditampilkan adalah nominal deal, bukan nominal pencairan.
- Target produk merupakan rincian dari target divisi, bukan target tambahan.
