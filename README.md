# Dashboard BI Segmentasi Customer (RFM + K-Means)

Python · Streamlit · SQLite · pandas · scikit-learn · Plotly

## Struktur folder

```
dashboard_bi_rfm/
├── app.py                 # titik masuk: login + menu per role
├── config.py              # semua pengaturan (nama kolom, status, tanggal acuan, K, akun awal)
├── database.py            # SQLite (star schema)
├── auth.py                # login & pengguna
├── etl.py                 # tahap ETL
├── analisis.py            # RFM, Z-Score, Elbow, Silhouette, K-Means, label
├── requirements.txt       # daftar library
├── .gitignore             # file yang tidak ikut di-upload ke GitHub
├── .streamlit/
│   └── config.toml        # tema tampilan & batas ukuran upload
├── data/
│   └── bi_segmentasi.db   # dibuat otomatis saat aplikasi pertama jalan
└── halaman/               # 1 file = 1 menu dashboard
    ├── __init__.py        # penanda folder sebagai package Python
    ├── komponen.py        # fungsi bantu (format Rupiah, warna cluster, dll.)
    ├── overview.py        # KPI, tren penjualan, status, profil cluster
    ├── analisis_cluster.py# Elbow, Silhouette, sebaran 3D, boxplot R/F/M
    ├── profil_cluster.py  # detail per cluster: RFM, Customer Type, Territory
    ├── data_customer.py   # tabel customer + filter + unduh CSV
    ├── admin_proses.py    # [Admin] unggah Excel, ETL, hitung RFM & evaluasi K
    ├── admin_label.py     # [Admin] pilih K, jalankan K-Means, edit label
    └── akun.py            # ganti password & kelola pengguna
```

## Menjalankan (ringkas)

```bash
pip install -r requirements.txt
streamlit run app.py
```

Akun awal: `admin / admin123` dan `pimpinan / pimpinan123` — ganti setelah login.

Alur Admin: **Unggah Data & Proses Segmentasi** (Langkah 1 ETL → Langkah 2 RFM & evaluasi K)
→ **Evaluasi K & Label Cluster** (pilih K → Jalankan K-Means → simpan label).

## Menyesuaikan dengan data asli

Buka `config.py`: sesuaikan nama sheet/kolom (`KOLOM_INVOICE`, `KOLOM_CUSTOMER`) dan
teks status tidak valid (`STATUS_CANCELLED`, `STATUS_RETUR`) persis seperti di ekspor Frappe.
