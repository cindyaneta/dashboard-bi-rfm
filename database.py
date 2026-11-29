"""
database.py
-----------
Membuat dan mengakses database SQLite dengan STAR SCHEMA (Slide 8).

8 tabel:
  Tabel fakta      : fact_transaksi
  Tabel dimensi    : dim_customer, dim_waktu, dim_status
  Hasil analisis   : rfm_customer, dim_cluster, evaluasi_k
  Sistem           : pengguna

Hanya memakai library bawaan Python (sqlite3) + pandas.
"""

import sqlite3
import pandas as pd

import config

SKEMA_SQL = """
-- ===================== DIMENSI =====================
CREATE TABLE IF NOT EXISTS dim_customer (
    customer_key   INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_code  TEXT NOT NULL UNIQUE,
    customer_type  TEXT,
    territory      TEXT
);

CREATE TABLE IF NOT EXISTS dim_waktu (
    waktu_key   INTEGER PRIMARY KEY,      -- format YYYYMMDD, contoh 20260918
    tanggal     TEXT NOT NULL,            -- format YYYY-MM-DD
    hari        INTEGER,
    bulan       INTEGER,
    nama_bulan  TEXT,
    kuartal     INTEGER,
    tahun       INTEGER
);

CREATE TABLE IF NOT EXISTS dim_status (
    status_key   INTEGER PRIMARY KEY AUTOINCREMENT,
    nama_status  TEXT NOT NULL UNIQUE,
    kategori     TEXT                     -- 'Pembelian' / 'Cancelled' / 'Retur'
);

-- ===================== FAKTA =====================
CREATE TABLE IF NOT EXISTS fact_transaksi (
    transaksi_id        TEXT PRIMARY KEY, -- ID Sales Invoice
    customer_key        INTEGER NOT NULL,
    waktu_key           INTEGER NOT NULL,
    status_key          INTEGER NOT NULL,
    grand_total         REAL NOT NULL,
    is_valid            INTEGER NOT NULL, -- 1 = dipakai RFM, 0 = tidak
    alasan_tidak_valid  TEXT,
    FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
    FOREIGN KEY (waktu_key)    REFERENCES dim_waktu(waktu_key),
    FOREIGN KEY (status_key)   REFERENCES dim_status(status_key)
);

-- ===================== HASIL ANALISIS =====================
CREATE TABLE IF NOT EXISTS dim_cluster (
    cluster_id       INTEGER PRIMARY KEY,
    label            TEXT,
    deskripsi        TEXT,
    jumlah_customer  INTEGER,
    rata_recency     REAL,
    rata_frequency   REAL,
    rata_monetary    REAL
);

CREATE TABLE IF NOT EXISTS rfm_customer (
    customer_key  INTEGER PRIMARY KEY,
    recency       INTEGER,
    frequency     INTEGER,
    monetary      REAL,
    z_recency     REAL,
    z_frequency   REAL,
    z_monetary    REAL,
    cluster_id    INTEGER,
    FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
    FOREIGN KEY (cluster_id)   REFERENCES dim_cluster(cluster_id)
);

CREATE TABLE IF NOT EXISTS evaluasi_k (
    k           INTEGER PRIMARY KEY,
    wcss        REAL,
    silhouette  REAL,
    dipilih     INTEGER DEFAULT 0          -- 1 = K yang dipakai
);

-- ===================== SISTEM =====================
CREATE TABLE IF NOT EXISTS pengguna (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    username       TEXT NOT NULL UNIQUE,
    password_hash  TEXT NOT NULL,
    salt           TEXT NOT NULL,
    nama           TEXT,
    role           TEXT NOT NULL CHECK (role IN ('admin', 'pimpinan'))
);
"""


def get_koneksi():
    """Membuka koneksi ke file SQLite."""
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def inisialisasi_database():
    """Membuat semua tabel (jika belum ada) dan akun awal."""
    # import di dalam fungsi supaya tidak terjadi import melingkar
    from auth import buat_akun_awal

    with get_koneksi() as conn:
        conn.executescript(SKEMA_SQL)
    buat_akun_awal()


def query_df(sql, params=None):
    """Menjalankan SELECT dan mengembalikan hasilnya sebagai DataFrame."""
    with get_koneksi() as conn:
        return pd.read_sql_query(sql, conn, params=params or ())


def ada_data(nama_tabel):
    """True jika tabel sudah berisi minimal 1 baris."""
    hasil = query_df(f"SELECT COUNT(*) AS n FROM {nama_tabel}")
    return int(hasil["n"].iloc[0]) > 0
