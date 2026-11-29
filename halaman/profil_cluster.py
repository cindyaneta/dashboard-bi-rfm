"""
Halaman PROFIL CLUSTER: karakteristik tiap cluster berdasarkan
RFM, Customer Type, dan Territory (Slide 4 & 7: data pendukung profiling).
"""

import plotly.express as px
import streamlit as st

from database import query_df
from halaman.komponen import (WARNA_CLUSTER, angka, daftar_nama_cluster,
                              data_customer_lengkap, rupiah, wajib_ada_cluster)


def tampilkan():
    st.title("Profil Cluster")
    wajib_ada_cluster()

    df = data_customer_lengkap()
    urutan = daftar_nama_cluster()
    pilih = st.selectbox("Pilih cluster", urutan)
    nomor = urutan.index(pilih)
    warna = WARNA_CLUSTER[nomor % len(WARNA_CLUSTER)]

    data = df[df["nama_cluster"] == pilih]
    info = query_df("SELECT * FROM dim_cluster WHERE cluster_id = ?", (nomor + 1,)).iloc[0]

    st.markdown(f"**Karakteristik:** {info['deskripsi']}")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Jumlah customer", angka(len(data)),
              f"{len(data) / len(df):.1%} dari semua customer", delta_color="off")
    k2.metric("Rata-rata Recency", f"{data['recency'].mean():.0f} hari",
              f"semua: {df['recency'].mean():.0f} hari", delta_color="off")
    k3.metric("Rata-rata Frequency", f"{data['frequency'].mean():.1f} kali",
              f"semua: {df['frequency'].mean():.1f} kali", delta_color="off")
    k4.metric("Rata-rata Monetary", rupiah(data["monetary"].mean()),
              f"semua: {rupiah(df['monetary'].mean())}", delta_color="off")

    k5, k6 = st.columns(2)
    k5.metric("Total Monetary cluster ini", rupiah(data["monetary"].sum()))
    k6.metric("Kontribusi terhadap total penjualan",
              f"{data['monetary'].sum() / df['monetary'].sum():.1%}")

    kiri, kanan = st.columns(2)
    for kolom_st, kolom, judul in [(kiri, "customer_type", "Customer Type"),
                                   (kanan, "territory", "Territory")]:
        with kolom_st:
            st.subheader(judul)
            hitung = data[kolom].value_counts().reset_index()
            hitung.columns = [judul, "Jumlah"]
            fig = px.bar(hitung.sort_values("Jumlah"), x="Jumlah", y=judul,
                         orientation="h", text="Jumlah")
            fig.update_traces(marker_color=warna)
            fig.update_layout(margin=dict(t=10), yaxis_title="")
            st.plotly_chart(fig)

    st.subheader("10 customer dengan Monetary tertinggi di cluster ini")
    top = data.nlargest(10, "monetary")[
        ["customer_code", "customer_type", "territory", "recency", "frequency", "monetary"]]
    top["monetary"] = top["monetary"].apply(lambda v: rupiah(v, singkat=False))
    st.dataframe(top.rename(columns={
        "customer_code": "Customer", "customer_type": "Tipe", "territory": "Territory",
        "recency": "Recency (hari)", "frequency": "Frequency", "monetary": "Monetary"}),
        hide_index=True)
