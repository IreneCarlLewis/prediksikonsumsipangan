import pandas as pd
import streamlit as st

import pelatihan as P
import penyimpanan as S
import validasi as V
import matplotlib.pyplot as plt
from utils import NAMA_PANGAN, baca_data_panel, gaya_grafik, tinggi_tabel

# 1. MASUK ADMIN
try:
    username_admin = st.secrets["ADMIN_USERNAME"] # username admin dari secrets.toml
    password_admin = st.secrets["ADMIN_PASSWORD"] # password admin dari secrets.toml
except Exception:
    st.error("Username atau password admin belum diatur. Tambahkan ADMIN_USERNAME dan ADMIN_PASSWORD "
             "pada file .streamlit/secrets.toml atau menu Secrets di Streamlit Cloud.")
    st.stop()

if "admin" not in st.session_state:
    st.session_state["admin"] = False

if not st.session_state["admin"]:
    # tampilan login
    st.html("""
    <style>
    /* lapisan gelap di belakang kotak login (tidak menghalangi klik menu) */
    [data-testid="stMain"]::before {
        content: ""; position: fixed; inset: 0;
        background: rgba(46, 35, 24, 0.35); pointer-events: none; z-index: 0;
    }
    /* kotak login */
    [class*="st-key-kotak_login"] {
        position: relative; z-index: 1;
        margin-top: 12vh;
        background-color: #FCF9F3;
        border: 1px solid #E6D6BC;
        border-top: 5px solid #C19966;
        border-radius: 1.3rem;
        padding: 2rem 2rem 1.5rem 2rem;
        box-shadow: 0 12px 32px rgba(46, 35, 24, 0.25);
    }
    [class*="st-key-kotak_login"] h2 { text-align: center; margin-bottom: 0; }
    .keterangan-login { text-align: center; color: #8C7B68; margin-bottom: 0.5rem; }
    </style>
    """)

    kiri, tengah, kanan = st.columns([1, 1.6, 1]) # kotak login di kolom tengah
    with tengah:
        with st.container(key="kotak_login"):
            st.markdown("## :material/lock: Masuk Admin")
            st.markdown('<p class="keterangan-login">Halaman Perbarui Model hanya untuk admin.</p>',
                        unsafe_allow_html=True)
            with st.form("form_login", border=False):
                username = st.text_input("Username", placeholder="Masukkan username admin")
                password = st.text_input("Password", type="password", placeholder="Masukkan password admin")
                masuk = st.form_submit_button("Masuk", type="primary", width="stretch",
                                              icon=":material/login:")
            if masuk:
                # keduanya harus benar (pesan tidak memberi tahu bagian mana yang salah)
                if username == username_admin and password == password_admin:
                    st.session_state["admin"] = True
                    st.rerun()
                else:
                    st.error("Username atau password salah.")
    st.stop() # halaman berhenti di sini jika belum masuk

# KEPALA HALAMAN (sama seperti halaman lain)
# sembunyikan tombol "+" (tambah file) pada kotak unggah, karena hanya satu file yang dipakai
st.html("""
<style>
[data-testid="stFileUploader"] button[aria-label="Add files"] { display: none; }
</style>
""")

data_lama = baca_data_panel()
info = S.baca_info_model()

with st.container(key="kepala_beranda"):
    st.title("Perbarui Model")
    st.markdown("Perbarui model ketika data baru dari BPS tersedia. Model dilatih ulang dengan cara yang "
                "sama seperti pada penelitian.")
    if st.button("Keluar", icon=":material/logout:"):
        st.session_state["admin"] = False
        st.session_state.pop("hasil_baru", None)
        st.rerun()

# MODEL YANG SEDANG DIPAKAI
# pop-up konfirmasi sebelum model dikembalikan ke model default
@st.dialog("Kembalikan ke model default?")
def konfirmasi_kembalikan():
    st.markdown("Model yang sedang dipakai akan diganti dengan model hasil penelitian (data 2022–2025). "
                "Model hasil pembaruan akan hilang.")
    kolom_ya, kolom_batal = st.columns(2)

    if kolom_ya.button("Ya, kembalikan", type="primary", width="stretch"):
        S.kembalikan_model_default()
        st.cache_data.clear() # hapus tabel lama yang tersimpan di cache
        st.cache_resource.clear() # hapus model lama yang tersimpan di cache
        st.session_state.pop("hasil_baru", None)
        st.session_state["sudah_dikembalikan"] = True
        st.rerun() # tutup pop-up dan reload halaman

    if kolom_batal.button("Batal", width="stretch"):
        st.rerun() # tutup pop-up, model yang dipakai tidak berubah


