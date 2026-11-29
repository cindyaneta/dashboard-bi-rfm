"""
Halaman ADMIN – Unggah Data & Proses Segmentasi (Slide 9, rancangan 3).

Alur:
  Langkah 1  Unggah Excel ekspor Frappe -> jalankan ETL
  Langkah 2  Hitung RFM + Z-Score -> evaluasi K = 2..6 (Elbow & Silhouette)
  (lanjut ke menu "Evaluasi K & Label Cluster" untuk memilih K)
"""

import pandas as pd
import streamlit as st

import config
from analisis import proses_evaluasi_k
from database import ada_data
from etl import jalankan_etl
from halaman.komponen import angka

FILE_CONTOH = config.FOLDER_DATA / "data_contoh_frappe.xlsx"


def tampilkan():
    st.title("Unggah Data & Proses Segmentasi")

    # ======================= LANGKAH 1: ETL =======================
    st.header("Langkah 1 — Unggah data & ETL")
    st.markdown(f"File Excel hasil ekspor Frappe harus berisi sheet "
                f"**{config.SHEET_INVOICE}** dan **{config.SHEET_CUSTOMER}**.")

    file = st.file_uploader("Pilih file Excel (.xlsx)", type=["xlsx"])
    pakai_contoh = False
    if file is None and FILE_CONTOH.exists():
        pakai_contoh = st.checkbox("Pakai data contoh (data/data_contoh_frappe.xlsx)")

    sumber = file if file is not None else (FILE_CONTOH if pakai_contoh else None)

    if sumber is not None:
        with st.expander("Pratinjau 5 baris pertama Sales Invoice"):
            st.dataframe(pd.read_excel(sumber, sheet_name=config.SHEET_INVOICE, nrows=5))
            if hasattr(sumber, "seek"):
                sumber.seek(0)          # kembalikan posisi baca file upload

        if st.button("Jalankan ETL", type="primary"):
            if ada_data("fact_transaksi"):
                st.warning("Data lama beserta hasil segmentasinya diganti dengan data baru.")
            try:
                with st.spinner("Membaca, membersihkan, dan memuat data..."):
                    st.session_state["laporan_etl"] = jalankan_etl(sumber)
                st.success("ETL selesai.")
            except ValueError as err:
                st.error(f"ETL gagal: {err}")

    if "laporan_etl" in st.session_state:
        tampilkan_laporan_etl(st.session_state["laporan_etl"])

    # ======================= LANGKAH 2: RFM + EVALUASI K =======================
    st.header("Langkah 2 — Hitung RFM & evaluasi K")
    if not ada_data("fact_transaksi"):
        st.info("Selesaikan Langkah 1 terlebih dahulu.")
        return

    tanggal_acuan = st.date_input("Tanggal acuan Recency", value=config.TANGGAL_ACUAN,
                                  format="DD/MM/YYYY")
    st.caption(f"Recency = tanggal acuan − tanggal transaksi terakhir. "
               f"K yang diuji: {config.K_MIN} sampai {config.K_MAX}.")

    if st.button("Hitung RFM & evaluasi K", type="primary"):
        with st.spinner("Menghitung RFM, Z-Score, lalu K-Means untuk setiap K..."):
            ev, k_elbow, k_sil = proses_evaluasi_k(tanggal_acuan)
        st.session_state["saran_k"] = (k_elbow, k_sil)
        st.success(f"Selesai. Saran Elbow: K = {k_elbow} · Silhouette tertinggi: K = {k_sil}. "
                   f"Lanjutkan ke menu **Evaluasi K & Label Cluster**.")
        st.dataframe(ev.rename(columns={"k": "K", "wcss": "WCSS", "silhouette": "Silhouette"}),
                     hide_index=True)


def tampilkan_laporan_etl(lap):
    st.subheader("Laporan ETL")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Baris dibaca", angka(lap["baris_awal"]))
    c2.metric("Transaksi dimuat", angka(lap["transaksi_dimuat"]))
    c3.metric("Transaksi valid", angka(lap["transaksi_valid"]))
    c4.metric("Customer unik", angka(lap["customer_unik"]))

    rincian = pd.DataFrame([
        ("Dibuang: data kosong (ID/Customer/Tanggal)", lap["dibuang_kosong"]),
        ("Dibuang: ID duplikat", lap["dibuang_duplikat"]),
        ("Tidak valid: Cancelled", lap["tidak_valid_Cancelled"]),
        ("Tidak valid: Retur Masuk", lap["tidak_valid_Retur Masuk"]),
        ("Tidak valid: Grand Total = 0", lap["tidak_valid_Grand Total = 0"]),
        ("Customer tanpa data master (Tidak terpetakan)", lap["customer_tidak_terpetakan"]),
    ], columns=["Keterangan", "Jumlah"])
    st.dataframe(rincian, hide_index=True)
    st.caption(f"Periode data: {lap['tanggal_awal']} – {lap['tanggal_akhir']} · "
               f"{lap['jumlah_status']} status transaksi")
