import pandas as pd
import matplotlib.pyplot as plt
import os



def preprocess_header(df):
    # rapikan judul kolom, karena di file aslinya judul kolom ada di baris ke-2

    df = df.copy()

    # baris ke-2 dijadikan judul kolom
    df.columns = df.iloc[1]

    # buang 3 baris paling atas karena bukan data
    df = df.drop([0, 1, 2])

    # nomor baris diulang dari 0
    df = df.reset_index(drop=True)

    # hapus nama bawaan di judul kolom
    df.columns.name = None

    # kolom pertama dinamai Kabupaten/Kota
    if pd.isna(df.columns[0]):
        df = df.rename(columns={df.columns[0]: "Kabupaten/Kota"})

    return df



def cek_keseragaman_kolom(data_per_tahun):
    # cek apakah nama kolom tiap tahun sama
    # hasilnya: kolom yang ada di semua tahun, dan kolom yang cuma ada di tahun tertentu

    # ambil nama kolom tiap tahun
    kolom_per_tahun = {
        tahun: set(df.columns)
        for tahun, df in data_per_tahun.items()
    }

    # kolom yang ada di semua tahun
    kolom_seragam = set.intersection(*kolom_per_tahun.values())

    # semua kolom yang pernah muncul
    kolom_semua = set.union(*kolom_per_tahun.values())

    # kolom yang tidak ada di semua tahun
    kolom_tidak_seragam_set = kolom_semua - kolom_seragam

    # catat kolom itu adanya di tahun berapa saja
    kolom_tidak_seragam = {}

    for kolom in sorted(kolom_tidak_seragam_set):
        tahun_tersedia = [
            tahun
            for tahun, kolom_set in kolom_per_tahun.items()
            if kolom in kolom_set
        ]

        kolom_tidak_seragam[kolom] = tahun_tersedia

    # tampilkan hasilnya
    print("=== KOLOM SERAGAM ===")

    for kolom in sorted(kolom_seragam):
        print(kolom)

    print(f"\nJumlah kolom seragam: {len(kolom_seragam)}")

    print("\n=== KOLOM TIDAK SERAGAM ===")

    for kolom, tahun in kolom_tidak_seragam.items():
        print(f"{kolom} -> tersedia pada tahun {tahun}")

    print(f"\nJumlah kolom tidak seragam: "
          f"{len(kolom_tidak_seragam)}")

    return kolom_seragam, kolom_tidak_seragam



def rename_kolom(data_per_tahun, mapping):
    # ganti nama kolom lama ke nama baru, contoh: {"BUAH_mangga": "Buah mangga"}

    data_baru = {}

    for tahun, df in data_per_tahun.items():
        df = df.copy()
        df = df.rename(columns=mapping)
        data_baru[tahun] = df

    return data_baru


def hapus_kolom_tidak_seragam(data_per_tahun):
    # buang kolom yang tidak ada di semua tahun

    kolom_per_tahun = {
        tahun: set(df.columns)
        for tahun, df in data_per_tahun.items()
    }

    kolom_seragam = set.intersection(*kolom_per_tahun.values())

    data_baru = {}

    for tahun, df in data_per_tahun.items():

        kolom_dipertahankan = [
            kolom for kolom in df.columns
            if kolom in kolom_seragam
        ]

        data_baru[tahun] = df[kolom_dipertahankan].copy()

    return data_baru


def cek_duplikat(data_per_tahun):
    # hitung baris yang dobel di tiap tahun

    for tahun, df in data_per_tahun.items():

        duplicated = df.duplicated().sum()

        print(f"{tahun}: {duplicated} data duplikat")


def cek_missing(data_per_tahun):
    # hitung jumlah dan persentase data kosong di tiap kolom, per tahun

    for tahun, df in data_per_tahun.items():

        print(f"\n===== Missing Value Tahun {tahun} =====")

        missing_summary = df.isna().sum()
        missing_percentage = (df.isna().sum() / len(df)) * 100

        missing = pd.concat(
            [missing_summary, missing_percentage],
            axis=1,
            keys=["Missing", "Percentage (%)"]
        )

        missing = missing.sort_values(
            by="Missing",
            ascending=False
        )

        print(missing)


def cek_nol_dan_strip(data_per_tahun):
    # hitung berapa banyak isi '-' dan 0 di tiap kolom, per tahun

    for tahun, df in data_per_tahun.items():

        print(f"\n===== Tahun {tahun} =====")

        hasil = []

        for kolom in df.columns:

            jumlah_strip = (df[kolom] == "-").sum()

            jumlah_nol = (
                df[kolom]
                .astype(str)
                .str.strip()
                .isin(["0", "0.0", "0.00", "0.000"])
                .sum()
            )

            hasil.append([
                kolom,
                jumlah_strip,
                jumlah_nol
            ])

        hasil = pd.DataFrame(
            hasil,
            columns=["Kolom", "Jumlah '-'", "Jumlah 0"]
        )

        hasil = hasil[
            (hasil["Jumlah '-'"] > 0) |
            (hasil["Jumlah 0"] > 0)
        ]

        print(
            hasil.sort_values(
                "Jumlah '-'",
                ascending=False
            )
        )


