"""
auth.py
-------
Login dan pengelolaan pengguna (2 role: admin & pimpinan).
Password TIDAK disimpan apa adanya, tetapi di-hash SHA-256 + salt.
"""

import hashlib
import secrets

import config
from database import get_koneksi, query_df


def _hash_password(password, salt):
    return hashlib.sha256((salt + password).encode("utf-8")).hexdigest()


def tambah_pengguna(username, password, nama, role):
    """Menambah pengguna baru. Mengembalikan (berhasil, pesan)."""
    if role not in (config.ROLE_ADMIN, config.ROLE_PIMPINAN):
        return False, "Role tidak dikenal."
    if len(password) < 6:
        return False, "Password minimal 6 karakter."

    salt = secrets.token_hex(8)
    try:
        with get_koneksi() as conn:
            conn.execute(
                "INSERT INTO pengguna (username, password_hash, salt, nama, role) "
                "VALUES (?, ?, ?, ?, ?)",
                (username.strip(), _hash_password(password, salt), salt, nama, role),
            )
        return True, f"Pengguna '{username}' berhasil ditambahkan."
    except Exception:
        return False, f"Username '{username}' sudah dipakai."


def buat_akun_awal():
    """Dipanggil sekali saat database dibuat: isi akun default jika tabel kosong."""
    jumlah = query_df("SELECT COUNT(*) AS n FROM pengguna")["n"].iloc[0]
    if jumlah == 0:
        for akun in config.AKUN_AWAL:
            tambah_pengguna(akun["username"], akun["password"], akun["nama"], akun["role"])


def cek_login(username, password):
    """Mengembalikan dict data pengguna jika benar, None jika salah."""
    df = query_df("SELECT * FROM pengguna WHERE username = ?", (username.strip(),))
    if df.empty:
        return None
    baris = df.iloc[0]
    if _hash_password(password, baris["salt"]) != baris["password_hash"]:
        return None
    return {"id": int(baris["id"]), "username": baris["username"],
            "nama": baris["nama"], "role": baris["role"]}


def ganti_password(user_id, password_baru):
    if len(password_baru) < 6:
        return False, "Password minimal 6 karakter."
    salt = secrets.token_hex(8)
    with get_koneksi() as conn:
        conn.execute("UPDATE pengguna SET password_hash = ?, salt = ? WHERE id = ?",
                     (_hash_password(password_baru, salt), salt, user_id))
    return True, "Password berhasil diganti."


def hapus_pengguna(user_id):
    with get_koneksi() as conn:
        conn.execute("DELETE FROM pengguna WHERE id = ?", (user_id,))


def daftar_pengguna():
    return query_df("SELECT id, username, nama, role FROM pengguna ORDER BY role, username")
