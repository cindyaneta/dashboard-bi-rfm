"""
Halaman ADMIN – Evaluasi K & Label Cluster (Slide 9, rancangan 4).

  1. Lihat grafik Elbow & Silhouette
  2. Pilih K -> jalankan K-Means final
  3. Periksa / ubah label & deskripsi setiap cluster -> simpan
"""

import streamlit as st

import config
from analisis import proses_clustering, saran_k_elbow, saran_k_silhouette, simpan_label
from database import ada_data, query_df
from halaman.analisis_cluster import grafik_elbow, grafik_silhouette
from halaman.komponen import rupiah


def tampilkan():
    st.title("Evaluasi K & Label Cluster")

    if not ada_data("evaluasi_k"):
        st.info("Belum ada hasil evaluasi K. Jalankan **Langkah 2** di menu "
                "**Unggah Data & Proses Segmentasi**.")
        return

    ev = query_df("SELECT * FROM evaluasi_k ORDER BY k")
    k_elbow, k_sil = saran_k_elbow(ev), saran_k_silhouette(ev)
    terpilih = ev.loc[ev["dipilih"] == 1, "k"]
    k_sekarang = int(terpilih.iloc[0]) if not terpilih.empty else None

    # ---------------- 1. Grafik evaluasi ----------------
    st.header("1. Evaluasi jumlah cluster")
    kiri, kanan = st.columns(2)
    with kiri:
        st.subheader("Elbow Method")
        st.plotly_chart(grafik_elbow(ev, k_sekarang or k_elbow))
    with kanan:
        st.subheader("Silhouette Score")
        st.plotly_chart(grafik_silhouette(ev, k_sekarang or k_elbow))

    st.info(f"Saran Elbow (titik siku): **K = {k_elbow}** · "
            f"Silhouette tertinggi: **K = {k_sil}** "
            f"({ev.loc[ev['k'] == k_sil, 'silhouette'].iloc[0]:.3f}). "
            "Pilih K dengan mempertimbangkan keduanya dan kebutuhan bisnis mitra.")

    # ---------------- 2. Pilih K & jalankan ----------------
    st.header("2. Jalankan K-Means")
    pilihan_k = list(range(config.K_MIN, config.K_MAX + 1))
    k_awal = k_sekarang or k_elbow
    k = st.selectbox("Jumlah cluster (K)", pilihan_k, index=pilihan_k.index(k_awal))
    if k_sekarang:
        st.caption(f"K yang sedang dipakai dashboard: {k_sekarang}")

    if st.button("Jalankan K-Means", type="primary"):
        with st.spinner("Mengelompokkan customer..."):
            proses_clustering(k)
        st.success(f"Segmentasi dengan K = {k} selesai. Periksa label di bawah.")
        st.rerun()

    # ---------------- 3. Label cluster ----------------
    if not ada_data("dim_cluster"):
        return

    st.header("3. Label & deskripsi cluster")
    st.caption("Label awal dibuat otomatis dengan membandingkan rata-rata R, F, M setiap "
               "cluster terhadap rata-rata seluruh customer. Ubah sesuai interpretasi kamu.")

    profil = query_df("SELECT * FROM dim_cluster ORDER BY cluster_id")
    profil["Rata-rata Recency"] = profil["rata_recency"].round(0).astype(int).astype(str) + " hari"
    profil["Rata-rata Frequency"] = profil["rata_frequency"].round(1)
    profil["Rata-rata Monetary"] = profil["rata_monetary"].apply(rupiah)

    hasil_edit = st.data_editor(
        profil[["cluster_id", "jumlah_customer", "Rata-rata Recency", "Rata-rata Frequency",
                "Rata-rata Monetary", "label", "deskripsi"]],
        hide_index=True,
        disabled=["cluster_id", "jumlah_customer", "Rata-rata Recency",
                  "Rata-rata Frequency", "Rata-rata Monetary"],
        column_config={
            "cluster_id": "Cluster",
            "jumlah_customer": "Jumlah",
            "label": st.column_config.TextColumn("Label", required=True, max_chars=40),
            "deskripsi": st.column_config.TextColumn("Deskripsi", width="large"),
        },
    )

    if st.button("Simpan label"):
        if hasil_edit["label"].isna().any() or (hasil_edit["label"].str.strip() == "").any():
            st.error("Semua cluster harus punya label.")
        else:
            simpan_label(hasil_edit)
            st.success("Label cluster tersimpan.")
