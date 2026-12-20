import numpy as np
import pandas as pd
import shap
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, silhouette_score
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from sklearn.preprocessing import StandardScaler

# Pengaturan 
FAKTOR = ["Nilai_kp", "Nilai_ipm", "P0", "Nilai_tpt"] # 4 faktor sosial ekonomi
FITUR = FAKTOR + ["Tahun"]  # prediktor RF dan RLB
TARGET = ["Total_Buah", "Total_Sayur", "Total_Ikan", "Total_Daging",
          "Total_Telur", "Total_Padi", "Total_Umbi", "Total_Kacang",
          "Total_Minyak", "Total_Kelapa", "Total_Bumbupadat", "Total_Bumbucair"]
JUMLAH_CLUSTER = 3 # jumlah cluster tetap 3


def hitung_metrik(y_asli, y_prediksi):
    # sama dengan hitung_metrik di notebook Random Forest
    mse = mean_squared_error(y_asli, y_prediksi)
    return {"MSE": mse,
            "RMSE": np.sqrt(mse),
            "MAE": mean_absolute_error(y_asli, y_prediksi),
            "R2": r2_score(y_asli, y_prediksi)}

# 1. CLUSTERING
def latih_clustering(data, cluster_lama=None):
    # data         : data panel (Kabupaten/Kota, Tahun, 4 faktor, 12 target)
    # cluster_lama : nomor cluster lama setiap kab/kota (boleh None). Dipakai agar nomor cluster baru sama dengan nomor cluster lama.

    # 1. rata-rata 4 faktor setiap kab/kota dari seluruh tahun
    rata2_wilayah = data.groupby("Kabupaten/Kota")[FAKTOR].mean()

    # 2. standardisasi Z-score
    scaler = StandardScaler()
    zscore = pd.DataFrame(scaler.fit_transform(rata2_wilayah), columns=FAKTOR, index=rata2_wilayah.index)

    # 3. Silhouette dan SSE untuk k = 2 sampai 8 (hanya sebagai informasi)
    hasil_k = []
    for k in range(2, 9):
        km = KMeans(n_clusters=k, random_state=42, n_init=50)
        label_k = km.fit_predict(zscore)
        hasil_k.append({"k": k,
                        "Silhouette": silhouette_score(zscore, label_k),
                        "SSE": km.inertia_})
    tabel_silhouette = pd.DataFrame(hasil_k)

    # 4. K-Means final dengan k = 3
    kmeans = KMeans(n_clusters=JUMLAH_CLUSTER, random_state=42, n_init=50)
    kmeans.fit(zscore)

    # 5. samakan nomor cluster dengan nomor lama
    if cluster_lama is not None:
        kmeans = samakan_nomor_cluster(kmeans, zscore, rata2_wilayah.index, cluster_lama)

    label = pd.Series(kmeans.labels_, index=rata2_wilayah.index)    # nomor cluster setiap kab/kota
    return scaler, kmeans, label, tabel_silhouette


def samakan_nomor_cluster(kmeans, zscore, nama_wilayah, cluster_lama):
    #K-Means memberi nomor cluster secara acak. Fungsi ini mengurutkan ulang nomornya
    # agar sama dengan nomor lama, misalnya Cluster 2 tetap kelompok kepadatan rendah.

    label_baru = pd.Series(kmeans.labels_, index=nama_wilayah)
    label_lama = cluster_lama.reindex(nama_wilayah) # kab/kota baru akan bernilai kosong

    # tabel silang: baris = cluster baru, kolom = cluster lama, isi = jumlah kab/kota
    tabel = pd.crosstab(label_baru, label_lama)
    # setiap cluster baru dipasangkan dengan cluster lama yang anggotanya paling banyak sama
    pasangan = tabel.idxmax(axis=1)                               # nomor baru -> nomor lama

    # jika dua cluster baru menunjuk cluster lama yang sama, nomor tidak diubah
    if pasangan.nunique() < JUMLAH_CLUSTER:
        return kmeans

    # cari cluster baru untuk nomor lama 0, 1, dan 2
    urutan = []
    for nomor_lama in range(JUMLAH_CLUSTER):
        nomor_baru = pasangan[pasangan == nomor_lama].index[0]
        urutan.append(nomor_baru)

    # latih ulang K-Means dengan titik pusat yang sudah diurutkan.
    # Hasil pengelompokannya sama, hanya nomornya yang mengikuti nomor lama.
    pusat_urut = kmeans.cluster_centers_[urutan]
    kmeans_urut = KMeans(n_clusters=JUMLAH_CLUSTER, init=pusat_urut, n_init=1)
    kmeans_urut.fit(zscore)
    return kmeans_urut


