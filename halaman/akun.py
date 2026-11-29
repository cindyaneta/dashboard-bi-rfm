"""
Halaman AKUN: ganti password (semua role) & kelola pengguna (khusus admin).
"""

import streamlit as st

import config
from auth import daftar_pengguna, ganti_password, hapus_pengguna, tambah_pengguna


def tampilkan_akun_saya():
    st.title("Akun Saya")
    user = st.session_state["user"]
    st.markdown(f"**{user['nama']}** · username `{user['username']}` · role **{user['role']}**")

    with st.form("form_password", clear_on_submit=True):
        baru = st.text_input("Password baru", type="password")
        ulang = st.text_input("Ulangi password baru", type="password")
        if st.form_submit_button("Ganti password"):
            if baru != ulang:
                st.error("Password tidak sama.")
            else:
                ok, pesan = ganti_password(user["id"], baru)
                (st.success if ok else st.error)(pesan)


def tampilkan_kelola_pengguna():
    st.title("Kelola Pengguna")
    st.dataframe(daftar_pengguna(), hide_index=True)

    st.subheader("Tambah pengguna")
    with st.form("form_tambah", clear_on_submit=True):
        c1, c2 = st.columns(2)
        username = c1.text_input("Username")
        nama = c2.text_input("Nama lengkap")
        password = c1.text_input("Password", type="password")
        role = c2.selectbox("Role", [config.ROLE_PIMPINAN, config.ROLE_ADMIN])
        if st.form_submit_button("Tambah"):
            if not username:
                st.error("Username wajib diisi.")
            else:
                ok, pesan = tambah_pengguna(username, password, nama, role)
                (st.success if ok else st.error)(pesan)

    st.subheader("Hapus pengguna")
    df = daftar_pengguna()
    id_saya = st.session_state["user"]["id"]
    lain = df[df["id"] != id_saya]
    if lain.empty:
        st.caption("Tidak ada pengguna lain.")
        return
    pilih = st.selectbox("Pilih pengguna", lain["username"].tolist())
    if st.button("Hapus"):
        hapus_pengguna(int(lain.loc[lain["username"] == pilih, "id"].iloc[0]))
        st.success(f"Pengguna '{pilih}' dihapus.")
        st.rerun()
