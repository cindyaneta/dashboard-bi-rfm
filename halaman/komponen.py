"""
komponen.py
-----------
Fungsi bantu yang dipakai bersama oleh semua halaman dashboard.
"""

import streamlit as st

from database import ada_data, query_df

# Warna tetap untuk Cluster 1..6 (urutan tetap, tidak berubah-ubah),
# dipilih agar tetap bisa dibedakan oleh pengguna buta warna.
WARNA_CLUSTER = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#6250d6"]
SIMBOL_CLUSTER = ["circle", "diamond", "square", "cross", "x", "circle-open"]
WARNA_UTAMA = "#2a78d6"


def peta_warna(nama_cluster):
    """{nama cluster: warna} berdasarkan urutan nomor cluster."""
    return {nama: WARNA_CLUSTER[i % len(WARNA_CLUSTER)] for i, nama in enumerate(nama_cluster)}


def rupiah(nilai, singkat=True):
    """Format angka menjadi Rupiah. singkat=True -> Rp 1,2 M / Rp 850,3 jt."""
    if singkat:
        if abs(nilai) >= 1e12:
            teks = f"Rp {nilai / 1e12:,.2f} T"
        elif abs(nilai) >= 1e9:
            teks = f"Rp {nilai / 1e9:,.2f} M"
        elif abs(nilai) >= 1e6:
            teks = f"Rp {nilai / 1e6:,.1f} jt"
        else:
            teks = f"Rp {nilai:,.0f}"
    else:
        teks = f"Rp {nilai:,.0f}"
    # format Indonesia: titik untuk ribuan, koma untuk desimal
    return teks.replace(",", "#").replace(".", ",").replace("#", ".")


def angka(nilai):
    return f"{nilai:,.0f}".replace(",", ".")


def wajib_ada_transaksi():
    """Hentikan halaman jika data transaksi belum diunggah."""
    if not ada_data("fact_transaksi"):
        st.info("Belum ada data transaksi. Admin perlu mengunggah data di menu "
                "**Unggah Data & Proses Segmentasi**.")
        st.stop()


def wajib_ada_cluster():
    """Hentikan halaman jika proses K-Means belum dijalankan."""
    wajib_ada_transaksi()
    if not ada_data("dim_cluster"):
        st.info("Segmentasi belum dijalankan. Admin perlu memilih K di menu "
                "**Evaluasi K & Label Cluster**.")
        st.stop()


def data_customer_lengkap():
    """Gabungan rfm_customer + dim_customer + dim_cluster (1 baris = 1 customer)."""
    df = query_df("""
        SELECT c.customer_code, c.customer_type, c.territory,
               r.recency, r.frequency, r.monetary,
               r.z_recency, r.z_frequency, r.z_monetary,
               r.cluster_id, k.label
        FROM rfm_customer r
        JOIN dim_customer c ON c.customer_key = r.customer_key
        LEFT JOIN dim_cluster k ON k.cluster_id = r.cluster_id
        ORDER BY r.cluster_id, r.monetary DESC
    """)
    df["nama_cluster"] = "Cluster " + df["cluster_id"].astype("Int64").astype(str) + " – " + df["label"].fillna("")
    return df


def daftar_nama_cluster():
    df = query_df("SELECT cluster_id, label FROM dim_cluster ORDER BY cluster_id")
    return ("Cluster " + df["cluster_id"].astype(str) + " – " + df["label"]).tolist()
