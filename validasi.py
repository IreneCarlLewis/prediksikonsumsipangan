import difflib # library bawaan Python untuk mencari kata yang mirip
from io import BytesIO # tempat menyimpan file Excel di memori (tanpa disimpan ke laptop)

import pandas as pd

from pelatihan import FAKTOR, TARGET

KOLOM_WAJIB = ["Kabupaten/Kota", "Tahun"] + TARGET + FAKTOR

# isi sheet "petunjuk"
ATURAN_PENGISIAN = [
    "Isi sheet 'data' mulai baris kedua. Jangan mengubah judul kolom.",
    "Cukup isi data yang BARU (misalnya tahun 2026). Data lama tidak perlu disalin.",
    "Baris dengan kabupaten/kota dan tahun yang sudah ada akan MENGGANTIKAN data lama.",
    "Nilai '-' pada publikasi BPS berarti tidak ada konsumsi: isi dengan 0.",
    "Kosongkan sel hanya jika datanya memang tidak tersedia. Baris yang memiliki sel kosong tidak digunakan.",
    "Jangan menulis satuan di dalam sel. Isi angkanya saja.",
    "Setiap kolom Total_... adalah jumlah subkomoditas pada sheet asal_kolom. Subkomoditas bersatuan ons dikali 0,1.",
]

PETUNJUK_KOLOM = [
    # (kolom, arti, satuan, nilai yang diterima)
    ("Kabupaten/Kota", "Nama kabupaten/kota, harus sama dengan sheet daftar_kabkota", "-", "-"),
    ("Tahun", "Tahun data", "-", "bilangan bulat, misalnya 2026"),
    ("Total_Padi", "Konsumsi padi-padian per kapita per minggu", "kg", "≥ 0"),
    ("Total_Umbi", "Konsumsi umbi-umbian per kapita per minggu", "kg", "≥ 0"),
    ("Total_Ikan", "Konsumsi ikan/udang/cumi/kerang per kapita per minggu", "kg", "≥ 0"),
    ("Total_Daging", "Konsumsi daging per kapita per minggu", "kg", "≥ 0"),
    ("Total_Telur", "Konsumsi telur per kapita per minggu", "butir", "≥ 0"),
    ("Total_Sayur", "Konsumsi sayur-sayuran per kapita per minggu", "kg", "≥ 0"),
    ("Total_Kacang", "Konsumsi kacang-kacangan per kapita per minggu", "kg", "≥ 0"),
    ("Total_Buah", "Konsumsi buah-buahan per kapita per minggu", "kg", "≥ 0"),
    ("Total_Minyak", "Konsumsi minyak per kapita per minggu", "liter", "≥ 0"),
    ("Total_Kelapa", "Konsumsi kelapa per kapita per minggu", "butir", "≥ 0"),
    ("Total_Bumbupadat", "Konsumsi bumbu-bumbuan padat per kapita per minggu", "gram", "≥ 0"),
    ("Total_Bumbucair", "Konsumsi bumbu-bumbuan cair per kapita per minggu", "× 100 ml", "≥ 0"),
    ("Nilai_kp", "Kepadatan penduduk", "jiwa/km²", "> 0"),
    ("Nilai_ipm", "Indeks Pembangunan Manusia", "-", "0–100"),
    ("P0", "Persentase penduduk miskin", "%", "0–100"),
    ("Nilai_tpt", "Tingkat Pengangguran Terbuka", "%", "0–100"),
]

