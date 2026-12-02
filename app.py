"""Sistem Pelaporan Harian BSI Area Yogyakarta."""
import calendar
from datetime import date
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
import db
import services as sv
import theme
import seed_demo
from services import rp

st.set_page_config(page_title="BSI Area Yogyakarta Reporting System", page_icon="📊", layout="wide", initial_sidebar_state="expanded")

@st.cache_resource
def _init():
    db.init_db()
    seed_demo.seed_demo()
    return True

_init()
theme.inject()

LABEL = {"tanggal_deal": "Tanggal Deal", "kode_nasabah": "Kode Nasabah", "staf": "Nama Staf", "produk": "Produk",
         "nominal": "Nominal Deal", "waktu_input": "Waktu Input", "status_validasi": "Status Validasi"}
KOLOM = list(LABEL)


def tampil(df):
    d = df[KOLOM].copy()
    d["nominal"] = d["nominal"].map(rp)
    d["status_validasi"] = d["status_validasi"].map({"Menunggu Validasi": "🟡 Menunggu Validasi", "Disetujui": "🟢 Disetujui", "Ditolak": "🔴 Ditolak"})
    return d.rename(columns=LABEL)


def tabel(df):
    st.dataframe(df, use_container_width=True, hide_index=True)


def pesan(ok, msg):
    (st.success if ok else st.error)(msg)


def pilih_periode(key, today=date.today()):
    c1, c2 = st.columns(2)
    tahun = c1.selectbox("Tahun", range(today.year - 2, today.year + 2), index=2, key=f"th_{key}")
    bulan = c2.selectbox("Bulan", range(1, 13), index=today.month - 1, format_func=lambda m: sv.BULAN[m - 1], key=f"bl_{key}")
    return tahun, bulan