def nama_cluster(rata2_wilayah):
    # Nama kelompok dibuat dari statistik deskriptif:
    # median kepadatan dan P0 setiap cluster diurutkan, lalu diberi label Rendah/Sedang/Tinggi.
    # rata2_wilayah: rata-rata 4 faktor per kab/kota + kolom cluster

    median = rata2_wilayah.groupby("cluster")[FAKTOR].median()
    tingkat = {1: "Rendah", 2: "Sedang", 3: "Tinggi"} # peringkat 1 = median terkecil
    peringkat_kp = median["Nilai_kp"].rank()
    peringkat_p0 = median["P0"].rank()

    nama = {}
    for c in median.index:
        nama[c] = f"Kepadatan {tingkat[int(peringkat_kp[c])]}, Kemiskinan {tingkat[int(peringkat_p0[c])]}"
    return nama

# 2. PREDIKSI (Random Forest dan Regresi Linear Berganda per cluster)
def latih_prediksi(data, progres=None):
    """
    data    : data panel yang sudah memiliki kolom cluster
    progres : fungsi untuk menampilkan kemajuan di aplikasi (boleh None)
    """
    model_terpilih = {} # {(cluster, target): model RF fold terbaik}
    hasil_per_fold = [] # R2, RMSE, MAE setiap fold
    hasil_data_uji = [] # R2, RMSE, MAE model terpilih pada data uji
    pembagian = [] # jumlah kab/kota latih dan uji
    daftar_cluster = sorted(data["cluster"].unique())
    jumlah_langkah = len(daftar_cluster) * len(TARGET)
    langkah = 0

    for cluster in daftar_cluster:
        data_per_cluster = data[data["cluster"] == cluster].reset_index(drop=True)

        # split 80:20 berdasarkan kab/kota
        pemisah = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
        idx_latih_semua, idx_uji_akhir = next(pemisah.split(data_per_cluster,
                                                            groups=data_per_cluster["Kabupaten/Kota"]))
        data_latih = data_per_cluster.iloc[idx_latih_semua].reset_index(drop=True)
        data_uji = data_per_cluster.iloc[idx_uji_akhir].reset_index(drop=True)
        pembagian.append({"cluster": cluster,
                          "kab_latih": data_latih["Kabupaten/Kota"].nunique(),
                          "baris_latih": len(data_latih),
                          "kab_uji": data_uji["Kabupaten/Kota"].nunique(),
                          "baris_uji": len(data_uji)})

        # bagi data latih menjadi 5 fold berdasarkan kab/kota
        x = data_latih[FITUR]
        x_uji_akhir = data_uji[FITUR]
        group_split = list(GroupKFold(n_splits=5).split(x, groups=data_latih["Kabupaten/Kota"]))

        for target in TARGET:
            y = data_latih[target]
            y_uji_akhir = data_uji[target]
            terbaik = {"RF": {"R2": -np.inf}, "RLB": {"R2": -np.inf}} # fold terbaik setiap model

            for nomor, (idx_latih, idx_val) in enumerate(group_split, start=1):
                x_latih = x.iloc[idx_latih]
                y_latih = y.iloc[idx_latih]
                x_val = x.iloc[idx_val]
                y_val = y.iloc[idx_val]

                rf = RandomForestRegressor(n_estimators=500, max_features="sqrt",
                                           min_samples_leaf=4, random_state=42, n_jobs=-1)
                rf.fit(x_latih, y_latih)
                rlb = LinearRegression()
                rlb.fit(x_latih, y_latih)

                for nama_model, model in [("RF", rf), ("RLB", rlb)]:
                    metrik = hitung_metrik(y_val, model.predict(x_val))
                    baris = {"cluster": cluster, "target": target, "fold": nomor,
                             "model": nama_model, "n_uji": len(idx_val)}
                    baris.update(metrik) # tambahkan MSE, RMSE, MAE, R2
                    hasil_per_fold.append(baris)

                    # simpan jika R2 fold ini paling tinggi sejauh ini
                    if metrik["R2"] > terbaik[nama_model]["R2"]:
                        terbaik[nama_model] = {"R2": metrik["R2"], "fold": nomor, "model": model}

            # uji model fold terbaik satu kali dengan data uji
            for nama_model in ["RF", "RLB"]:
                pilihan = terbaik[nama_model]
                metrik = hitung_metrik(y_uji_akhir, pilihan["model"].predict(x_uji_akhir))
                baris = {"cluster": cluster, "target": target, "model": nama_model,
                         "fold_terpilih": pilihan["fold"], "R2_fold_terpilih": pilihan["R2"],
                         "n_uji": len(data_uji)}
                baris.update(metrik)
                hasil_data_uji.append(baris)
            model_terpilih[(cluster, target)] = terbaik["RF"]["model"]

            # laporkan kemajuan ke aplikasi
            langkah = langkah + 1
            if progres is not None:
                progres(f"Melatih model: Cluster {cluster} – {target}", 0.4 * langkah / jumlah_langkah)

    return (model_terpilih, pd.DataFrame(hasil_data_uji),
            pd.DataFrame(hasil_per_fold), pd.DataFrame(pembagian))


