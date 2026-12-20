import pandas as pd
import matplotlib.pyplot as plt


def statistik_deskriptif(df, kolom_target):
    # hitung rata-rata, median, min, max, dan lainnya dari semua tahun

    statistik = df[kolom_target].describe()

    hasil = pd.DataFrame({
        "Count": [statistik["count"]],
        "Mean": [statistik["mean"]],
        "Median": [statistik["50%"]],
        "Std": [statistik["std"]],
        "Min": [statistik["min"]],
        "Q1": [statistik["25%"]],
        "Q3": [statistik["75%"]],
        "Max": [statistik["max"]]
    })

    return hasil


def statistik_deskriptif_per_tahun(df, kolom_target):
    # sama seperti statistik_deskriptif, tapi dipisah per tahun

    statistik = (
        df.groupby("Tahun")[kolom_target]
        .describe()
    )

    hasil = statistik.rename(columns={
        "count": "Count",
        "mean": "Mean",
        "std": "Std",
        "min": "Min",
        "25%": "Q1",
        "50%": "Median",
        "75%": "Q3",
        "max": "Max"
    })

    return hasil[
        ["Count", "Mean", "Median", "Std", "Min", "Q1", "Q3", "Max"]
    ]


def buat_tabel_statistik_keseluruhan(data_pangan):
    # statistik semua kelompok pangan 2022-2025 dalam satu tabel
    # isi data_pangan: {"Buah": {"df": dataframe, "kolom": "total_buah"}, ...}

    hasil = []

    for nama, info in data_pangan.items():

        df = info["df"]
        kolom = info["kolom"]

        statistik = df[kolom].describe()

        hasil.append({
            "Kelompok Pangan": nama,
            "Count": statistik["count"],
            "Mean": statistik["mean"],
            "Median": statistik["50%"],
            "Std": statistik["std"],
            "Min": statistik["min"],
            "Q1": statistik["25%"],
            "Q3": statistik["75%"],
            "Max": statistik["max"]
        })

    return pd.DataFrame(hasil)


def buat_tabel_statistik_per_tahun(data_pangan):
    # statistik semua kelompok pangan dalam satu tabel, dipisah per tahun

    hasil = []

    for nama, info in data_pangan.items():

        df = info["df"]
        kolom = info["kolom"]

        statistik = (
            df.groupby("Tahun")[kolom]
            .describe()
        )

        for tahun, nilai in statistik.iterrows():

            hasil.append({
                "Kelompok Pangan": nama,
                "Tahun": tahun,
                "Count": nilai["count"],
                "Mean": nilai["mean"],
                "Median": nilai["50%"],
                "Std": nilai["std"],
                "Min": nilai["min"],
                "Q1": nilai["25%"],
                "Q3": nilai["75%"],
                "Max": nilai["max"]
            })

    return pd.DataFrame(hasil)


def plot_histogram(df, kolom_target, nama_kelompok, bins=30):
    # histogram untuk satu kelompok pangan
    plt.figure(figsize=(8, 5))

    plt.hist(
        df[kolom_target].dropna(),
        bins=bins
    )

    plt.title(f"Distribusi Konsumsi {nama_kelompok}")
    plt.xlabel("Nilai konsumsi")
    plt.ylabel("Frekuensi")
    plt.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    plt.show()


def plot_boxplot(df, kolom_target, nama_kelompok):
    # boxplot untuk satu kelompok pangan
    plt.figure(figsize=(7, 4))

    plt.boxplot(
        df[kolom_target].dropna(),
        vert=False
    )

    plt.title(f"Boxplot Konsumsi {nama_kelompok}")
    plt.xlabel("Nilai konsumsi")

    plt.tight_layout()
    plt.show()


def plot_histogram_grid(
    data_pangan,
    n_baris=3,
    n_kolom=4,
    bins=30
):
    # histogram semua kelompok pangan dalam satu gambar

    fig, axes = plt.subplots(
        n_baris,
        n_kolom,
        figsize=(16, 11)
    )

    axes = axes.flatten()

    for i, (nama, info) in enumerate(data_pangan.items()):

        df = info["df"]
        kolom = info["kolom"]

        axes[i].hist(
            df[kolom].dropna(),
            bins=bins
        )

        axes[i].set_title(
            f"Distribusi {nama}"
        )
        axes[i].set_xlabel("Nilai konsumsi")
        axes[i].set_ylabel("Frekuensi")
        axes[i].grid(
            axis="y",
            alpha=0.3
        )

    for i in range(len(data_pangan), len(axes)):
        fig.delaxes(axes[i])

    fig.suptitle(
        "Distribusi Konsumsi 12 Kelompok Pangan",
        fontsize=14
    )

    plt.tight_layout()
    plt.show()