def ubah_strip_ke_nol(data_per_tahun):
    # ganti '-' jadi 0, lalu ubah kolom konsumsi jadi angka
    # jumlah '-' sebelum dan sesudah ditampilkan untuk memastikan sudah terganti semua

    for tahun, df in data_per_tahun.items():

        # semua kolom selain kolom pertama (Kabupaten/Kota)
        kolom_numerik = df.columns[1:]

        # hitung '-' sebelum diganti
        jumlah_strip_sebelum = (
            df[kolom_numerik] == "-"
        ).sum().sum()

        # ganti '-' jadi 0
        df = df.replace("-", 0)

        # ubah isinya jadi angka
        df[kolom_numerik] = df[kolom_numerik].apply(
            pd.to_numeric,
            errors="coerce"
        )

        # hitung '-' setelah diganti, harusnya 0
        jumlah_strip_sesudah = (
            df[kolom_numerik] == "-"
        ).sum().sum()

        # hitung jumlah angka 0 setelah diganti
        jumlah_nol_sesudah = (
            df[kolom_numerik] == 0
        ).sum().sum()

        print(f"\n===== Verifikasi Tahun {tahun} =====")
        print(f"Jumlah '-' sebelum transformasi : {jumlah_strip_sebelum}")
        print(f"Jumlah '-' setelah transformasi  : {jumlah_strip_sesudah}")
        print(f"Jumlah 0 setelah transformasi   : {jumlah_nol_sesudah}")

        data_per_tahun[tahun] = df

    return data_per_tahun


def hitung_total_konsumsi(data_per_tahun, nama_kolom_total):
    # jumlahkan semua jenis pangan di tiap kabupaten/kota jadi satu kolom total
    # nama_kolom_total itu nama kolom hasilnya, contoh: Total_Buah

    for tahun, df in data_per_tahun.items():

        # semua kolom kecuali Kabupaten/Kota
        kolom_konsumsi = [
            kolom for kolom in df.columns
            if kolom != "Kabupaten/Kota"
        ]

        # jumlahkan ke samping
        df[nama_kolom_total] = df[kolom_konsumsi].sum(axis=1)

        data_per_tahun[tahun] = df

    return data_per_tahun


def quality_check(df, nama):
    # cek kondisi data secara keseluruhan

    print("=" * 60)
    print(f"QUALITY CHECK : {nama}")
    print("=" * 60)

    # jumlah baris dan kolom
    print("\n1. Ukuran Dataset")
    print(f"Baris : {df.shape[0]}")
    print(f"Kolom : {df.shape[1]}")

    # info data
    print("\n2. Informasi Dataset")
    df.info()

    # nama kolom
    print("\n3. Nama Kolom")
    print(df.columns.tolist())

    # tipe data
    print("\n4. Tipe Data")
    print(df.dtypes)

    # data yang dobel
    print("\n5. Data Duplikat")
    print(df.duplicated().sum())

    # data yang kosong
    print("\n6. Missing Value")

    missing = pd.DataFrame({
        "Missing": df.isna().sum(),
        "Persentase (%)":
            (df.isna().sum() / len(df) * 100).round(2)
    })

    print(missing)

    # jumlah isi '-'
    print("\n7. Jumlah '-'")
    print((df == "-").sum())

    # statistik data
    print("\n8. Statistik Deskriptif")
    print(df.describe(include="all"))

    # jumlah kabupaten/kota tiap tahun
    if {"Kabupaten/Kota", "Tahun"}.issubset(df.columns):

        print("\n9. Jumlah Kabupaten per Tahun")

        print(
            df.groupby("Tahun")["Kabupaten/Kota"]
            .nunique()
        )

        # tiap kabupaten/kota harusnya muncul 4 kali (2022-2025)
        print("\n10. Frekuensi Kemunculan Kabupaten")

        cek = (
            df.groupby("Kabupaten/Kota")
            .size()
        )

        print(cek.value_counts())

        if (cek != 4).sum() > 0:

            print("\nKabupaten yang tidak muncul 4 kali")
            print(cek[cek != 4])

    # boxplot tiap kolom angka, kecuali tahun
    kolom_numerik = df.select_dtypes(
        include="number"
    ).columns

    for kolom in kolom_numerik:

        if kolom != "Tahun":

            plt.figure(figsize=(6, 2))

            plt.boxplot(
                df[kolom],
                vert=False
            )

            plt.title(kolom)
            plt.show()


def gabung_semua_tahun(folder, nama_kelompok, output_folder):

    tahun = [2022, 2023, 2024, 2025]

    data = []

    for t in tahun:

        file = os.path.join(
            folder,
            f"{nama_kelompok}_{t}_clean.xlsx"
        )

        df = pd.read_excel(file)

        df["Tahun"] = t

        data.append(df)

    hasil = pd.concat(
        data,
        ignore_index=True
    )

    # Kabupaten/Kota dan Tahun ditaruh paling depan
    kolom = ["Kabupaten/Kota", "Tahun"] + [
        col for col in hasil.columns
        if col not in ["Kabupaten/Kota", "Tahun"]
    ]

    hasil = hasil[kolom]

    # buat folder hasil kalau belum ada
    os.makedirs(output_folder, exist_ok=True)

    # nama file hasilnya
    output = os.path.join(
        output_folder,
        f"{nama_kelompok}_clean.xlsx"
    )

    # simpan ke excel
    hasil.to_excel(
        output,
        index=False
    )

    return hasil