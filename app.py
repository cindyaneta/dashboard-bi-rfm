"""
app.py — titik masuk dashboard Business Intelligence.

Jalankan:  streamlit run app.py

Penerapan BI untuk Segmentasi Customer Berdasarkan Perilaku Transaksi
menggunakan RFM dan K-Means (Python + Streamlit + SQLite).
"""

import streamlit as st

import config
from auth import cek_login
from database import inisialisasi_database
from halaman import (admin_label, admin_proses, akun, analisis_cluster,
                     data_customer, overview, profil_cluster)

st.set_page_config(page_title="BI Segmentasi Customer", page_icon="📊", layout="wide")

# Buat tabel & akun awal (aman dipanggil berulang kali)
inisialisasi_database()

# Menu per role. Kunci = nama menu, nilai = fungsi yang menampilkan halaman.
MENU_PIMPINAN = {
    "Overview": overview.tampilkan,
    "Analisis Cluster": analisis_cluster.tampilkan,
    "Profil Cluster": profil_cluster.tampilkan,
    "Data Customer": data_customer.tampilkan,
    "Akun Saya": akun.tampilkan_akun_saya,
}
MENU_ADMIN = {
    **{k: v for k, v in MENU_PIMPINAN.items() if k != "Akun Saya"},
    "Unggah Data & Proses Segmentasi": admin_proses.tampilkan,
    "Evaluasi K & Label Cluster": admin_label.tampilkan,
    "Kelola Pengguna": akun.tampilkan_kelola_pengguna,
    "Akun Saya": akun.tampilkan_akun_saya,
}


def halaman_login():
    _, tengah, _ = st.columns([1, 1.2, 1])
    with tengah:
        st.title("📊 BI Segmentasi Customer")
        st.caption("Segmentasi customer berdasarkan RFM dan K-Means")
        with st.form("form_login"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Masuk", type="primary"):
                user = cek_login(username, password)
                if user:
                    st.session_state["user"] = user
                    st.rerun()
                else:
                    st.error("Username atau password salah.")


def main():
    if "user" not in st.session_state:
        halaman_login()
        return

    user = st.session_state["user"]
    menu = MENU_ADMIN if user["role"] == config.ROLE_ADMIN else MENU_PIMPINAN

    with st.sidebar:
        st.markdown(f"### 📊 BI Segmentasi\n**{user['nama']}** · {user['role']}")
        pilihan = st.radio("Menu", list(menu), label_visibility="collapsed")
        st.divider()
        if st.button("Keluar"):
            st.session_state.clear()
            st.rerun()

    menu[pilihan]()

main()
