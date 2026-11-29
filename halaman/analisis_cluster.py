"""
Halaman ANALISIS CLUSTER: Elbow & Silhouette + sebaran cluster (Slide 9, rancangan 2).
"""

import plotly.express as px
import streamlit as st

from database import query_df
from halaman.komponen import (SIMBOL_CLUSTER, WARNA_UTAMA, daftar_nama_cluster,
                              data_customer_lengkap, peta_warna, wajib_ada_cluster)


def grafik_elbow(ev, k_pilih):
    fig = px.line(ev, x="k", y="wcss", markers=True,
                  labels={"k": "Jumlah cluster (K)", "wcss": "WCSS"})
    fig.update_traces(line_color=WARNA_UTAMA, line_width=2, marker_size=9)
    if k_pilih:
        fig.add_vline(x=k_pilih, line_dash="dash", line_color="#9a9890",
                      annotation_text=f"K terpilih = {k_pilih}")
    fig.update_layout(xaxis=dict(dtick=1), margin=dict(t=10))
    return fig


def grafik_silhouette(ev, k_pilih):
    ev = ev.assign(ket=ev["k"].map(lambda k: "K terpilih" if k == k_pilih else "K lain"))
    fig = px.bar(ev, x="k", y="silhouette", color="ket", text=ev["silhouette"].round(3),
                 color_discrete_map={"K terpilih": WARNA_UTAMA, "K lain": "#b8b6ae"},
                 labels={"k": "Jumlah cluster (K)", "silhouette": "Silhouette Score", "ket": ""})
    fig.update_layout(xaxis=dict(dtick=1), yaxis=dict(range=[0, 1]), margin=dict(t=10))
    return fig


def tampilkan():
    st.title("Analisis Cluster")
    wajib_ada_cluster()

    ev = query_df("SELECT * FROM evaluasi_k ORDER BY k")
    terpilih = ev.loc[ev["dipilih"] == 1, "k"]
    k_pilih = int(terpilih.iloc[0]) if not terpilih.empty else None

    st.markdown(f"Jumlah cluster yang dipakai: **K = {k_pilih}**")

    kiri, kanan = st.columns(2)
    with kiri:
        st.subheader("Elbow Method")
        st.plotly_chart(grafik_elbow(ev, k_pilih))
        st.caption("Titik siku (penurunan WCSS mulai melandai) menunjukkan K yang efisien.")
    with kanan:
        st.subheader("Silhouette Score")
        st.plotly_chart(grafik_silhouette(ev, k_pilih))
        st.caption("Nilai mendekati 1 = cluster makin terpisah dengan jelas.")

    with st.expander("Tabel evaluasi K"):
        st.dataframe(ev.rename(columns={"k": "K", "wcss": "WCSS", "silhouette": "Silhouette",
                                        "dipilih": "Dipilih (1 = ya)"}), hide_index=True)

    # ---------------- Sebaran customer ----------------
    df = data_customer_lengkap()
    urutan = daftar_nama_cluster()
    warna = peta_warna(urutan)

    st.subheader("Sebaran customer berdasarkan R, F, M")
    skala = st.radio("Skala", ["Nilai asli", "Z-Score (dipakai K-Means)"], horizontal=True)
    if skala == "Nilai asli":
        x, y, z = "recency", "frequency", "monetary"
    else:
        x, y, z = "z_recency", "z_frequency", "z_monetary"

    fig = px.scatter_3d(df, x=x, y=y, z=z, color="nama_cluster", symbol="nama_cluster",
                        category_orders={"nama_cluster": urutan},
                        color_discrete_map=warna, symbol_sequence=SIMBOL_CLUSTER,
                        hover_name="customer_code", height=600,
                        labels={"nama_cluster": "Cluster"})
    fig.update_traces(marker=dict(size=4, line=dict(width=0)))
    fig.update_layout(legend=dict(orientation="h", y=-0.05), margin=dict(t=10, l=0, r=0))
    st.plotly_chart(fig)

    # ---------------- Distribusi R, F, M per cluster ----------------
    st.subheader("Perbandingan R, F, M antar cluster")
    tab_r, tab_f, tab_m = st.tabs(["Recency (hari)", "Frequency (kali)", "Monetary (Rp)"])
    for tab, kolom in [(tab_r, "recency"), (tab_f, "frequency"), (tab_m, "monetary")]:
        with tab:
            fig = px.box(df, x="nama_cluster", y=kolom, color="nama_cluster",
                         category_orders={"nama_cluster": urutan}, color_discrete_map=warna,
                         labels={"nama_cluster": "", kolom: kolom.capitalize()})
            fig.update_layout(showlegend=False, margin=dict(t=10))
            st.plotly_chart(fig)
    st.caption("Recency kecil = baru saja bertransaksi (baik). Frequency & Monetary besar = baik.")