# 3. SHAP GLOBAL
def hitung_shap_global(data, model_terpilih, progres=None):
    # sama dengan shap_interpretasi.ipynb: TreeExplainer pada seluruh baris setiap cluster
    hasil_shap = []
    langkah = 0
    for (cluster, target), model in model_terpilih.items():
        x = data[data["cluster"] == cluster].reset_index(drop=True)[FITUR]
        nilai_shap = shap.TreeExplainer(model)(x)
        rata2_shap = nilai_shap.abs.mean(0).values # rata-rata nilai mutlak SHAP setiap fitur
        shap_persen = rata2_shap / rata2_shap.sum() * 100 # dalam bentuk persen
        for i in range(len(FITUR)):
            hasil_shap.append({"cluster": cluster, "target": target, "fitur": FITUR[i],
                               "nilai_rata2_shap": rata2_shap[i], "shap_persen": shap_persen[i]})

        # laporkan kemajuan ke aplikasi (bagian SHAP = 40% sampai 100%)
        langkah = langkah + 1
        if progres is not None:
            progres(f"Menghitung SHAP: Cluster {cluster} – {target}", 0.4 + 0.6 * langkah / len(model_terpilih))
    return pd.DataFrame(hasil_shap)

# 4. SELURUH ALUR
def latih_semua(data, cluster_lama=None, progres=None):
    #data: data panel (Kabupaten/Kota, Tahun, 12 target, 4 faktor)
    #cluster_lama: nomor cluster lama setiap kab/kota (boleh None)
    # Hasil: kamus berisi semua model dan tabel yang dipakai aplikasi

    # baris yang memiliki sel kosong tidak digunakan (sama dengan preprocessing laporan)
    data = data.dropna(subset=["Kabupaten/Kota", "Tahun"] + FAKTOR + TARGET).reset_index(drop=True)

    # 1. clustering dan nama cluster
    scaler, kmeans, label, tabel_silhouette = latih_clustering(data, cluster_lama)
    rata2_wilayah = data.groupby("Kabupaten/Kota")[FAKTOR].mean()
    rata2_wilayah["cluster"] = label
    nama = nama_cluster(rata2_wilayah)

    # 2. tempelkan cluster ke data panel
    data_panel = data.copy()
    data_panel["cluster"] = data_panel["Kabupaten/Kota"].map(label)
    data_panel["nama_cluster"] = data_panel["cluster"].map(nama)

    # 3. prediksi dan SHAP
    model_terpilih, tabel_uji, tabel_fold, tabel_pembagian = latih_prediksi(data_panel, progres)
    metrik = tabel_uji[["cluster", "target", "model", "RMSE", "R2", "MSE", "MAE"]]
    shap_global = hitung_shap_global(data_panel, model_terpilih, progres)

    return {"scaler": scaler, "kmeans": kmeans, "model_rf": model_terpilih,
            "data_panel": data_panel, "nama_cluster": nama, "silhouette": tabel_silhouette,
            "metrik": metrik, "hasil_uji": tabel_uji, "per_fold": tabel_fold,
            "pembagian": tabel_pembagian, "shap_global": shap_global}