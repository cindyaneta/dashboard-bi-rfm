"""
Halaman OVERVIEW: KPI utama & profil cluster (Slide 9, rancangan 1).
"""

import plotly.express as px
import streamlit as st

from database import ada_data, query_df
from halaman.komponen import (WARNA_UTAMA, angka, peta_warna, rupiah,
                              wajib_ada_transaksi)


def tampilkan():
    st.title("Overview")
    wajib_ada_transaksi()

    # ---------------- Filter tahun ----------------
    tahun = query_df("SELECT DISTINCT tahun FROM dim_waktu ORDER BY tahun")["tahun"].tolist()
    pilihan = st.selectbox("Tahun", ["Semua tahun"] + [str(t) for t in tahun])
    filter_sql, param = "", ()
    if pilihan != "Semua tahun":
        filter_sql, param = "WHERE w.tahun = ?", (int(pilihan),)

    trx = query_df(f"""
        SELECT f.grand_total, f.is_valid, f.customer_key, s.nama_status, s.kategori,
               w.tahun, w.bulan, substr(w.tanggal, 1, 7) AS periode
        FROM fact_transaksi f
        JOIN dim_waktu w  ON w.waktu_key  = f.waktu_key
        JOIN dim_status s ON s.status_key = f.status_key
        {filter_sql}
    """, param)
    valid = trx[trx["is_valid"] == 1]

    # ---------------- KPI ----------------
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total transaksi", angka(len(trx)))
    k2.metric("Transaksi valid", angka(len(valid)),
              f"{len(valid) / max(len(trx), 1):.1%} dari total", delta_color="off")
    k3.metric("Customer aktif", angka(valid["customer_key"].nunique()))
    k4.metric("Total penjualan valid", rupiah(valid["grand_total"].sum()))

    # ---------------- Tren penjualan bulanan ----------------
    st.subheader("Tren penjualan bulanan (transaksi valid)")
    bulanan = (valid.groupby("periode")
               .agg(penjualan=("grand_total", "sum"), transaksi=("grand_total", "count"))
               .reset_index())
    fig = px.line(bulanan, x="periode", y="penjualan", markers=True,
                  labels={"periode": "Bulan", "penjualan": "Penjualan (Rp)"},
                  hover_data={"transaksi": True})
    fig.update_traces(line_color=WARNA_UTAMA, line_width=2, marker_size=8)
    fig.update_layout(hovermode="x unified", margin=dict(t=10))
    st.plotly_chart(fig)

    kiri, kanan = st.columns(2)

    # ---------------- Distribusi status ----------------
    with kiri:
        st.subheader("Transaksi per status")
        status = (trx.groupby(["nama_status", "kategori"]).size()
                  .reset_index(name="jumlah").sort_values("jumlah"))
        status["keterangan"] = status["kategori"].map(
            lambda k: "Valid (pembelian)" if k == "Pembelian" else "Tidak valid")
        fig = px.bar(status, x="jumlah", y="nama_status", orientation="h", color="keterangan",
                     color_discrete_map={"Valid (pembelian)": WARNA_UTAMA, "Tidak valid": "#9a9890"},
                     labels={"jumlah": "Jumlah transaksi", "nama_status": "", "keterangan": ""},
                     text="jumlah")
        fig.update_layout(legend=dict(orientation="h", y=-0.2), margin=dict(t=10))
        st.plotly_chart(fig)
        st.caption("Transaksi berstatus Cancelled, retur, atau Grand Total = 0 "
                   "tidak dihitung dalam RFM.")

    # ---------------- Komposisi cluster ----------------
    with kanan:
        st.subheader("Jumlah customer per cluster")
        if not ada_data("dim_cluster"):
            st.info("Segmentasi belum dijalankan.")
        else:
            klaster = query_df("SELECT * FROM dim_cluster ORDER BY cluster_id")
            klaster["nama"] = "Cluster " + klaster["cluster_id"].astype(str) + " – " + klaster["label"]
            fig = px.bar(klaster, x="jumlah_customer", y="nama", orientation="h", color="nama",
                         color_discrete_map=peta_warna(klaster["nama"]), text="jumlah_customer",
                         labels={"jumlah_customer": "Jumlah customer", "nama": ""})
            fig.update_layout(showlegend=False, yaxis=dict(autorange="reversed"), margin=dict(t=10))
            st.plotly_chart(fig)

    # ---------------- Tabel profil cluster ----------------
    if ada_data("dim_cluster"):
        st.subheader("Profil cluster")
        st.caption("Data RFM dihitung dari seluruh periode (tidak terpengaruh filter tahun).")
        profil = query_df("SELECT * FROM dim_cluster ORDER BY cluster_id")
        tabel = profil.assign(
            **{"Rata-rata Recency (hari)": profil["rata_recency"].round(0).astype(int),
               "Rata-rata Frequency": profil["rata_frequency"].round(1),
               "Rata-rata Monetary": profil["rata_monetary"].apply(rupiah)}
        ).rename(columns={"cluster_id": "Cluster", "label": "Label",
                          "jumlah_customer": "Jumlah customer", "deskripsi": "Karakteristik"})
        st.dataframe(tabel[["Cluster", "Label", "Jumlah customer", "Rata-rata Recency (hari)",
                            "Rata-rata Frequency", "Rata-rata Monetary", "Karakteristik"]],
                     hide_index=True)
