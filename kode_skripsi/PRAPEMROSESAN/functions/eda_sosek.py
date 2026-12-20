import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats


# cek tipe data tiap variabel
def cek_tipe_data_sosek(data_sosek):
    # lihat isi kolomnya sudah angka atau belum, datanya tidak diubah

    hasil = []

    for nama, info in data_sosek.items():

        df = info["df"]
        kolom = info["kolom"]

        hasil.append({
            "Variabel": nama,
            "Kolom": kolom,
            "Tipe Data": str(df[kolom].dtype),
            "Numerik": pd.api.types.is_numeric_dtype(
                df[kolom]
            )
        })

    return pd.DataFrame(hasil)


# cari isi yang bukan angka
def identifikasi_non_numerik(
    df,
    kolom_nilai,
    kolom_identitas="Kabupaten/kota"
):
    # tampilkan kabupaten/kota, tahun, dan isi aslinya
    # datanya tidak diubah

    data_numerik = pd.to_numeric(
        df[kolom_nilai],
        errors="coerce"
    )

    kondisi_non_numerik = (
        data_numerik.isna()
        &
        df[kolom_nilai].notna()
    )

    kolom_tampil = [
        kolom_identitas,
        "Tahun",
        kolom_nilai
    ]

    hasil = df.loc[
        kondisi_non_numerik,
        kolom_tampil
    ].copy()

    return hasil


# tabel jumlah isi yang bukan angka di semua variabel
def buat_tabel_non_numerik(data_sosek):

    hasil = []

    for nama, info in data_sosek.items():

        df = info["df"]
        kolom = info["kolom"]

        data_numerik = pd.to_numeric(
            df[kolom],
            errors="coerce"
        )

        jumlah_non_numerik = (
            data_numerik.isna()
            &
            df[kolom].notna()
        ).sum()

        hasil.append({
            "Variabel": nama,
            "Kolom": kolom,
            "Tipe Data": str(df[kolom].dtype),
            "Jumlah Data": len(df),
            "Jumlah Non-Numerik": jumlah_non_numerik,
            "Persentase Non-Numerik (%)":
                jumlah_non_numerik / len(df) * 100
        })

    return pd.DataFrame(hasil)


# cek data yang kosong
def buat_tabel_missing_sosek(data_sosek):

    hasil = []

    for nama, info in data_sosek.items():

        df = info["df"]
        kolom = info["kolom"]

        jumlah_missing = df[kolom].isna().sum()

        hasil.append({
            "Variabel": nama,
            "Jumlah Data": len(df),
            "Jumlah Missing": jumlah_missing,
            "Persentase Missing (%)":
                jumlah_missing / len(df) * 100
        })

    return pd.DataFrame(hasil)


# statistik untuk satu variabel
def statistik_deskriptif(
    df,
    kolom_nilai,
    nama_variabel=None
):
    # kalau kolomnya belum angka, sengaja dibuat error supaya ketahuan datanya bermasalah

    if not pd.api.types.is_numeric_dtype(
        df[kolom_nilai]
    ):
        raise TypeError(
            f"Kolom '{kolom_nilai}' belum bertipe numerik. "
            f"Lakukan pemeriksaan menggunakan "
            f"identifikasi_non_numerik() terlebih dahulu."
        )

    data = df[kolom_nilai].dropna()

    statistik = data.describe()

    hasil = pd.DataFrame({
        "Count": [statistik["count"]],
        "Mean": [statistik["mean"]],
        "Median": [statistik["50%"]],
        "Std": [statistik["std"]],
        "Min": [statistik["min"]],
        "Q1": [statistik["25%"]],
        "Q3": [statistik["75%"]],
        "Max": [statistik["max"]],
        "Skewness": [data.skew()],
        "Kurtosis": [data.kurtosis()]
    })

    if nama_variabel is not None:
        hasil.insert(
            0,
            "Variabel",
            nama_variabel
        )

    return hasil


# statistik semua variabel dalam satu tabel
def buat_tabel_statistik_sosek(data_sosek):

    hasil = []

    for nama, info in data_sosek.items():

        df = info["df"]
        kolom = info["kolom"]

        # kolomnya harus sudah angka
        if not pd.api.types.is_numeric_dtype(
            df[kolom]
        ):
            raise TypeError(
                f"Variabel '{nama}' dengan kolom "
                f"'{kolom}' belum bertipe numerik. "
                f"Periksa menggunakan "
                f"buat_tabel_non_numerik()."
            )

        data = df[kolom].dropna()

        hasil.append({
            "Variabel": nama,
            "Count": data.count(),
            "Mean": data.mean(),
            "Median": data.median(),
            "Std": data.std(),
            "Min": data.min(),
            "Q1": data.quantile(0.25),
            "Q3": data.quantile(0.75),
            "Max": data.max(),
            "Skewness": data.skew(),
            "Kurtosis": data.kurtosis()
        })

    return pd.DataFrame(hasil)


