import shutil
from datetime import datetime
from pathlib import Path

import joblib
import pandas as pd

FOLDER_APP = Path(__file__).parent
FOLDER_MODEL = FOLDER_APP / "model"
FOLDER_HASIL = FOLDER_APP / "hasil"
FILE_INFO = FOLDER_HASIL / "info_model.xlsx"

# salinan model utama (tidak pernah ditimpa)
FOLDER_MODEL_DEFAULT = FOLDER_APP / "model_default"
FOLDER_HASIL_DEFAULT = FOLDER_APP / "hasil_default"

# keterangan model hasil penelitian skripsi (dipakai jika model belum pernah diperbarui)
INFO_MODEL_PENELITIAN = {
    "tanggal_diperbarui": "13-11-2026 23:29",
    "tahun_awal": 2022,
    "tahun_akhir": 2025,
    "jumlah_baris": 2053,
    "jumlah_kabkota": 514,
    "sumber": "Model hasil penelitian skripsi",
}

def simpan_hasil(hasil):
    """
    hasil : kamus dari pelatihan.latih_semua()
    Mengembalikan daftar file yang disimpan.
    """
    file_tersimpan = []

    # 1. model clustering (compress=3 agar ukuran file lebih kecil)
    joblib.dump(hasil["scaler"], FOLDER_MODEL / "scaler_clustering.joblib", compress=3)
    joblib.dump(hasil["kmeans"], FOLDER_MODEL / "model_clustering.joblib", compress=3)
    file_tersimpan.append(FOLDER_MODEL / "scaler_clustering.joblib")
    file_tersimpan.append(FOLDER_MODEL / "model_clustering.joblib")

    # 2. 36 model Random Forest
    for (cluster, target), model in hasil["model_rf"].items():
        alamat = FOLDER_MODEL / f"rf_cluster{cluster}_{target}.joblib"
        joblib.dump(model, alamat, compress=3)
        file_tersimpan.append(alamat)

    # 3. tabel yang dibaca halaman aplikasi
    hasil["data_panel"].to_excel(FOLDER_HASIL / "data_panel_cluster.xlsx", index=False)
    hasil["metrik"].to_excel(FOLDER_HASIL / "metrik_per_cluster.xlsx", index=False)
    with pd.ExcelWriter(FOLDER_HASIL / "hasil_shap.xlsx") as f:
        hasil["shap_global"].to_excel(f, sheet_name="shap_global", index=False)
    file_tersimpan.append(FOLDER_HASIL / "data_panel_cluster.xlsx")
    file_tersimpan.append(FOLDER_HASIL / "metrik_per_cluster.xlsx")
    file_tersimpan.append(FOLDER_HASIL / "hasil_shap.xlsx")

    # 4. keterangan versi model
    data = hasil["data_panel"]
    info = pd.DataFrame([{
        "tanggal_diperbarui": datetime.now().strftime("%d-%m-%Y %H:%M"),
        "tahun_awal": int(data["Tahun"].min()),
        "tahun_akhir": int(data["Tahun"].max()),
        "jumlah_baris": len(data),
        "jumlah_kabkota": data["Kabupaten/Kota"].nunique(),
        "sumber": "Hasil pembaruan melalui halaman ini",
    }])
    info.to_excel(FILE_INFO, index=False)
    file_tersimpan.append(FILE_INFO)

    return file_tersimpan

def baca_info_model():
    """Membaca keterangan versi model. Jika belum pernah diperbarui, pakai keterangan model penelitian."""
    if FILE_INFO.exists():
        return pd.read_excel(FILE_INFO).iloc[0]
    return pd.Series(INFO_MODEL_PENELITIAN)

def model_default_dipakai():
    """True jika aplikasi masih memakai model hasil penelitian (belum pernah diperbarui)."""
    return not FILE_INFO.exists()

def kembalikan_model_default():
    """Menyalin kembali model dan tabel hasil penelitian, lalu menghapus keterangan model pembaruan."""
    shutil.copytree(FOLDER_MODEL_DEFAULT, FOLDER_MODEL, dirs_exist_ok=True)
    shutil.copytree(FOLDER_HASIL_DEFAULT, FOLDER_HASIL, dirs_exist_ok=True)
    if FILE_INFO.exists():
        FILE_INFO.unlink()