with st.container(border=True, key="kartu_model_aktif"):
    st.subheader(":material/inventory_2: Model yang sedang dipakai")
    k1, k2, k3 = st.columns(3)
    k1.metric("Terakhir dilatih", info["tanggal_diperbarui"].split(" ")[0], border=True)
    k2.metric("Tahun data", f"{info['tahun_awal']}–{info['tahun_akhir']}", border=True)
    k3.metric("Jumlah baris data", f"{info['jumlah_baris']:,}".replace(",", "."), border=True)
    st.caption(f"{info['sumber']}, dilatih pada {info['tanggal_diperbarui']}.")

    # pesan setelah model disimpan atau dikembalikan (ditampilkan setelah halaman dimuat ulang)
    if st.session_state.pop("sudah_disimpan", False):
        st.success("Model baru berhasil disimpan dan sudah dipakai oleh seluruh halaman.")
    if st.session_state.pop("sudah_dikembalikan", False):
        st.success("Model default berhasil dikembalikan dan sudah dipakai oleh seluruh halaman.")

    # tombol hanya muncul jika model yang dipakai adalah hasil pembaruan
    if not S.model_default_dipakai():
        if st.button("Kembalikan ke model default", icon=":material/restore:"):
            konfirmasi_kembalikan()

# 2. UNDUH TEMPLATE
with st.container(border=True, key="kartu_unduh"):
    st.subheader(":material/download: 1. Unduh template")
    st.markdown("Isi sheet **data** dengan data baru. Penjelasan setiap kolom ada di sheet **petunjuk** "
                "dan **asal_kolom**.")
    st.download_button("Unduh template Excel", data=V.buat_template(data_lama),
                       file_name="template_data_baru.xlsx", icon=":material/description:")

# 3. UNGGAH DAN PERIKSA DATA
with st.container(border=True, key="kartu_unggah"):
    st.subheader(":material/upload_file: 2. Unggah data baru")
    berkas = st.file_uploader("Pilih file Excel yang sudah diisi", type="xlsx")

    if berkas is None:
        # kotak unggah kosong (misalnya setelah pindah halaman):
        # jika ada hasil pelatihan yang belum disimpan, hasil itu tetap ditampilkan di bawah
        if "hasil_baru" not in st.session_state:
            st.stop()
        st.info("Hasil pelatihan sebelumnya belum disimpan dan masih ditampilkan di bawah. "
                "Unggah file lagi jika ingin melatih ulang.")
    else:
        try:
            unggahan = pd.read_excel(berkas, sheet_name="data")
        except Exception:
            st.error("Sheet 'data' tidak ditemukan. Gunakan template yang diunduh dari halaman ini.")
            st.stop()

        galat, peringatan, info_data, gabungan = V.periksa_data(unggahan, data_lama)
        for pesan in galat:
            st.error(pesan)
        for pesan in peringatan:
            st.warning(pesan)
        for pesan in info_data:
            st.info(pesan)
        if galat:
            st.stop() # data harus diperbaiki dulu

# 4. LATIH ULANG (hanya tampil jika ada file yang diunggah)
if berkas is not None:
    with st.container(border=True, key="kartu_latih"):
        st.subheader(":material/model_training: 3. Latih ulang model")
        st.markdown("Pelatihan memakai cara yang sama dengan penelitian: K-Means (k = 3), lalu Random Forest dan "
                    "Regresi Linear Berganda pada setiap cluster.")

        if st.button("Mulai pelatihan", type="primary", icon=":material/play_arrow:"):
            # pesan ini hanya tampil selama pelatihan berjalan
            pesan = st.warning("Pelatihan sedang berjalan dan membutuhkan beberapa menit. "
                               "Jangan menutup atau berpindah halaman.", icon=":material/hourglass_top:")
            bar = st.progress(0.0, text="Clustering dan persiapan data...")

            def progres(teks, persen):
                bar.progress(persen, text=teks)

            cluster_lama = data_lama.drop_duplicates("Kabupaten/Kota").set_index("Kabupaten/Kota")["cluster"]
            with st.spinner("Model sedang dilatih..."):
                st.session_state["hasil_baru"] = P.latih_semua(gabungan, cluster_lama, progres)
            st.session_state["file_hasil_baru"] = berkas.name # nama file yang dipakai untuk melatih
            bar.progress(1.0, text="Pelatihan selesai.")
            pesan.empty() # hapus pesan setelah pelatihan selesai

