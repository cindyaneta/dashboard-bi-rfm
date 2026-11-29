"""
etl.py
------
Tahap Data Preparation (CRISP-DM) bagian ETL — mengikuti 7 tahap di Slide 6:

  1. Baca hasil ekspor Frappe (Excel) & validasi struktur kolom   -> EXTRACT
  2. Periksa nilai kosong, tipe data, duplikasi ID                 -> TRANSFORM
  3. Tandai transaksi Cancelled        -> is_valid = 0
  4. Tandai Retur Masuk                -> is_valid = 0
  5. Tandai Grand Total = 0            -> is_valid = 0
  6. Petakan Customer Type & Territory ("Tidak terpetakan")
  7. Muat semua transaksi ke star schema                           -> LOAD

Catatan: transaksi tidak valid TIDAK dibuang, hanya ditandai is_valid = 0,
supaya dashboard tetap bisa menampilkan jumlah transaksi per status.
"""

import pandas as pd

import config
from database import get_koneksi

NAMA_BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
              "Agustus", "September", "Oktober", "November", "Desember"]


# ============================================================
# 1. EXTRACT
# ============================================================
def baca_excel(file_excel):
    """Membaca sheet Sales Invoice & Customer. file_excel boleh path atau file upload."""
    sheet = pd.read_excel(file_excel, sheet_name=None)   # semua sheet -> dict

    for nama in (config.SHEET_INVOICE, config.SHEET_CUSTOMER):
        if nama not in sheet:
            raise ValueError(f"Sheet '{nama}' tidak ditemukan. Sheet yang ada: {list(sheet)}")

    invoice = sheet[config.SHEET_INVOICE]
    customer = sheet[config.SHEET_CUSTOMER]

    _cek_kolom(invoice, config.KOLOM_INVOICE.values(), config.SHEET_INVOICE)
    _cek_kolom(customer, config.KOLOM_CUSTOMER.values(), config.SHEET_CUSTOMER)

    # ganti nama kolom Excel -> nama standar di kode
    invoice = invoice.rename(columns={v: k for k, v in config.KOLOM_INVOICE.items()})
    customer = customer.rename(columns={v: k for k, v in config.KOLOM_CUSTOMER.items()})
    return invoice[list(config.KOLOM_INVOICE)], customer[list(config.KOLOM_CUSTOMER)]


def _cek_kolom(df, kolom_wajib, nama_sheet):
    kurang = [k for k in kolom_wajib if k not in df.columns]
    if kurang:
        raise ValueError(f"Sheet '{nama_sheet}' tidak punya kolom: {kurang}")


# ============================================================
# 2-6. TRANSFORM
# ============================================================
def bersihkan_invoice(invoice):
    """Tahap 2-5. Mengembalikan (DataFrame bersih, dict laporan)."""
    laporan = {"baris_awal": len(invoice)}
    df = invoice.copy()

    # --- Tahap 2: nilai kosong, tipe data, duplikasi ---
    df["id"] = df["id"].astype(str).str.strip()
    df["customer"] = df["customer"].astype(str).str.strip()
    df["status"] = df["status"].fillna("Tidak diketahui").astype(str).str.strip()
    df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce")
    df["grand_total"] = pd.to_numeric(df["grand_total"], errors="coerce").fillna(0)

    kosong = df["id"].isin(["", "nan"]) | df["customer"].isin(["", "nan"]) | df["tanggal"].isna()
    laporan["dibuang_kosong"] = int(kosong.sum())
    df = df[~kosong]

    duplikat = df.duplicated(subset="id", keep="first")
    laporan["dibuang_duplikat"] = int(duplikat.sum())
    df = df[~duplikat].copy()

    # --- Tahap 3-5: tandai validitas (urutan prioritas alasan) ---
    df["is_valid"] = 1
    df["alasan_tidak_valid"] = None

    aturan = [
        (df["status"].isin(config.STATUS_CANCELLED), "Cancelled"),
        (df["status"].isin(config.STATUS_RETUR), "Retur Masuk"),
        (df["grand_total"] == 0, "Grand Total = 0"),
    ]
    for kondisi, alasan in aturan:
        tandai = kondisi & (df["is_valid"] == 1)
        df.loc[tandai, "is_valid"] = 0
        df.loc[tandai, "alasan_tidak_valid"] = alasan
        laporan[f"tidak_valid_{alasan}"] = int(tandai.sum())

    laporan["transaksi_valid"] = int(df["is_valid"].sum())
    laporan["transaksi_dimuat"] = len(df)
    return df, laporan