# isi sheet "asal_kolom" (dari notebook PRAPEMROSESAN)
ASAL_KOLOM = [
    # (kolom, satuan, subkomoditas yang dijumlahkan, tidak dihitung, konversi satuan)
    ("Total_Padi", "kg",
     "Beras (beras lokal, kualitas unggul, impor); Beras ketan; Jagung basah dengan kulit; "
     "Jagung pipilan/beras jagung/jagung titil; Tepung terigu; Padi-padian lainnya", "-", "-"),
    ("Total_Umbi", "kg",
     "Ketela pohon/singkong; Ketela rambat/ubi jalar; Sagu (bukan dari ketela pohon); Talas/keladi; Kentang; "
     "Gaplek; Umbi-umbian lainnya", "-", "-"),
    ("Total_Ikan", "kg",
     "Bandeng; Bandeng diawetkan; Baronang; Bawal; Cakalang,dencis; Cumi-cumi, sotong, gurita; "
     "Cumi-cumi, sotong, gurita diawetkan; Ekor kuning; Gabus; Gabus diawetkan; Gurame; "
     "Ikan dalam kaleng (sardencis, tuna dalam kaleng, dsb); Ikan diawetkan lainnya; Ikan segar/basah lainnya; "
     "Kakap; Kembung diawetkan/peda; Kembung, lema/tatare, banyar/banyara; Kerang, siput, bekicot, remis; "
     "Ketam, kepiting, rajungan; Lele; Mas; Mujair; Nila; Patin; Selar; Selar diawetkan; Sepat diawetkan; "
     "Tenggiri; Tenggiri diawetkan; Teri; Teri diawetkan; Tongkol; Tongkol/tuna/cakalang diawetkan; Tuna; "
     "Udang dan hewan air lainnya yang diawetkan; Udang dan hewan air lainnya yang segar lainnya; "
     "Udang diawetkan (ebi, rebon); Udang, lobster",
     "Subkomoditas yang baru muncul setelah 2024",
     "Subkomoditas diawetkan dan ikan dalam kaleng (ons) dikali 0,1"),
    ("Total_Daging", "kg",
     "Daging sapi; Daging kambing, domba/biri-biri; Daging babi; Daging ayam ras; Daging ayam kampung; "
     "Daging segar lainnya; Tetelan, sandung lamur; Lainnya (hati, jeroan, iga, kaki, buntut, kepala, dsb)",
     "Subkomoditas yang baru muncul setelah 2024", "-"),
    ("Total_Telur", "butir",
     "Telur ayam ras; Telur ayam kampung; Telur itik/telur itik manila; "
     "Telur lainnya (telur puyuh, telur asin, telur penyu, telur angsa, dsb)",
     "Seluruh jenis susu (satuannya berbeda-beda)", "-"),
    ("Total_Sayur", "kg",
     "Bayam; Kangkung; Kol/kubis; Sawi putih (petsai); Sawi hijau; Buncis; Kacang panjang; "
     "Tomat sayur, tomat ceri; Wortel; Mentimun; Daun ketela pohon/daun singkong; Terong; Tauge; "
     "Labu, labu siam, labu parang; Nangka muda; Pepaya muda; Jengkol; Bawang merah; Bawang putih; "
     "Bawang bombay; Cabe merah; Cabe hijau; Cabe rawit; Sayur-sayuran lainnya",
     "Bahan sayur sop/capcay/kimlo (paket); bahan sayur asam/lodeh (paket); subkomoditas yang baru muncul "
     "pada 2025 (daun kelor, daun katuk, jamur, rebung, oyong, dll.)",
     "Bawang merah, bawang putih, dan bawang bombay dikali 0,1 jika masih dalam ons. "
     "Periksa juga apakah label bawang merah dan bawang putih tertukar."),
    ("Total_Kacang", "kg",
     "Kacang kedele; Kacang tanah tanpa kulit; Kacang lainnya; Tahu; Tempe; Oncom; Hasil lain dari kacang-kacangan",
     "-", "Oncom dan hasil lain dari kacang-kacangan (ons) dikali 0,1"),
    ("Total_Buah", "kg",
     "Jeruk, jeruk bali; Mangga; Apel; Alpokat; Rambutan; Duku, langsat; Durian; Salak; Pisang ambon; "
     "Pisang lainnya; Pepaya; Jambu biji; Semangka; Tomat buah; Buah-buahan lainnya",
     "Subkomoditas yang baru muncul setelah 2024", "-"),
    ("Total_Minyak", "liter", "Minyak goreng (kelapa sawit, bunga matahari); Minyak kelapa",
     "Kelapa; minyak dan kelapa lainnya", "-"),
    ("Total_Kelapa", "butir", "Kelapa (tidak termasuk santan instan)", "Minyak; minyak dan kelapa lainnya", "-"),
    ("Total_Bumbupadat", "gram",
     "Garam; Kemiri; Ketumbar/jinten; Merica/lada; Jahe; Kunyit; Asam; Terasi/petis; Penyedap masakan/vetsin; "
     "Bumbu maskan jadi/kemasan, bumbu racikan; Bumbu dapur lainnya (kencur, pala, kapulaga, dsb)",
     "Kecap, sambal jadi, saos tomat (masuk bumbu cair); bumbu dapur lainnya (pala, jahe, kunyit, dsb)", "-"),
    ("Total_Bumbucair", "× 100 ml", "Kecap; Sambal jadi; Saos tomat", "Seluruh bumbu padat", "-"),
]

