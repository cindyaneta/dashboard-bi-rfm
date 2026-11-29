"""
analisis.py
-----------
Tahap Data Preparation (RFM + Z-Score), Modeling (K-Means) dan
Evaluation (Elbow + Silhouette) — mengikuti Slide 7.
 
  R = T_acuan - T_transaksi_terakhir   (hari)
  F = jumlah transaksi valid
  M = jumlah Grand Total transaksi valid
  Z = (X - mean) / std
  WCSS = jumlah kuadrat jarak setiap titik ke centroid cluster-nya
  s(i) = (b - a) / max(a, b)
"""
 
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
 
import config
from database import get_koneksi, query_df
 
KOLOM_RFM = ["recency", "frequency", "monetary"]
KOLOM_Z = ["z_recency", "z_frequency", "z_monetary"]
 
 
# ============================================================
# 1. MODEL RFM
# ============================================================
def hitung_rfm(tanggal_acuan=config.TANGGAL_ACUAN):
    """Menghitung R, F, M per customer HANYA dari transaksi is_valid = 1."""
    sql = """
        SELECT f.customer_key,
               MAX(w.tanggal)      AS transaksi_terakhir,
               COUNT(*)            AS frequency,
               SUM(f.grand_total)  AS monetary
        FROM fact_transaksi f
        JOIN dim_waktu w ON w.waktu_key = f.waktu_key
        WHERE f.is_valid = 1
        GROUP BY f.customer_key
    """
    rfm = query_df(sql)
    terakhir = pd.to_datetime(rfm["transaksi_terakhir"])
    rfm["recency"] = (pd.Timestamp(tanggal_acuan) - terakhir).dt.days
    return rfm[["customer_key"] + KOLOM_RFM]
 
 
# ============================================================
# 2. STANDARDISASI Z-SCORE
# ============================================================
def standardisasi_zscore(rfm):
    """Z = (X - mean) / std. Ditulis manual supaya rumusnya terlihat jelas.
    (Hasilnya sama dengan sklearn StandardScaler, std populasi / ddof=0.)"""
    hasil = rfm.copy()
    for kolom, kolom_z in zip(KOLOM_RFM, KOLOM_Z):
        rata = hasil[kolom].mean()
        std = hasil[kolom].std(ddof=0)
        hasil[kolom_z] = (hasil[kolom] - rata) / std if std > 0 else 0.0
    return hasil
 
 
# ============================================================
# 3. PENENTUAN K: ELBOW (WCSS) + SILHOUETTE
# ============================================================
def evaluasi_k(X, k_min=config.K_MIN, k_max=config.K_MAX):
    """Menjalankan K-Means untuk K = k_min..k_max, mencatat WCSS & Silhouette."""
    baris = []
    for k in range(k_min, k_max + 1):
        model = KMeans(n_clusters=k, n_init=config.N_INIT, random_state=config.RANDOM_STATE)
        label = model.fit_predict(X)
        baris.append({
            "k": k,
            "wcss": float(model.inertia_),            # inertia_ = WCSS
            "silhouette": float(silhouette_score(X, label)),
        })
    return pd.DataFrame(baris)
 
 
def saran_k_elbow(df_eval):
    """Titik siku = titik dengan jarak tegak lurus terjauh dari garis
    yang menghubungkan titik K pertama dan K terakhir pada grafik Elbow."""
    x = df_eval["k"].to_numpy(dtype=float)
    y = df_eval["wcss"].to_numpy(dtype=float)
    # normalisasi supaya skala sumbu x dan y sebanding
    xn = (x - x.min()) / (x.max() - x.min())
    yn = (y - y.min()) / (y.max() - y.min()) if y.max() > y.min() else y * 0
    jarak = np.abs((yn[-1] - yn[0]) * xn - (xn[-1] - xn[0]) * yn
                   + xn[-1] * yn[0] - yn[-1] * xn[0]) / np.hypot(yn[-1] - yn[0], xn[-1] - xn[0])
    return int(x[np.argmax(jarak)])
 
 
def saran_k_silhouette(df_eval):
    return int(df_eval.loc[df_eval["silhouette"].idxmax(), "k"])
 
 
# ============================================================
# 4. K-MEANS FINAL + PROFIL CLUSTER
# ============================================================
def jalankan_kmeans(X, k):
    """K-Means: jarak Euclidean ke centroid, update centroid sampai konvergen."""
    model = KMeans(n_clusters=k, n_init=config.N_INIT, random_state=config.RANDOM_STATE)
    return model.fit_predict(X)
 
 
def urutkan_nomor_cluster(rfm):
    """Nomor cluster dari sklearn acak (0,1,2..). Diurutkan ulang supaya
    Cluster 1 = rata-rata Monetary tertinggi -> mudah dibaca & konsisten."""
    urutan = (rfm.groupby("label_sementara")["monetary"].mean()
              .sort_values(ascending=False).index)
    peta = {lama: baru for baru, lama in enumerate(urutan, start=1)}
    rfm["cluster_id"] = rfm["label_sementara"].map(peta)
    return rfm.drop(columns="label_sementara")
 
 