# histogram
def plot_histogram(
    df,
    kolom_nilai,
    nama_variabel,
    bins=30
):
    # satu gambar untuk satu variabel

    if not pd.api.types.is_numeric_dtype(
        df[kolom_nilai]
    ):
        raise TypeError(
            f"Kolom '{kolom_nilai}' belum bertipe numerik."
        )

    data = df[kolom_nilai].dropna()

    plt.figure(figsize=(7, 5))

    plt.hist(
        data,
        bins=bins
    )

    plt.title(
        f"Distribusi {nama_variabel}"
    )

    plt.xlabel(
        nama_variabel
    )

    plt.ylabel(
        "Frekuensi"
    )

    plt.grid(
        axis="y",
        alpha=0.3
    )

    plt.tight_layout()
    plt.show()


# histogram semua variabel dalam satu gambar
def plot_histogram_grid(
    data_sosek,
    n_baris=2,
    n_kolom=2,
    bins=30
):

    fig, axes = plt.subplots(
        n_baris,
        n_kolom,
        figsize=(12, 8)
    )

    axes = axes.flatten()

    for i, (nama, info) in enumerate(
        data_sosek.items()
    ):

        df = info["df"]
        kolom = info["kolom"]

        if not pd.api.types.is_numeric_dtype(
            df[kolom]
        ):
            axes[i].set_title(
                f"{nama} - Data belum numerik"
            )
            axes[i].text(
                0.5,
                0.5,
                "Periksa data",
                ha="center",
                va="center"
            )
            axes[i].set_axis_off()
            continue

        data = df[kolom].dropna()

        axes[i].hist(
            data,
            bins=bins
        )

        axes[i].set_title(
            f"Distribusi {nama}"
        )

        axes[i].set_xlabel(
            nama
        )

        axes[i].set_ylabel(
            "Frekuensi"
        )

        axes[i].grid(
            axis="y",
            alpha=0.3
        )

    for i in range(
        len(data_sosek),
        len(axes)
    ):
        fig.delaxes(axes[i])

    fig.suptitle(
        "Distribusi Variabel Sosial Ekonomi",
        fontsize=14
    )

    plt.tight_layout()
    plt.show()


# boxplot semua variabel dalam satu gambar
def plot_boxplot_grid(
    data_sosek,
    n_baris=2,
    n_kolom=2
):

    fig, axes = plt.subplots(
        n_baris,
        n_kolom,
        figsize=(12, 8)
    )

    axes = axes.flatten()

    for i, (nama, info) in enumerate(
        data_sosek.items()
    ):

        df = info["df"]
        kolom = info["kolom"]

        if not pd.api.types.is_numeric_dtype(
            df[kolom]
        ):
            axes[i].set_title(
                f"{nama} - Data belum numerik"
            )
            axes[i].text(
                0.5,
                0.5,
                "Periksa data",
                ha="center",
                va="center"
            )
            axes[i].set_axis_off()
            continue

        data = df[kolom].dropna()

        axes[i].boxplot(
            data,
            vert=False
        )

        axes[i].set_title(
            f"Boxplot {nama}"
        )

        axes[i].set_xlabel(
            nama
        )

        axes[i].grid(
            axis="x",
            alpha=0.3
        )

    for i in range(
        len(data_sosek),
        len(axes)
    ):
        fig.delaxes(axes[i])

    fig.suptitle(
        "Sebaran Variabel Sosial Ekonomi",
        fontsize=14
    )

    plt.tight_layout()
    plt.show()


# qq plot, untuk lihat datanya normal atau tidak
def plot_qq_grid(
    data_sosek,
    n_baris=2,
    n_kolom=2
):

    fig, axes = plt.subplots(
        n_baris,
        n_kolom,
        figsize=(10, 10)
    )

    axes = axes.flatten()

    for i, (nama, info) in enumerate(
        data_sosek.items()
    ):

        df = info["df"]
        kolom = info["kolom"]

        if not pd.api.types.is_numeric_dtype(
            df[kolom]
        ):
            axes[i].set_title(
                f"{nama} - Data belum numerik"
            )
            axes[i].text(
                0.5,
                0.5,
                "Periksa data",
                ha="center",
                va="center"
            )
            axes[i].set_axis_off()
            continue

        data = df[kolom].dropna()

        stats.probplot(
            data,
            dist="norm",
            plot=axes[i]
        )

        axes[i].set_title(
            f"QQ Plot {nama}"
        )

    for i in range(
        len(data_sosek),
        len(axes)
    ):
        fig.delaxes(axes[i])

    fig.suptitle(
        "QQ Plot Variabel Sosial Ekonomi",
        fontsize=14
    )

    plt.tight_layout()
    plt.show()