def plot_boxplot_grid(
    data_pangan,
    n_baris=3,
    n_kolom=4
):
    # boxplot semua kelompok pangan dalam satu gambar

    fig, axes = plt.subplots(
        n_baris,
        n_kolom,
        figsize=(16, 11)
    )

    axes = axes.flatten()

    for i, (nama, info) in enumerate(data_pangan.items()):

        df = info["df"]
        kolom = info["kolom"]

        axes[i].boxplot(
            df[kolom].dropna(),
            vert=False
        )

        axes[i].set_title(
            f"Boxplot {nama}"
        )
        axes[i].set_xlabel("Nilai konsumsi")
        axes[i].grid(
            axis="x",
            alpha=0.3
        )

    for i in range(len(data_pangan), len(axes)):
        fig.delaxes(axes[i])

    fig.suptitle(
        "Sebaran Konsumsi 12 Kelompok Pangan",
        fontsize=14
    )

    plt.tight_layout()
    plt.show()


def hitung_outlier_iqr(df, kolom_target):
    # cari outlier pakai IQR untuk satu kelompok pangan
    data = df[kolom_target].dropna()

    q1 = data.quantile(0.25)
    q3 = data.quantile(0.75)

    iqr = q3 - q1

    batas_bawah = q1 - 1.5 * iqr
    batas_atas = q3 + 1.5 * iqr

    outlier = df[
        (df[kolom_target] < batas_bawah) |
        (df[kolom_target] > batas_atas)
    ].copy()

    return {
        "Q1": q1,
        "Q3": q3,
        "IQR": iqr,
        "Batas Bawah": batas_bawah,
        "Batas Atas": batas_atas,
        "Jumlah Outlier": len(outlier),
        "Persentase Outlier": len(outlier) / len(data) * 100,
        "Data Outlier": outlier
    }


def buat_tabel_outlier_iqr(data_pangan):
    # jumlah outlier semua kelompok pangan dalam satu tabel
    hasil = []

    for nama, info in data_pangan.items():

        df = info["df"]
        kolom = info["kolom"]

        data = df[kolom].dropna()

        q1 = data.quantile(0.25)
        q3 = data.quantile(0.75)
        iqr = q3 - q1

        batas_bawah = q1 - 1.5 * iqr
        batas_atas = q3 + 1.5 * iqr

        outlier = (
            (data < batas_bawah) |
            (data > batas_atas)
        )

        jumlah_outlier = outlier.sum()

        hasil.append({
            "Kelompok Pangan": nama,
            "Q1": q1,
            "Q3": q3,
            "IQR": iqr,
            "Batas Bawah": batas_bawah,
            "Batas Atas": batas_atas,
            "Jumlah Outlier": jumlah_outlier,
            "Persentase Outlier": jumlah_outlier / len(data) * 100
        })

    return pd.DataFrame(hasil)


def buat_tabel_outlier_iqr_per_tahun(data_pangan):
    # jumlah outlier semua kelompok pangan, dipisah per tahun
    hasil = []

    for nama, info in data_pangan.items():

        df = info["df"]
        kolom = info["kolom"]

        for tahun, data_tahun in df.groupby("Tahun"):

            data = data_tahun[kolom].dropna()

            q1 = data.quantile(0.25)
            q3 = data.quantile(0.75)
            iqr = q3 - q1

            batas_bawah = q1 - 1.5 * iqr
            batas_atas = q3 + 1.5 * iqr

            outlier = (
                (data < batas_bawah) |
                (data > batas_atas)
            )

            jumlah_outlier = outlier.sum()

            hasil.append({
                "Kelompok Pangan": nama,
                "Tahun": tahun,
                "Q1": q1,
                "Q3": q3,
                "IQR": iqr,
                "Batas Bawah": batas_bawah,
                "Batas Atas": batas_atas,
                "Jumlah Outlier": jumlah_outlier,
                "Persentase Outlier": (
                    jumlah_outlier / len(data) * 100
                )
            })

    return pd.DataFrame(hasil)


def plot_boxplot_wilayah(
    df,
    kolom_target,
    nama_kelompok,
    kolom_wilayah="Wilayah"
):
    # boxplot konsumsi per wilayah/pulau
    wilayah = df[kolom_wilayah].dropna().unique()

    data_boxplot = [
        df.loc[df[kolom_wilayah] == w, kolom_target].dropna()
        for w in wilayah
    ]

    plt.figure(figsize=(10, 6))

    plt.boxplot(
        data_boxplot,
        tick_labels=wilayah
    )

    plt.title(
        f"Sebaran Konsumsi {nama_kelompok} Berdasarkan Wilayah"
    )
    plt.xlabel("Wilayah")
    plt.ylabel("Nilai konsumsi")
    plt.xticks(rotation=30)

    plt.tight_layout()
    plt.show()


def buat_tabel_statistik_distribusi(data_pangan):
    # lihat bentuk sebaran data tiap kelompok pangan (skewness dan kurtosis)

    hasil = []

    for nama, info in data_pangan.items():

        df = info["df"]
        kolom = info["kolom"]

        data = df[kolom].dropna()

        hasil.append({
            "Kelompok Pangan": nama,
            "Count": data.count(),
            "Mean": data.mean(),
            "Median": data.median(),
            "Std": data.std(),
            "Skewness": data.skew(),
            "Kurtosis": data.kurtosis(),
            "Min": data.min(),
            "Max": data.max()
        })

    return pd.DataFrame(hasil)