def download(label_prefix, sheets, nama_file, user):
    c1, c2 = st.columns(2)
    first = next(iter(sheets.values()))
    c1.download_button("⬇️ Unduh Excel (.xlsx)", sv.to_xlsx(sheets), f"{nama_file}.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       on_click=sv.log, args=(user["id"], "Ekspor Laporan", f"{label_prefix} xlsx"), key=f"x_{nama_file}")
    c2.download_button("⬇️ Unduh CSV", sv.to_csv(first), f"{nama_file}.csv", "text/csv",
                       on_click=sv.log, args=(user["id"], "Ekspor Laporan", f"{label_prefix} csv"), key=f"c_{nama_file}")


# ---------------- Login ----------------
def login_page():
    theme.brand_header()
    st.markdown(
        """<div class="login-intro">
            <div class="eyebrow">BSI AREA YOGYAKARTA</div>
            <h1>Sistem Pelaporan Harian BSI Area Yogyakarta</h1>
            <p>Catat laporan deal harian dan pantau pencapaian target divisi dalam satu tempat.</p>
            <span class="branding-note">SISTEM PELAPORAN HARIAN BSI AREA YOGYAKARTA</span>
        </div>""",
        unsafe_allow_html=True,
    )

    _, center, _ = st.columns([1, 1.05, 1])
    with center:
        with st.container(border=True):
            st.markdown(
                '<div class="login-card-title">Selamat datang</div>'
                '<div class="login-card-subtitle">Masuk menggunakan akun yang telah terdaftar.</div>',
                unsafe_allow_html=True
            )
            _login_form()

    # Informasi akun demo
    st.info("""
    **Silahkan login menggunakan akun berikut (hanya untuk percobaan)**

    **Supervisor**
    - Username: `svbsi`
    - Password: `svbsi123`

    **Staf**
    - Username: `stafbsi`
    - Password: `stafbsi123`
    """)

    st.markdown(
        '<div class="login-footer">BSI Area Yogyakarta Reporting System</div>',
        unsafe_allow_html=True
    )


def _login_form():
    with st.form("login"):
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")
        ok = st.form_submit_button("Masuk")

    if ok:
        user = sv.authenticate(u, p)
        if user:
            st.session_state.user = user
            st.rerun()
        st.error("Username atau password salah, atau akun nonaktif.")

# ---------------- Dashboard ----------------
def page_dashboard(user):
    is_admin = user["role"] == "Admin"
    theme.hero("Dashboard BSI Area Yogyakarta" if is_admin else "Dashboard", "Pantau pencapaian target dan kontribusi tim secara real-time")
    today = date.today()
    f = st.columns(4)
    tahun = f[0].selectbox("Tahun", range(today.year - 2, today.year + 2), index=2)
    bulan = f[1].selectbox("Bulan", range(1, 13), index=today.month - 1, format_func=lambda m: sv.BULAN[m - 1])
    prod = sv.list_produk()
    pid = f[2].selectbox("Produk", [None] + list(prod.id), format_func=lambda i: "Semua Produk" if i is None else dict(zip(prod.id, prod.nama))[i])
    sid = None
    if is_admin:
        us = sv.list_users()
        us = us[us.role == "Staf"]
        sid = f[3].selectbox("Staf", [None] + list(us.id), format_func=lambda i: "Semua Staf" if i is None else dict(zip(us.id, us.nama))[i])

    s = sv.ringkasan_bulan(tahun, bulan)
    st.subheader(f"Pencapaian Divisi — {sv.BULAN[bulan - 1]} {tahun}")
    st.caption("Ringkasan divisi dihitung dari laporan Disetujui berstatus Deal, tidak terpengaruh filter produk/staf. Nominal adalah nominal deal, bukan pencairan.")
    r1 = st.columns(3)
    r1[0].metric("Target Nominal Bulanan", rp(s["target"]) if s["target"] else "Belum diatur")
    r1[1].metric("Total Nominal Deal", rp(s["total"]))
    r1[2].metric("Pencapaian", f"{s['persen']:.2f}%" if s["persen"] is not None else "-")
    r2 = st.columns(3)
    r2[0].metric("Sisa Target", rp(s["sisa"]) if s["sisa"] is not None else "-",
                 delta="Target terlampaui" if (s["sisa"] is not None and s["sisa"] < 0) else None)
    r2[1].metric("Jumlah Nasabah Deal", s["nasabah"] + 0, delta=f"target {s['target_nasabah']}" if s["target_nasabah"] else None, delta_color="off")
    r2[2].metric("Menunggu Validasi", s["pending"])
    if s["persen"] is not None:
        theme.progress(s["persen"], f"{rp(s['total'])} dari {rp(s['target'])}")

    allv = sv._valid(tahun, bulan, None, pid)
    v = allv if sid is None else allv[allv.staf_id == sid]
    if v.empty:
        st.info("Belum ada laporan Disetujui pada filter ini.")
        return
    hari = calendar.monthrange(tahun, bulan)[1]
    idx = [f"{tahun:04d}-{bulan:02d}-{d:02d}" for d in range(1, hari + 1)]
    harian = v.groupby("tanggal_deal")["nominal"].sum().reindex(idx, fill_value=0)

    c1, c2 = st.columns(2)
    fig = go.Figure(go.Bar(x=idx, y=harian.values, name="Deal harian", marker_color=theme.TEAL))
    fig.update_layout(title="Nominal Deal Harian", xaxis_title="Tanggal", yaxis_title="Rp", margin=dict(t=40))
    c1.plotly_chart(fig, use_container_width=True)
    fig = go.Figure(go.Scatter(x=idx, y=harian.cumsum().values, mode="lines+markers", name="Akumulasi", line=dict(color=theme.GOLD, width=3), marker=dict(color=theme.TEAL, size=6), fill="tozeroy", fillcolor="rgba(240,180,60,.15)"))
    if s["target"] and pid is None and sid is None:
        fig.add_hline(y=s["target"], line_dash="dash", annotation_text="Target")
    fig.update_layout(title="Akumulasi Nominal Deal Bulanan", xaxis_title="Tanggal", yaxis_title="Rp", margin=dict(t=40))
    c2.plotly_chart(fig, use_container_width=True)

    c3, c4 = st.columns(2)
    fig = go.Figure(go.Bar(x=["Target", "Realisasi"], y=[s["target"], s["total"]], marker_color=[theme.GOLD, theme.TEAL]))
    fig.update_layout(title="Target vs Realisasi Deal (Divisi)", yaxis_title="Rp", margin=dict(t=40))
    c3.plotly_chart(fig, use_container_width=True)
    pr = v.groupby("produk").size().reset_index(name="Jumlah Nasabah Deal")
    c4.plotly_chart(px.bar(pr, x="produk", y="Jumlah Nasabah Deal", title="Nasabah Deal per Produk", color_discrete_sequence=[theme.TEAL]).update_layout(margin=dict(t=40), xaxis_title="Produk"), use_container_width=True)

    if is_admin:
        st_ = allv.groupby("staf")["nominal"].sum().reset_index()
        c5, c6 = st.columns(2)
        c5.plotly_chart(px.pie(st_, names="staf", values="nominal", title="Kontribusi Nominal Deal per Staf", hole=0.5).update_layout(margin=dict(t=40)), use_container_width=True)
        c6.plotly_chart(px.bar(st_.sort_values("nominal"), x="nominal", y="staf", orientation="h",
                               title="Perbandingan Pencapaian Antarstaf", color_discrete_sequence=[theme.GOLD]).update_layout(margin=dict(t=40), xaxis_title="Rp", yaxis_title="Staf"), use_container_width=True)
    else:
        mine = int(allv[allv.staf_id == user["id"]]["nominal"].sum())
        tot = int(allv["nominal"].sum())
        st.metric("Kontribusi Anda (nominal deal disetujui)", rp(mine), delta=f"{mine / tot * 100:.1f}% dari total divisi" if tot else None, delta_color="off")


# ---------------- Input / Riwayat ----------------
def page_input(user):
    theme.hero("Input Laporan Deal")
    prod = sv.list_produk(True)
    if prod.empty:
        st.warning("Belum ada produk aktif. Hubungi Supervisor.")
        return
    opsi = dict(zip(prod.id, prod.nama))
    with st.form("form_input"):
        st.text_input("Nama Staf", value=user["nama"], disabled=True)
        tgl = st.date_input("Tanggal Deal", value=date.today(), max_value=date.today())
        kode = st.text_input("Kode Nasabah", placeholder="NSB-0001", help="Format wajib: NSB- diikuti 4 angka. Contoh: NSB-0001.")
        nom = st.number_input("Nominal Deal (Rp)", min_value=1,step=1_000_000, value=1,format="%d")
        pid = st.selectbox("Produk Pembiayaan", list(opsi), format_func=opsi.get)
        ket = st.text_area("Keterangan (tanpa data pribadi nasabah)")
        ok = st.form_submit_button("Kirim Laporan")
    st.caption("Waktu input terisi otomatis. Jangan isi NIK, nomor rekening, CIF, telepon, atau alamat.")
    if ok:
        pesan(*sv.add_laporan(user["id"], tgl, kode, int(pid), nom, ket))


def filter_laporan(user, key, boleh_staf):
    today = date.today()
    c = st.columns(5)
    tahun = c[0].selectbox("Tahun", [None] + list(range(today.year - 2, today.year + 2)), index=3, format_func=lambda x: "Semua" if x is None else str(x), key=f"t{key}")
    bulan = c[1].selectbox("Bulan", [None] + list(range(1, 13)), index=today.month, format_func=lambda m: "Semua" if m is None else sv.BULAN[m - 1], key=f"b{key}")
    prod = sv.list_produk()
    pm = dict(zip(prod.id, prod.nama))
    pid = c[2].selectbox("Produk", [None] + list(prod.id), format_func=lambda i: "Semua" if i is None else pm[i], key=f"p{key}")
    status = c[3].selectbox("Status", [None] + sv.STATUS, format_func=lambda x: "Semua" if x is None else x, key=f"s{key}")
    q = c[4].text_input("Cari kode/keterangan", key=f"q{key}")
    sid = user["id"] if not boleh_staf else None
    if boleh_staf:
        us = sv.list_users()
        um = dict(zip(us.id, us.nama))
        sid = st.selectbox("Staf", [None] + list(us.id), format_func=lambda i: "Semua Staf" if i is None else um[i], key=f"u{key}")
    return sv.get_laporan(tahun, bulan, sid, pid, status, q.strip() or None)


def page_riwayat(user):
    theme.hero("Riwayat Laporan")
    df = filter_laporan(user, "rw", False)
    st.write(f"{len(df)} laporan")
    tabel(tampil(df)) if not df.empty else st.info("Tidak ada laporan.")
    ed = df[df.status_validasi != "Disetujui"] if not df.empty else df
    if ed.empty:
        return
    st.subheader("Ubah / Perbaiki Laporan")
    lab = {r.id: f"#{r.id} · {r.tanggal_deal} · {r.kode_nasabah} · {r.status_validasi}" for r in ed.itertuples()}
    lid = st.selectbox("Pilih laporan", list(lab), format_func=lab.get)
    r = ed[ed.id == lid].iloc[0]
    if r.status_validasi == "Ditolak":
        st.warning(f"Alasan penolakan: {r.alasan_tolak}")
    prod = sv.list_produk(True)
    opsi = dict(zip(prod.id, prod.nama))
    if int(r.produk_id) not in opsi:
        opsi[int(r.produk_id)] = r.produk
    with st.form(f"edit_{lid}"):
        tgl = st.date_input("Tanggal Deal", value=date.fromisoformat(r.tanggal_deal), max_value=date.today())
        kode = st.text_input("Kode Nasabah", value=r.kode_nasabah)
        pid = st.selectbox("Produk", list(opsi), index=list(opsi).index(int(r.produk_id)), format_func=opsi.get)
        nom = st.number_input("Nominal Deal (Rp)", min_value=0, step=1_000_000, value=int(r.nominal), format="%d")
        ket = st.text_area("Keterangan", value=r.keterangan or "")
        ok = st.form_submit_button("Simpan & Kirim Ulang")
    if ok:
        success, msg = sv.update_laporan(int(lid), user["id"], tgl, kode, int(pid), nom, ket)
        pesan(success, msg)
        if success:
            st.rerun()


def page_rekap_saya(user):
    theme.hero("Rekap Laporan Saya")
    tahun, bulan = pilih_periode("rk")
    df = sv.get_laporan(tahun, bulan, staf_id=user["id"])
    v = sv.hanya_valid(df)
    tot_div = sv.ringkasan_bulan(tahun, bulan)["total"]
    mine = int(v["nominal"].sum()) if not v.empty else 0
    c = st.columns(4)
    c[0].metric("Nominal Deal Disetujui", rp(mine))
    c[1].metric("Jumlah Deal Disetujui", len(v))
    c[2].metric("Menunggu Validasi", int((df.status_validasi == "Menunggu Validasi").sum()) if not df.empty else 0)
    c[3].metric("Ditolak", int((df.status_validasi == "Ditolak").sum()) if not df.empty else 0)
    st.caption(f"Kontribusi terhadap total divisi: {mine / tot_div * 100:.1f}%" if tot_div else "Total divisi bulan ini masih 0.")
    prod_df, hari_df = sv.rekap_produk(tahun, bulan, user["id"]), sv.rekap_harian(tahun, bulan, user["id"])
    st.subheader("Per Produk"); tabel(prod_df)
    st.subheader("Per Hari"); tabel(hari_df)
    lap = df[KOLOM].rename(columns=LABEL) if not df.empty else pd.DataFrame(columns=list(LABEL.values()))
    download("Rekap Saya", {"Rekap Harian": hari_df, "Rekap Produk": prod_df, "Semua Laporan": lap}, f"rekap_saya_{tahun}_{bulan:02d}", user)


# ---------------- Admin ----------------
def page_data_laporan(user):
    theme.hero("Data Laporan")
    df = filter_laporan(user, "dl", True)
    st.write(f"{len(df)} laporan")
    if df.empty:
        st.info("Tidak ada laporan.")
        return
    tabel(tampil(df))
    lab = {r.id: f"#{r.id} · {r.kode_nasabah} · {r.staf}" for r in df.itertuples()}
    lid = st.selectbox("Lihat detail laporan", list(lab), format_func=lab.get)
    r = df[df.id == lid].iloc[0]
    st.json({"Tanggal Deal": r.tanggal_deal, "Kode Nasabah": r.kode_nasabah, "Staf": r.staf, "Produk": r.produk,
             "Nominal Deal": rp(r.nominal), "Keterangan": r.keterangan, "Status Transaksi": r.status_transaksi,
             "Status Validasi": r.status_validasi, "Alasan Penolakan": r.alasan_tolak, "Waktu Input": r.waktu_input, "Waktu Ubah": r.waktu_ubah})


def page_validasi(user):
    theme.hero("Validasi Laporan")
    df = sv.get_laporan(status="Menunggu Validasi")
    if df.empty:
        st.info("Tidak ada laporan yang menunggu validasi.")
        return
    tabel(tampil(df))
    lab = {r.id: f"#{r.id} · {r.tanggal_deal} · {r.kode_nasabah} · {r.staf} · {rp(r.nominal)}" for r in df.itertuples()}
    lid = st.selectbox("Pilih laporan", list(lab), format_func=lab.get)
    r = df[df.id == lid].iloc[0]
    st.write(f"**Produk:** {r.produk}  |  **Keterangan:** {r.keterangan or '-'}  |  **Waktu input:** {r.waktu_input}")
    with st.form("validasi"):
        alasan = st.text_input("Alasan penolakan (wajib bila menolak)")
        a, b = st.columns(2)
        setuju = a.form_submit_button("✅ Setujui")
        tolak = b.form_submit_button("❌ Tolak")
    if setuju or tolak:
        ok, msg = sv.validasi_laporan(int(lid), user["id"], setuju, alasan)
        pesan(ok, msg)
        if ok:
            st.rerun()


def page_target(user):
    theme.hero("Target Bulanan Divisi BSI Area Yogyakarta")
    tahun, bulan = pilih_periode("tg")
    t = sv.get_target(tahun, bulan)
    with st.form("target"):
        nom = st.number_input("Target Nominal Pembiayaan (Rp)", min_value=0, step=10_000_000, value=int(t["target_nominal"]) if t else 0, format="%d")
        nas = st.number_input("Target Jumlah Nasabah (opsional, 0 = kosong)", min_value=0, step=1, value=int(t["target_nasabah"] or 0) if t else 0)
        ket = st.text_input("Keterangan Target", value=(t or {}).get("keterangan", "") or "")
        ok = st.form_submit_button("Simpan Target Divisi")
    if ok:
        success, msg = sv.set_target(tahun, bulan, nom, nas, ket, user["id"])
        pesan(success, msg)
        if success:
            st.rerun()
    st.subheader("Target per Produk (opsional)")
    st.caption("Rincian dari target divisi, bukan tambahan. Totalnya tidak boleh melebihi target divisi.")
    if t:
        prod = sv.list_produk(True)
        pm = dict(zip(prod.id, prod.nama))
        with st.form("tprod"):
            pid = st.selectbox("Produk", list(pm), format_func=pm.get)
            tn = st.number_input("Target Produk (Rp)", min_value=0, step=10_000_000, value=0, format="%d")
            ok2 = st.form_submit_button("Simpan Target Produk")
        if ok2:
            success, msg = sv.set_target_produk(tahun, bulan, int(pid), tn, user["id"])
            pesan(success, msg)
            if success:
                st.rerun()
        tp = sv.get_target_produk(tahun, bulan)
        if not tp.empty:
            v = sv.rekap_produk(tahun, bulan)
            tp = tp.merge(v[["Produk", "Total Nominal Deal (Rp)"]], left_on="produk", right_on="Produk", how="left").fillna({"Total Nominal Deal (Rp)": 0})
            tp["Pencapaian (%)"] = (tp["Total Nominal Deal (Rp)"] / tp["target_nominal"].replace(0, pd.NA) * 100).round(2)
            tabel(tp[["produk", "target_nominal", "Total Nominal Deal (Rp)", "Pencapaian (%)"]].rename(columns={"produk": "Produk", "target_nominal": "Target Produk (Rp)"}))
    else:
        st.info("Isi target divisi terlebih dahulu.")
    st.subheader("Riwayat Perubahan Target")
    h = sv.get_target_riwayat(tahun, bulan)
    tabel(h.rename(columns={"waktu": "Waktu", "jenis": "Jenis", "produk": "Produk", "nominal_lama": "Nominal Lama", "nominal_baru": "Nominal Baru",
                            "nasabah_lama": "Nasabah Lama", "nasabah_baru": "Nasabah Baru", "keterangan": "Keterangan", "diubah_oleh": "Diubah Oleh"}))


def page_staf(user):
    theme.hero("Data Staf")

    us = sv.list_users()

    tabel(
        us.assign(
            role=us.role.map({
                "Admin": "Supervisor BSI Area Yogyakarta",
                "Staf": "Staf BSI Area Yogyakarta"
            }),
            aktif=us.aktif.map({
                1: "Aktif",
                0: "Nonaktif"
            })
        ).rename(columns={
            "username": "Username",
            "nama": "Nama",
            "role": "Role",
            "aktif": "Status",
            "created_at": "Dibuat"
        }).drop(columns="id")
    )

    # TAMBAH AKUN
    with st.form("tambah_user", clear_on_submit=True):
        st.subheader("Tambah Akun")

        u = st.text_input("Username")
        n = st.text_input("Nama")
        p = st.text_input(
            "Password (minimal 8 karakter)",
            type="password"
        )

        r = st.selectbox(
            "Role",
            ["Staf", "Admin"],
            format_func=lambda x: {
                "Staf": "Staf BSI Area Yogyakarta",
                "Admin": "Supervisor BSI Area Yogyakarta"
            }[x]
        )

        ok = st.form_submit_button("Tambah")

    if ok:
        success, msg = sv.add_user(
            u, n, p, r, user["id"]
        )
        pesan(success, msg)

        if success:
            st.rerun()

    # UBAH AKUN
    if us.empty:
        st.info("Belum ada akun.")
        return

    um = {
        r.id: f"{r.nama} ({r.username})"
        for r in us.itertuples()
    }

    uid = st.selectbox(
        "Pilih akun yang akan diubah",
        list(um),
        format_func=um.get
    )

    cur = us[us.id == uid].iloc[0]

    with st.form(f"ubah_user_{uid}"):
        st.subheader("Ubah Akun")

        n = st.text_input("Nama", value=cur.nama)

        r = st.selectbox(
            "Role",
            ["Staf", "Admin"],
            index=["Staf", "Admin"].index(cur.role),
            format_func=lambda x: {
                "Staf": "Staf BSI Area Yogyakarta",
                "Admin": "Supervisor BSI Area Yogyakarta"
            }[x]
        )

        a = st.checkbox(
            "Akun aktif",
            value=bool(cur.aktif)
        )

        p = st.text_input(
            "Password baru (kosongkan jika tidak diubah)",
            type="password"
        )

        ok = st.form_submit_button("Simpan Perubahan")

    if ok:
        success, msg = sv.update_user(
            int(uid), n, a, p, r, user["id"]
        )

        pesan(success, msg)

        if success:
            st.rerun()

def page_produk(user):
    theme.hero("Data Produk")
    pr = sv.list_produk()
    tabel(pr.assign(aktif=pr.aktif.map({1: "Aktif", 0: "Nonaktif"})).rename(columns={"nama": "Produk", "aktif": "Status"}).drop(columns="id"))
    with st.form("tambah_produk", clear_on_submit=True):
        n = st.text_input("Nama produk baru")
        ok = st.form_submit_button("Tambah Produk")
    if ok:
        success, msg = sv.add_produk(n, user["id"])
        pesan(success, msg)
        if success:
            st.rerun()
    if pr.empty:
        return
    pm = dict(zip(pr.id, pr.nama))
    pid = st.selectbox("Ubah produk", list(pm), format_func=pm.get)
    cur = pr[pr.id == pid].iloc[0]
    with st.form(f"ubah_produk_{pid}"):
        n = st.text_input("Nama", value=cur.nama)
        a = st.checkbox("Aktif", value=bool(cur.aktif))
        ok = st.form_submit_button("Simpan")
    if ok:
        success, msg = sv.update_produk(int(pid), n, a, user["id"])
        pesan(success, msg)
        if success:
            st.rerun()


def page_ekspor(user):
    theme.hero("Ekspor Laporan")
    jenis = st.selectbox("Jenis rekap", ["Rekap Harian", "Rekap Bulanan", "Rekap per Staf", "Rekap per Produk", "Perbandingan Target vs Realisasi"])
    tahun, bulan = pilih_periode("ek")
    if jenis == "Rekap Harian":
        df = sv.rekap_harian(tahun, bulan)
    elif jenis == "Rekap Bulanan":
        df = sv.rekap_bulanan(tahun)
    elif jenis == "Rekap per Staf":
        df = sv.rekap_staf(tahun, bulan)
    elif jenis == "Rekap per Produk":
        df = sv.rekap_produk(tahun, bulan)
    else:
        df = sv.target_vs_realisasi(tahun)
    st.caption("Hanya laporan Disetujui berstatus Deal. Angka ekspor berupa Rupiah penuh tanpa format, sama dengan data di aplikasi.")
    tabel(df)
    download(jenis, {jenis[:31]: df}, f"{jenis.lower().replace(' ', '_')}_{tahun}_{bulan:02d}", user)


def page_log(user):
    theme.hero("Log Aktivitas")
    tabel(sv.get_log().rename(columns={"waktu": "Waktu", "pengguna": "Pengguna", "aksi": "Aktivitas", "detail": "Detail"}))


ADMIN = {"Dashboard BSI Area Yogyakarta": page_dashboard, "Input Laporan Deal": page_input, "Data Laporan": page_data_laporan,
         "Validasi Laporan": page_validasi, "Target Bulanan": page_target, "Data Staf": page_staf,
         "Data Produk": page_produk, "Ekspor Laporan": page_ekspor, "Log Aktivitas": page_log}
STAF = {"Dashboard": page_dashboard, "Input Laporan Deal": page_input, "Riwayat Laporan": page_riwayat, "Rekap Laporan Saya": page_rekap_saya}


def main():
    user = st.session_state.get("user")
    if user:  # pastikan akun masih aktif
        user = sv.get_user(user["id"])
        st.session_state.user = user
    if not user:
        login_page()
        return
    theme.brand_header()
    menu = ADMIN if user["role"] == "Admin" else STAF
    with st.sidebar:
        st.markdown(f"**{user['nama']}**  \nRole: {'Supervisor' if user['role'] == 'Admin' else 'Staf BSI'}")
        pilih = st.radio("Menu", list(menu))
        if st.button("Keluar"):
            sv.log(user["id"], "Logout")
            st.session_state.clear()
            st.rerun()
        st.caption("Sistem pencatatan dan pemantauan laporan deal harian BSI Area Yogyakarta.")
    menu[pilih](user)


main()