# hitung jumlah outlier pakai IQR
def buat_tabel_outlier_sosek(
    data_sosek
):

    hasil = []

    for nama, info in data_sosek.items():

        df = info["df"]
        kolom = info["kolom"]

        if not pd.api.types.is_numeric_dtype(
            df[kolom]
        ):
            raise TypeError(
                f"Variabel '{nama}' belum bertipe numerik."
            )

        data = df[kolom].dropna()

        q1 = data.quantile(0.25)
        q3 = data.quantile(0.75)

        iqr = q3 - q1

        batas_bawah = q1 - 1.5 * iqr
        batas_atas = q3 + 1.5 * iqr

        outlier = (
            (data < batas_bawah)
            |
            (data > batas_atas)
        )

        jumlah_outlier = outlier.sum()

        hasil.append({
            "Variabel": nama,
            "Q1": q1,
            "Q3": q3,
            "IQR": iqr,
            "Batas Bawah": batas_bawah,
            "Batas Atas": batas_atas,
            "Jumlah Outlier": jumlah_outlier,
            "Persentase Outlier (%)":
                jumlah_outlier / len(data) * 100
        })

    return pd.DataFrame(hasil)


# tampilkan data yang termasuk outlier
def cari_outlier(
    df,
    kolom_nilai
):

    if not pd.api.types.is_numeric_dtype(
        df[kolom_nilai]
    ):
        raise TypeError(
            f"Kolom '{kolom_nilai}' belum bertipe numerik."
        )

    data = df[kolom_nilai].dropna()

    q1 = data.quantile(0.25)
    q3 = data.quantile(0.75)

    iqr = q3 - q1

    batas_bawah = q1 - 1.5 * iqr
    batas_atas = q3 + 1.5 * iqr

    outlier = df[
        (df[kolom_nilai] < batas_bawah)
        |
        (df[kolom_nilai] > batas_atas)
    ].copy()

    return outlier


# gabungkan semua variabel jadi satu tabel
def gabungkan_data_sosek(
    data_sosek
):
    # digabung berdasarkan kabupaten/kota dan tahun, tipe datanya tidak diubah

    data_gabungan = None

    for nama, info in data_sosek.items():

        df = info["df"]
        kolom = info["kolom"]

        data = df[
            [
                "Kabupaten/kota",
                "Tahun",
                kolom
            ]
        ].copy()

        data = data.rename(
            columns={
                kolom: nama
            }
        )

        if data_gabungan is None:

            data_gabungan = data

        else:

            data_gabungan = data_gabungan.merge(
                data,
                on=[
                    "Kabupaten/kota",
                    "Tahun"
                ],
                how="outer"
            )

    return data_gabungan


# hitung korelasi antar variabel
def hitung_korelasi_sosek(
    data_sosek
):

    data_gabungan = gabungkan_data_sosek(
        data_sosek
    )

    variabel = list(
        data_sosek.keys()
    )

    # korelasi cuma bisa dihitung kalau kolomnya sudah angka
    korelasi = data_gabungan[
        variabel
    ].corr()

    return korelasi


# gambar korelasinya
def plot_korelasi_sosek(
    data_sosek
):

    korelasi = hitung_korelasi_sosek(
        data_sosek
    )

    plt.figure(
        figsize=(8, 6)
    )

    plt.imshow(
        korelasi,
        cmap="coolwarm",
        vmin=-1,
        vmax=1
    )

    plt.colorbar(
        label="Koefisien Korelasi"
    )

    plt.xticks(
        range(len(korelasi.columns)),
        korelasi.columns,
        rotation=45,
        ha="right"
    )

    plt.yticks(
        range(len(korelasi.index)),
        korelasi.index
    )

    for i in range(
        len(korelasi)
    ):

        for j in range(
            len(korelasi.columns)
        ):

            plt.text(
                j,
                i,
                f"{korelasi.iloc[i, j]:.2f}",
                ha="center",
                va="center"
            )

    plt.title(
        "Korelasi Antar Variabel Sosial Ekonomi"
    )

    plt.tight_layout()
    plt.show()

    return korelasi