if "hasil_baru" not in st.session_state:
    st.stop()
hasil = st.session_state["hasil_baru"]

# 5. HASIL MODEL BARU
with st.container(border=True, key="kartu_hasil_model"):
    st.subheader(":material/analytics: 4. Hasil model baru")
    st.caption(f"Dilatih dari file {st.session_state['file_hasil_baru']}. Hasil ini belum disimpan.")

    # a. kelompok wilayah
    panel = hasil["data_panel"]
    kelompok = panel.drop_duplicates("Kabupaten/Kota").groupby("cluster").size().reset_index(name="Jumlah kab/kota")
    kelompok["Nama kelompok"] = kelompok["cluster"].map(hasil["nama_cluster"])
    st.markdown("**Kelompok wilayah**")
    st.dataframe(kelompok, hide_index=True, width="stretch")

    # b. Silhouette dan SSE dalam bentuk grafik
    silhouette = hasil["silhouette"]
    k_terbaik = silhouette.loc[silhouette["Silhouette"].idxmax(), "k"]
    nilai_k3 = silhouette.loc[silhouette["k"] == 3, "Silhouette"].iloc[0]
    st.markdown(f"**Evaluasi jumlah cluster** (Silhouette k = 3: {nilai_k3:.3f})")
    if k_terbaik != 3:
        st.warning(f"Silhouette tertinggi ada pada k = {k_terbaik}. Model tetap memakai k = 3 seperti pada penelitian.")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9, 3.2))
    ax1.plot(silhouette["k"], silhouette["Silhouette"], marker="o", color="#77542E")
    ax1.set_title("Silhouette Coefficient (makin tinggi makin baik)")
    ax2.plot(silhouette["k"], silhouette["SSE"], marker="o", color="#C19966")
    ax2.set_title("SSE / metode Elbow (cari tekukan)")
    for ax in [ax1, ax2]:
        ax.axvline(3, color="#8C7B68", linestyle="--", linewidth=1)      # garis k = 3 yang dipakai
        ax.set_xlabel("Jumlah cluster (k)")
        ax.set_xticks(silhouette["k"])
        gaya_grafik(ax)
    ax1.annotate("k = 3", xy=(3, nilai_k3), xytext=(3.3, nilai_k3 - 0.01), color="#77542E")
    fig.tight_layout()
    st.pyplot(fig)

    # c. R2 data uji: satu kolom untuk setiap cluster dan model
    metrik = hasil["metrik"].copy()
    metrik["Kelompok pangan"] = metrik["target"].map(NAMA_PANGAN)
    metrik["Kolom"] = "Cluster " + metrik["cluster"].astype(str) + " – " + metrik["model"]
    tabel_r2 = metrik.pivot_table(index="Kelompok pangan", columns="Kolom", values="R2").round(3).reset_index()
    st.markdown("**R² data uji setiap kelompok pangan**")
    st.dataframe(tabel_r2, hide_index=True, width="stretch", height=tinggi_tabel(len(tabel_r2)))

# 6. SIMPAN MODEL
# pop-up konfirmasi sebelum model baru disimpan
@st.dialog("Simpan dan gunakan model baru?")
def konfirmasi_simpan():
    st.markdown("Model yang sedang dipakai akan diganti dengan model baru. Seluruh halaman aplikasi "
                "akan langsung memakai model baru ini.")
    kolom_ya, kolom_batal = st.columns(2)

    if kolom_ya.button("Ya, simpan", type="primary", width="stretch"):
        with st.spinner("Menyimpan model..."):
            S.simpan_hasil(hasil)
        st.cache_data.clear() # hapus tabel lama yang tersimpan di cache
        st.cache_resource.clear() # hapus model lama yang tersimpan di cache
        st.session_state.pop("hasil_baru", None)
        st.session_state["sudah_disimpan"] = True
        st.rerun() # tutup pop-up dan muat ulang halaman

    if kolom_batal.button("Batal", width="stretch"):
        st.rerun() # tutup pop-up, model lama tetap dipakai


with st.container(border=True, key="kartu_simpan"):
    st.subheader(":material/save: 5. Simpan model")
    st.markdown("Jika disimpan, seluruh halaman aplikasi akan memakai model baru ini.")
    if st.button("Simpan dan gunakan model baru", type="primary", icon=":material/check:"):
        konfirmasi_simpan()