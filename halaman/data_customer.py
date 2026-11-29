"""
Halaman DATA CUSTOMER: tabel hasil segmentasi per customer + unduh CSV.
"""

import streamlit as st

from halaman.komponen import angka, daftar_nama_cluster, data_customer_lengkap, wajib_ada_cluster


def tampilkan():
    st.title("Data Customer per Cluster")
    wajib_ada_cluster()

    df = data_customer_lengkap()

    c1, c2, c3 = st.columns(3)
    pilih_cluster = c1.multiselect("Cluster", daftar_nama_cluster())
    pilih_tipe = c2.multiselect("Customer Type", sorted(df["customer_type"].unique()))
    pilih_wilayah = c3.multiselect("Territory", sorted(df["territory"].unique()))
    cari = st.text_input("Cari kode customer")

    hasil = df.copy()
    if pilih_cluster:
        hasil = hasil[hasil["nama_cluster"].isin(pilih_cluster)]
    if pilih_tipe:
        hasil = hasil[hasil["customer_type"].isin(pilih_tipe)]
    if pilih_wilayah:
        hasil = hasil[hasil["territory"].isin(pilih_wilayah)]
    if cari:
        hasil = hasil[hasil["customer_code"].str.contains(cari, case=False, na=False)]

    st.caption(f"Menampilkan {angka(len(hasil))} dari {angka(len(df))} customer")

    tabel = hasil[["customer_code", "nama_cluster", "customer_type", "territory",
                   "recency", "frequency", "monetary"]].rename(columns={
        "customer_code": "Customer", "nama_cluster": "Cluster", "customer_type": "Tipe",
        "territory": "Territory", "recency": "Recency (hari)",
        "frequency": "Frequency", "monetary": "Monetary (Rp)"})

    st.dataframe(tabel, hide_index=True, column_config={
        "Monetary (Rp)": st.column_config.NumberColumn(format="%d")})

    st.download_button("Unduh CSV", tabel.to_csv(index=False).encode("utf-8"),
                       file_name="hasil_segmentasi_customer.csv", mime="text/csv")