def buat_dim_customer(df_invoice, customer):
    """Tahap 6: semua customer di invoice + tipe & territory dari master."""
    master = customer.copy()
    master["kode"] = master["kode"].astype(str).str.strip()
    master = master.drop_duplicates(subset="kode")

    dim = pd.DataFrame({"customer_code": sorted(df_invoice["customer"].unique())})
    dim = dim.merge(master, left_on="customer_code", right_on="kode", how="left")
    dim["customer_type"] = dim["tipe"].fillna(config.LABEL_TIDAK_TERPETAKAN)
    dim["territory"] = dim["territory"].fillna(config.LABEL_TIDAK_TERPETAKAN)
    dim["customer_key"] = range(1, len(dim) + 1)
    return dim[["customer_key", "customer_code", "customer_type", "territory"]]


def buat_dim_waktu(df_invoice):
    tanggal = pd.Series(df_invoice["tanggal"].dt.normalize().unique()).sort_values()
    return pd.DataFrame({
        "waktu_key": tanggal.dt.strftime("%Y%m%d").astype(int),
        "tanggal": tanggal.dt.strftime("%Y-%m-%d"),
        "hari": tanggal.dt.day,
        "bulan": tanggal.dt.month,
        "nama_bulan": tanggal.dt.month.apply(lambda b: NAMA_BULAN[b - 1]),
        "kuartal": tanggal.dt.quarter,
        "tahun": tanggal.dt.year,
    })


def buat_dim_status(df_invoice):
    def kategori(status):
        if status in config.STATUS_CANCELLED:
            return "Cancelled"
        if status in config.STATUS_RETUR:
            return "Retur"
        return "Pembelian"

    status = sorted(df_invoice["status"].unique())
    return pd.DataFrame({
        "status_key": range(1, len(status) + 1),
        "nama_status": status,
        "kategori": [kategori(s) for s in status],
    })


# ============================================================
# 7. LOAD
# ============================================================
def muat_ke_database(df, dim_customer, dim_waktu, dim_status):
    """Mengosongkan tabel lama lalu memuat data baru ke star schema."""
    fakta = (df
             .merge(dim_customer[["customer_key", "customer_code"]],
                    left_on="customer", right_on="customer_code")
             .merge(dim_status[["status_key", "nama_status"]],
                    left_on="status", right_on="nama_status"))
    fakta["waktu_key"] = fakta["tanggal"].dt.strftime("%Y%m%d").astype(int)
    fakta = fakta.rename(columns={"id": "transaksi_id"})[
        ["transaksi_id", "customer_key", "waktu_key", "status_key",
         "grand_total", "is_valid", "alasan_tidak_valid"]]

    with get_koneksi() as conn:
        # urutan hapus: tabel anak dulu, baru induk (karena foreign key)
        for tabel in ["rfm_customer", "dim_cluster", "evaluasi_k", "fact_transaksi",
                      "dim_customer", "dim_waktu", "dim_status"]:
            conn.execute(f"DELETE FROM {tabel}")

        dim_customer.to_sql("dim_customer", conn, if_exists="append", index=False)
        dim_waktu.to_sql("dim_waktu", conn, if_exists="append", index=False)
        dim_status.to_sql("dim_status", conn, if_exists="append", index=False)
        fakta.to_sql("fact_transaksi", conn, if_exists="append", index=False)


def jalankan_etl(file_excel):
    """Menjalankan seluruh proses ETL. Mengembalikan dict laporan."""
    invoice, customer = baca_excel(file_excel)
    df, laporan = bersihkan_invoice(invoice)
    dim_customer = buat_dim_customer(df, customer)
    dim_waktu = buat_dim_waktu(df)
    dim_status = buat_dim_status(df)
    muat_ke_database(df, dim_customer, dim_waktu, dim_status)

    laporan["customer_unik"] = len(dim_customer)
    laporan["customer_tidak_terpetakan"] = int(
        (dim_customer["customer_type"] == config.LABEL_TIDAK_TERPETAKAN).sum())
    laporan["jumlah_status"] = len(dim_status)
    laporan["tanggal_awal"] = df["tanggal"].min().strftime("%d %b %Y")
    laporan["tanggal_akhir"] = df["tanggal"].max().strftime("%d %b %Y")
    return laporan