def saran_label(profil, rata_semua):
    """Label awal otomatis dengan membandingkan rata-rata cluster terhadap
    rata-rata seluruh customer. Admin tetap bisa mengubahnya di dashboard.
    Recency KECIL = baik (baru saja belanja)."""
    r_baik = profil["rata_recency"] < rata_semua["recency"]
    f_baik = profil["rata_frequency"] > rata_semua["frequency"]
    m_baik = profil["rata_monetary"] > rata_semua["monetary"]
 
    if r_baik and f_baik and m_baik:
        return ("Pelanggan Utama",
                "Baru bertransaksi, sering, dan nilai belanja tinggi. Pertahankan dengan layanan prioritas.")
    if r_baik and (f_baik or m_baik):
        return ("Pelanggan Potensial",
                "Masih aktif dengan frekuensi atau nilai yang baik. Dorong agar naik menjadi pelanggan utama.")
    if r_baik:
        return ("Pelanggan Baru / Reguler",
                "Masih aktif tetapi frekuensi dan nilai belanja di bawah rata-rata.")
    if f_baik or m_baik:
        return ("Pelanggan Berisiko",
                "Dulu bernilai, tetapi sudah lama tidak bertransaksi. Perlu diaktifkan kembali.")
    return ("Pelanggan Tidak Aktif",
            "Sudah lama tidak bertransaksi, frekuensi dan nilai belanja rendah.")
 
 
def buat_profil_cluster(rfm):
    profil = (rfm.groupby("cluster_id")
              .agg(jumlah_customer=("customer_key", "count"),
                   rata_recency=("recency", "mean"),
                   rata_frequency=("frequency", "mean"),
                   rata_monetary=("monetary", "mean"))
              .reset_index())
    rata_semua = rfm[KOLOM_RFM].mean()
    label = profil.apply(lambda p: saran_label(p, rata_semua), axis=1)
    profil["label"] = [l[0] for l in label]
    profil["deskripsi"] = [l[1] for l in label]
    return profil
 
 
# ============================================================
# PROSES YANG DIPANGGIL DARI DASHBOARD
# ============================================================
def proses_evaluasi_k(tanggal_acuan=config.TANGGAL_ACUAN):
    """Langkah A (Admin): hitung RFM + Z-Score, evaluasi K = 2..6, simpan."""
    rfm = standardisasi_zscore(hitung_rfm(tanggal_acuan))
    df_eval = evaluasi_k(rfm[KOLOM_Z].to_numpy())
 
    with get_koneksi() as conn:
        conn.execute("DELETE FROM rfm_customer")
        conn.execute("DELETE FROM dim_cluster")
        conn.execute("DELETE FROM evaluasi_k")
        rfm.assign(cluster_id=None).to_sql("rfm_customer", conn, if_exists="append", index=False)
        df_eval.assign(dipilih=0).to_sql("evaluasi_k", conn, if_exists="append", index=False)
 
    return df_eval, saran_k_elbow(df_eval), saran_k_silhouette(df_eval)
 
 
def proses_clustering(k):
    """Langkah B (Admin): jalankan K-Means dengan K terpilih, simpan cluster & profil."""
    rfm = query_df("SELECT * FROM rfm_customer")
    if rfm.empty:
        raise ValueError("Data RFM belum ada. Jalankan evaluasi K terlebih dahulu.")
 
    rfm["label_sementara"] = jalankan_kmeans(rfm[KOLOM_Z].to_numpy(), k)
    rfm = urutkan_nomor_cluster(rfm)
    profil = buat_profil_cluster(rfm)
 
    with get_koneksi() as conn:
        conn.execute("UPDATE rfm_customer SET cluster_id = NULL")
        conn.execute("DELETE FROM dim_cluster")
        profil.to_sql("dim_cluster", conn, if_exists="append", index=False)
        conn.executemany("UPDATE rfm_customer SET cluster_id = ? WHERE customer_key = ?",
                         list(zip(rfm["cluster_id"].astype(int), rfm["customer_key"].astype(int))))
        conn.execute("UPDATE evaluasi_k SET dipilih = CASE WHEN k = ? THEN 1 ELSE 0 END", (k,))
    return profil
 
 
def simpan_label(df_label):
    """Menyimpan label & deskripsi cluster hasil edit Admin."""
    with get_koneksi() as conn:
        conn.executemany(
            "UPDATE dim_cluster SET label = ?, deskripsi = ? WHERE cluster_id = ?",
            [(r.label, r.deskripsi, int(r.cluster_id)) for r in df_label.itertuples()])
 

