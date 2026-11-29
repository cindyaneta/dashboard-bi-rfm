from datetime import date
from pathlib import Path

# ------------------------------------------------------------
# Lokasi file
# ------------------------------------------------------------
FOLDER_PROYEK = Path(__file__).resolve().parent
FOLDER_DATA = FOLDER_PROYEK / "data"
FOLDER_DATA.mkdir(exist_ok=True)

DB_PATH = FOLDER_DATA / "bi_segmentasi.db"          # file SQLite (permanen)

# ------------------------------------------------------------
# Nama sheet & kolom di file Excel hasil ekspor Frappe
# (kiri = nama di kode, kanan = nama kolom di Excel)
# ------------------------------------------------------------
SHEET_INVOICE = "Sales Invoice"
SHEET_CUSTOMER = "Customer"

KOLOM_INVOICE = {
    "id": "ID",
    "customer": "Customer",
    "tanggal": "Date",
    "grand_total": "Grand Total",
    "status": "Status",
}

KOLOM_CUSTOMER = {
    "kode": "Customer Code",
    "tipe": "Customer Type",
    "territory": "Territory",
}

# ------------------------------------------------------------
# Aturan validitas transaksi (Slide 6, tahap ETL 3-5)
# Status yang BUKAN pembelian -> is_valid = 0
# Sesuaikan dengan teks status yang benar-benar muncul di Frappe.
# ------------------------------------------------------------
STATUS_CANCELLED = ["Cancelled"]
STATUS_RETUR = ["Return", "Retur Masuk", "Credit Note Issued"]

LABEL_TIDAK_TERPETAKAN = "Tidak terpetakan"

# ------------------------------------------------------------
# Parameter analisis (Slide 4 & 7)
# ------------------------------------------------------------
TANGGAL_ACUAN = date(2026, 9, 18)   # T acuan untuk Recency
K_MIN = 2
K_MAX = 6
RANDOM_STATE = 42                    # supaya hasil K-Means selalu sama
N_INIT = 10                          # jumlah percobaan inisialisasi centroid

# ------------------------------------------------------------
# Role pengguna (Slide 4: 2 role)
# ------------------------------------------------------------
ROLE_ADMIN = "admin"
ROLE_PIMPINAN = "pimpinan"

# Saat di-deploy online, password awal diambil dari Secrets Streamlit Cloud
# (ADMIN_PASSWORD dan PIMPINAN_PASSWORD) supaya tidak tertulis di GitHub.
# Jika Secrets tidak diisi, dipakai password bawaan di bawah.
def _rahasia(kunci, bawaan):
    import os
    try:
        import streamlit as st
        if kunci in st.secrets:
            return str(st.secrets[kunci])
    except Exception:
        pass
    return os.environ.get(kunci, bawaan)

AKUN_AWAL = [
    {"username": "admin", "password": _rahasia("ADMIN_PASSWORD", "admin123"),
     "nama": "Administrator", "role": ROLE_ADMIN},
    {"username": "pimpinan", "password": _rahasia("PIMPINAN_PASSWORD", "pimpinan123"),
     "nama": "Pimpinan", "role": ROLE_PIMPINAN},
]