# 1. TEMPLATE
def buat_template(data_lama):
    """Membuat file template Excel 4 sheet. Hasilnya dipakai tombol unduh di aplikasi."""
    sheet_data = pd.DataFrame(columns=KOLOM_WAJIB) # hanya judul kolom
    aturan = pd.DataFrame({"Aturan pengisian": ATURAN_PENGISIAN})
    petunjuk = pd.DataFrame(PETUNJUK_KOLOM, columns=["Kolom", "Arti", "Satuan", "Nilai yang diterima"])
    asal = pd.DataFrame(ASAL_KOLOM, columns=["Kolom", "Satuan", "Subkomoditas yang dijumlahkan",
                                             "Tidak dihitung", "Konversi satuan"])
    daftar = pd.DataFrame({"Kabupaten/Kota": sorted(data_lama["Kabupaten/Kota"].unique())})

    # tambahkan rentang nilai data yang sedang dipakai, sebagai pembanding bagi admin
    rentang = []
    for kolom in petunjuk["Kolom"]:
        if kolom in TARGET or kolom in FAKTOR:
            rentang.append(f"{data_lama[kolom].min()} – {data_lama[kolom].max()}")
        else:
            rentang.append("-")
    petunjuk["Rentang data saat ini"] = rentang

    berkas = BytesIO()
    with pd.ExcelWriter(berkas) as f:
        sheet_data.to_excel(f, sheet_name="data", index=False)
        aturan.to_excel(f, sheet_name="petunjuk", index=False)
        petunjuk.to_excel(f, sheet_name="petunjuk", index=False, startrow=len(aturan) + 2)
        asal.to_excel(f, sheet_name="asal_kolom", index=False)
        daftar.to_excel(f, sheet_name="daftar_kabkota", index=False)
    return berkas.getvalue()

# 2. PEMERIKSAAN DATA
def daftar_singkat(daftar, batas):
    # menuliskan paling banyak `batas` isi daftar, sisanya ditulis "dan ... lainnya"
    teks = ", ".join(str(isi) for isi in daftar[:batas])
    if len(daftar) > batas:
        teks = teks + f", dan {len(daftar) - batas} lainnya"
    return teks

def catat_baris(df, salah, pesan, daftar_pesan):
    # jika ada baris yang salah, catat pesannya beserta nomor baris di Excel (maksimal 10 baris)
    if salah.any():
        nomor_baris = df.loc[salah, "baris_excel"].tolist()
        daftar_pesan.append(f"{pesan} pada baris Excel {daftar_singkat(nomor_baris, 10)}.")