def identifikasi_kandidat_skew_kurt(
    tabel_statistik,
    batas_skewness=3,
    batas_kurtosis=10
):
    # ambil kelompok pangan yang skewness atau kurtosisnya lewat batas
    # ini cuma untuk tahu mana yang perlu dicek lagi, belum tentu datanya salah

    kandidat = tabel_statistik[
        (tabel_statistik["Skewness"] > batas_skewness) |
        (tabel_statistik["Kurtosis"] > batas_kurtosis)
    ].copy()

    return kandidat


def buat_tabel_near_zero(
    data_pangan,
    ambang=0.05
):
    # hitung berapa banyak data yang nilainya hampir nol (di bawah ambang)

    hasil = []

    for nama, info in data_pangan.items():

        df = info["df"]
        kolom = info["kolom"]

        data = df[kolom].dropna()

        jumlah_near_zero = (data < ambang).sum()

        persentase_near_zero = (
            jumlah_near_zero / len(data) * 100
        )

        hasil.append({
            "Kelompok Pangan": nama,
            "Ambang Near-Zero": ambang,
            "Jumlah Near-Zero": jumlah_near_zero,
            "Persentase Near-Zero": persentase_near_zero
        })

    return pd.DataFrame(hasil)


def plot_near_zero(
    tabel_near_zero,
    ambang=0.05
):
    # grafik batang persentase data yang hampir nol

    plt.figure(figsize=(12, 6))

    plt.bar(
        tabel_near_zero["Kelompok Pangan"],
        tabel_near_zero["Persentase Near-Zero"]
    )

    plt.title(
        f"Proporsi Nilai Konsumsi Mendekati Nol (< {ambang})"
    )
    plt.xlabel("Kelompok pangan")
    plt.ylabel("Persentase observasi (%)")

    plt.xticks(rotation=45)
    plt.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    plt.show()


def plot_boxplot_gabungan(data_pangan):
    # boxplot semua kelompok pangan dijadikan satu
    # untuk membandingkan besar konsumsinya, bukan untuk mencari outlier

    nama_kelompok = []
    data_boxplot = []

    for nama, info in data_pangan.items():

        df = info["df"]
        kolom = info["kolom"]

        nama_kelompok.append(nama)
        data_boxplot.append(
            df[kolom].dropna()
        )

    plt.figure(figsize=(14, 7))

    plt.boxplot(
        data_boxplot,
        tick_labels=nama_kelompok
    )

    plt.title(
        "Perbandingan Rentang dan Skala Konsumsi "
        "12 Kelompok Pangan"
    )
    plt.xlabel("Kelompok pangan")
    plt.ylabel("Nilai konsumsi")

    plt.xticks(rotation=45)

    plt.tight_layout()
    plt.show()


def buat_tabel_tren_tahunan(data_pangan):
    # rata-rata konsumsi semua kabupaten/kota di tiap tahun

    hasil = []

    for nama, info in data_pangan.items():

        df = info["df"]
        kolom = info["kolom"]

        rata_tahun = (
            df.groupby("Tahun")[kolom]
            .mean()
            .reset_index()
        )

        for _, row in rata_tahun.iterrows():

            hasil.append({
                "Kelompok Pangan": nama,
                "Tahun": row["Tahun"],
                "Rata-rata Konsumsi": row[kolom]
            })

    return pd.DataFrame(hasil)


def plot_tren_tahunan(
    data_pangan,
    n_baris=3,
    n_kolom=4
):
    # grafik garis rata-rata konsumsi tiap tahun, satu kotak untuk satu kelompok pangan

    fig, axes = plt.subplots(
        n_baris,
        n_kolom,
        figsize=(16, 11)
    )

    axes = axes.flatten()

    for i, (nama, info) in enumerate(data_pangan.items()):

        df = info["df"]
        kolom = info["kolom"]

        tren = (
            df.groupby("Tahun")[kolom]
            .mean()
            .reset_index()
            .sort_values("Tahun")
        )

        axes[i].plot(
            tren["Tahun"],
            tren[kolom],
            marker="o"
        )

        axes[i].set_title(nama)
        axes[i].set_xlabel("Tahun")
        axes[i].set_ylabel("Rata-rata konsumsi")
        axes[i].set_xticks(sorted(df["Tahun"].unique()))
        axes[i].grid(alpha=0.3)

    # kalau ada kotak grafik yang tidak terpakai, hapus
    for i in range(len(data_pangan), len(axes)):
        fig.delaxes(axes[i])

    fig.suptitle(
        "Tren Tahunan Rata-rata Konsumsi 12 Kelompok Pangan",
        fontsize=14
    )

    plt.tight_layout()
    plt.show()