def periksa_data(unggahan, data_lama):
    # unggahan  : isi sheet 'data' dari file yang diunggah
    # data_lama : data panel yang sedang dipakai aplikasi
    # Hasil (4 nilai):
    # galat: masalah yang menghentikan proses, harus diperbaiki di Excel
    # peringatan:hal yang perlu diperhatikan, proses tetap bisa lanjut
    # info:ringkasan perubahan data
    # gabungan data lama + data baru (None jika ada galat)

    galat = []
    peringatan = []
    info = []
    df = unggahan.copy().reset_index(drop=True) # nomor baris mulai dari 0
    df.columns = df.columns.astype(str).str.strip() # hapus spasi di judul kolom

    # 1. semua kolom wajib harus ada
    kolom_kurang = [kolom for kolom in KOLOM_WAJIB if kolom not in df.columns]
    if kolom_kurang:
        galat.append(f"Kolom tidak ditemukan: {', '.join(kolom_kurang)}. Gunakan template terbaru.")
        return galat, peringatan, info, None

    # simpan nomor baris Excel (baris 1 = judul kolom), lalu buang baris yang seluruhnya kosong
    df = df[KOLOM_WAJIB].copy()
    df["baris_excel"] = df.index + 2
    df = df.dropna(how="all", subset=KOLOM_WAJIB)
    if df.empty:
        galat.append("Sheet 'data' masih kosong.")
        return galat, peringatan, info, None
    df["Kabupaten/Kota"] = df["Kabupaten/Kota"].astype(str).str.strip()

    # 2. selain nama kab/kota, isinya harus angka
    for kolom in KOLOM_WAJIB[1:]:
        angka = pd.to_numeric(df[kolom], errors="coerce")        # teks yang bukan angka menjadi kosong
        bukan_angka = df[kolom].notna() & angka.isna()
        catat_baris(df, bukan_angka, f"Kolom {kolom} berisi nilai bukan angka", galat)
        df[kolom] = angka

    # 3. rentang nilai
    for kolom in TARGET:
        catat_baris(df, df[kolom] < 0, f"Kolom {kolom} bernilai negatif", galat)
    catat_baris(df, df["Nilai_kp"] <= 0, "Kolom Nilai_kp harus lebih dari 0", galat)
    for kolom in ["Nilai_ipm", "P0", "Nilai_tpt"]:
        catat_baris(df, (df[kolom] < 0) | (df[kolom] > 100), f"Kolom {kolom} harus 0–100", galat)
    catat_baris(df, df["Tahun"] % 1 != 0, "Tahun harus bilangan bulat", galat)

    # 4. nama kab/kota harus ada di daftar
    daftar_nama = sorted(data_lama["Kabupaten/Kota"].unique())
    for nama in df["Kabupaten/Kota"].unique():
        if nama not in daftar_nama:
            mirip = difflib.get_close_matches(nama, daftar_nama, n=3) # tampilkan 3 nama yang mirip
            pesan = f"Nama '{nama}' tidak ada di daftar kabupaten/kota."
            if mirip:
                pesan = pesan + f" Mungkin maksudnya: {', '.join(mirip)}."
            galat.append(pesan + " Perbaiki di Excel lalu unggah ulang.")

    # 5. kab/kota dan tahun yang sama tidak boleh muncul dua kali
    dobel = df.duplicated(subset=["Kabupaten/Kota", "Tahun"], keep=False)
    catat_baris(df, dobel, "Kabupaten/kota dan tahun yang sama muncul lebih dari sekali", galat)

    if galat:
        return galat, peringatan, info, None

    # 6. baris yang memiliki sel kosong tidak digunakan
    ada_kosong = df[KOLOM_WAJIB].isna().any(axis=1)
    if ada_kosong.any():
        nama_baris = (df.loc[ada_kosong, "Kabupaten/Kota"] + " " + df.loc[ada_kosong, "Tahun"].astype("Int64").astype(str)).tolist()
        peringatan.append(f"{ada_kosong.sum()} baris memiliki sel kosong dan tidak digunakan: "
                          f"{daftar_singkat(nama_baris, 15)}.")
        df = df[~ada_kosong]
    if df.empty:
        galat.append("Tidak ada baris yang lengkap untuk digunakan.")
        return galat, peringatan, info, None
    df["Tahun"] = df["Tahun"].astype(int)

    # 7. peringatan untuk tahun sebelum data terawal
    tahun_awal = int(data_lama["Tahun"].min())
    tahun_lama = sorted(int(t) for t in df.loc[df["Tahun"] < tahun_awal, "Tahun"].unique())
    if tahun_lama:
        peringatan.append(f"Terdapat data tahun {tahun_lama}, sebelum data terawal ({tahun_awal}). Pastikan cara "
                          "perhitungan indikatornya sama dengan data yang sudah ada, dan perhatikan kabupaten/kota "
                          "hasil pemekaran yang mungkin belum ada pada tahun tersebut.")

    # 8. peringatan untuk nilai yang jauh di atas data sebelumnya (kemungkinan salah konversi satuan)
    for kolom in TARGET + FAKTOR:
        nilai_tertinggi = data_lama[kolom].max()
        terlalu_besar = df[kolom] > 2 * nilai_tertinggi
        if terlalu_besar.any():
            peringatan.append(f"Kolom {kolom}: {terlalu_besar.sum()} nilai lebih dari 2 kali nilai tertinggi data "
                              f"sebelumnya ({nilai_tertinggi}). Periksa konversi satuan atau penjumlahan subkomoditas.")

    # 9. gabungkan dengan data lama
    kunci = ["Kabupaten/Kota", "Tahun"]
    lama = data_lama[KOLOM_WAJIB].set_index(kunci)
    baru = df[KOLOM_WAJIB].set_index(kunci)
    sudah_ada = baru.index.isin(lama.index)
    lama.update(baru[sudah_ada]) # baris lama yang sama diganti, posisinya tetap
    gabungan = pd.concat([lama, baru[~sudah_ada]]).reset_index()  # baris baru ditambahkan di akhir

    info.append(f"{(~sudah_ada).sum()} baris baru ditambahkan.")
    if sudah_ada.any():
        # ditampilkan sebagai peringatan karena data lama akan tertimpa
        peringatan.append(f"{sudah_ada.sum()} baris sudah ada pada data model yang sedang dipakai "
                          f"(kabupaten/kota dan tahun yang sama) dan akan menggantikan data lama. "
                          f"Pastikan data ini memang data perbaikan.")
    jumlah_per_tahun = gabungan["Tahun"].value_counts().sort_index()
    teks_tahun = "Jumlah baris per tahun setelah digabung:\n"
    for tahun, jumlah in jumlah_per_tahun.items():
        teks_tahun = teks_tahun + f"- {tahun}: {jumlah} baris\n"
    teks_tahun = teks_tahun + f"\n**Total: {len(gabungan):,} baris**".replace(",", ".")
    info.append(teks_tahun)
    return galat, peringatan, info, gabungan