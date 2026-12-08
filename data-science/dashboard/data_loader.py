"""
Modul pemuat & pemvalidasi data untuk dasbor analitik Streamlit (DS-09).

Mendukung 3 sumber data:
1. Dataset dummy bawaan (transactions_202611_month.csv, stock_movements_202611_month.csv, stock_forecasts_202612_w1.csv).
2. Unggahan file CSV dengan validasi ketat (menolak file kosong, kolom hilang/salah, atau nilai negatif).
3. Koneksi database PostgreSQL/Supabase via DS_DATABASE_URL (membaca view v_* dan tabel stock_forecasts).
"""

import os
from typing import IO, Optional
import pandas as pd

DASHBOARD_DIR = os.path.dirname(os.path.abspath(__file__))
DS_DIR = os.path.dirname(DASHBOARD_DIR)
DATASETS_DIR = os.path.join(DS_DIR, 'datasets')

CHICKEN_CUTS = ['ayam-dada-atas', 'ayam-paha-atas', 'ayam-sayap', 'ayam-paha-bwh', 'ayam-dada-bwh']
CUT_NAMES = {
    'ayam-dada-atas': 'Dada Atas',
    'ayam-paha-atas': 'Paha Atas',
    'ayam-sayap': 'Sayap',
    'ayam-paha-bwh': 'Paha Bawah',
    'ayam-dada-bwh': 'Dada Bawah',
}
PAKET_CUT_MAP = {
    'pkt-besar-dada': 'ayam-dada-atas',
    'pkt-besar-paha': 'ayam-paha-atas',
    'pkt-hemat-pahabwh': 'ayam-paha-bwh',
    'pkt-hemat-dadabwh': 'ayam-dada-bwh',
    'pkt-sayap': 'ayam-sayap',
}

REQUIRED_TX_COLS = {
    'transaction_kode', 'waktu', 'item_kode', 'product_kode', 'produk',
    'qty', 'harga_satuan', 'subtotal', 'channel', 'payment_method', 'status'
}

REQUIRED_MOV_COLS = {
    'movement_kode', 'waktu', 'product_kode', 'type', 'qty'
}

REQUIRED_FORECAST_COLS = {
    'forecast_date', 'product_kode', 'predicted_qty', 'model_version'
}


class DataValidationError(ValueError):
    """Error validasi skema atau isi dataset yang ditampilkan jelas ke pengguna."""


def _read_csv_safe(source: str | IO[bytes], label: str) -> pd.DataFrame:
    """Membaca CSV dan memastikan file tidak kosong atau rusak."""
    try:
        df = pd.read_csv(source)
    except pd.errors.EmptyDataError as exc:
        raise DataValidationError(f"File {label} kosong (tidak memiliki header atau baris data).") from exc
    except Exception as exc:
        raise DataValidationError(f"File {label} gagal dibaca sebagai CSV yang valid: {exc}") from exc

    if df.empty or len(df.columns) == 0:
        raise DataValidationError(f"File {label} tidak memiliki baris data (0 baris).")
    return df


def load_and_validate_transactions(source: str | IO[bytes]) -> pd.DataFrame:
    """Memuat & memvalidasi CSV transaksi sesuai format docs/data-dictionary.md §3."""
    df = _read_csv_safe(source, "transaksi")
    missing_cols = sorted(REQUIRED_TX_COLS - set(df.columns))
    if missing_cols:
        raise DataValidationError(
            f"Kolom wajib transaksi tidak lengkap. Kolom yang hilang: {', '.join(missing_cols)}."
        )

    df = df.copy()
    if df[['transaction_kode', 'waktu', 'product_kode', 'qty', 'harga_satuan', 'subtotal']].isna().any().any():
        raise DataValidationError("File transaksi mengandung nilai kosong (missing value) pada kolom wajib.")

    df['waktu_dt'] = pd.to_datetime(df['waktu'], errors='coerce')
    if df['waktu_dt'].isna().any():
        raise DataValidationError("Kolom 'waktu' pada file transaksi mengandung format tanggal yang tidak valid.")

    df['qty'] = pd.to_numeric(df['qty'], errors='coerce')
    df['harga_satuan'] = pd.to_numeric(df['harga_satuan'], errors='coerce')
    df['subtotal'] = pd.to_numeric(df['subtotal'], errors='coerce')
    if df[['qty', 'harga_satuan', 'subtotal']].isna().any().any():
        raise DataValidationError("Kolom 'qty', 'harga_satuan', atau 'subtotal' pada file transaksi harus berupa angka.")
    if (df['qty'] <= 0).any():
        raise DataValidationError("Kolom 'qty' pada file transaksi tidak boleh <= 0.")
    if (df['harga_satuan'] < 0).any() or (df['subtotal'] < 0).any():
        raise DataValidationError("Kolom 'harga_satuan' dan 'subtotal' pada file transaksi tidak boleh negatif.")
    # Omzet dihitung dari subtotal, jadi subtotal wajib = qty x harga_satuan (anak paket: harga 0, subtotal 0).
    salah_hitung = (df['qty'] * df['harga_satuan'] - df['subtotal']).abs() > 0.5
    if salah_hitung.any():
        contoh = df.loc[salah_hitung, 'item_kode'].astype(str).head(3).tolist()
        raise DataValidationError(
            f"Kolom 'subtotal' tidak sama dengan qty x harga_satuan pada {int(salah_hitung.sum())} baris "
            f"(contoh item: {', '.join(contoh)})."
        )

    if 'is_dummy' not in df.columns:
        df['is_dummy'] = False
    else:
        df['is_dummy'] = df['is_dummy'].astype(str).str.upper().isin(['TRUE', '1', 'YES'])

    df['tanggal'] = df['waktu_dt'].dt.tz_localize(None).dt.date if df['waktu_dt'].dt.tz is None else df['waktu_dt'].dt.tz_convert('Asia/Jakarta').dt.date
    df['jam'] = df['waktu_dt'].dt.hour
    return df


def load_and_validate_movements(source: str | IO[bytes]) -> pd.DataFrame:
    """Memuat & memvalidasi CSV mutasi stok sesuai format docs/data-dictionary.md §4."""
    df = _read_csv_safe(source, "mutasi stok")
    missing_cols = sorted(REQUIRED_MOV_COLS - set(df.columns))
    if missing_cols:
        raise DataValidationError(
            f"Kolom wajib mutasi stok tidak lengkap. Kolom yang hilang: {', '.join(missing_cols)}."
        )

    df = df.copy()
    if df[['movement_kode', 'waktu', 'product_kode', 'type', 'qty']].isna().any().any():
        raise DataValidationError("File mutasi stok mengandung nilai kosong (missing value) pada kolom wajib.")

    df['waktu_dt'] = pd.to_datetime(df['waktu'], errors='coerce')
    if df['waktu_dt'].isna().any():
        raise DataValidationError("Kolom 'waktu' pada file mutasi stok mengandung format tanggal yang tidak valid.")

    df['qty'] = pd.to_numeric(df['qty'], errors='coerce')
    if df['qty'].isna().any():
        raise DataValidationError("Kolom 'qty' pada file mutasi stok harus berupa angka.")
    if (df['qty'] <= 0).any():
        raise DataValidationError("Kolom 'qty' pada file mutasi stok tidak boleh <= 0 (nilai mutlak).")

    if 'is_dummy' not in df.columns:
        df['is_dummy'] = False
    else:
        df['is_dummy'] = df['is_dummy'].astype(str).str.upper().isin(['TRUE', '1', 'YES'])

    df['tanggal'] = df['waktu_dt'].dt.tz_localize(None).dt.date if df['waktu_dt'].dt.tz is None else df['waktu_dt'].dt.tz_convert('Asia/Jakarta').dt.date
    df['jam'] = df['waktu_dt'].dt.hour
    return df


def load_and_validate_forecasts(source: str | IO[bytes]) -> pd.DataFrame:
    """Memuat & memvalidasi CSV hasil prediksi DS-08 (stock_forecasts)."""
    df = _read_csv_safe(source, "prediksi stok")
    missing_cols = sorted(REQUIRED_FORECAST_COLS - set(df.columns))
    if missing_cols:
        raise DataValidationError(
            f"Kolom wajib prediksi stok tidak lengkap. Kolom yang hilang: {', '.join(missing_cols)}."
        )
    df = df.copy()
    df['predicted_qty'] = pd.to_numeric(df['predicted_qty'], errors='coerce')
    if df['predicted_qty'].isna().any() or (df['predicted_qty'] < 0).any():
        raise DataValidationError("Kolom 'predicted_qty' pada file prediksi harus angka >= 0.")
    df['forecast_date'] = pd.to_datetime(df['forecast_date'], errors='coerce').dt.date
    if df['forecast_date'].isna().any():
        raise DataValidationError("Kolom 'forecast_date' mengandung tanggal yang tidak valid.")
    return df


def load_default_datasets() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Memuat dataset dummy bulanan DS-07 & hasil prediksi DS-08 dari data-science/datasets/."""
    tx_path = os.path.join(DATASETS_DIR, 'transactions_202611_month.csv')
    mov_path = os.path.join(DATASETS_DIR, 'stock_movements_202611_month.csv')
    fc_path = os.path.join(DATASETS_DIR, 'stock_forecasts_202612_w1.csv')
    return (
        load_and_validate_transactions(tx_path),
        load_and_validate_movements(mov_path),
        load_and_validate_forecasts(fc_path),
    )


def filter_transactions(
    tx_df: pd.DataFrame,
    start_date,
    end_date,
    selected_cuts: Optional[list[str]] = None,
    selected_channels: Optional[list[str]] = None,
    include_dummy: bool = True,
) -> pd.DataFrame:
    """Menyaring dataframe transaksi berdasarkan rentang tanggal, kanal, dummy, dan potongan ayam."""
    mask = (tx_df['tanggal'] >= start_date) & (tx_df['tanggal'] <= end_date)
    if not include_dummy:
        mask &= ~tx_df['is_dummy']
    if selected_channels:
        mask &= tx_df['channel'].isin(selected_channels)
    filtered = tx_df[mask].copy()
    if selected_cuts:
        # Saring potongan ayam dan induk paket yang relevan agar omzet paket tidak ikut terbawa saat potongan tidak dipilih
        allowed_pkgs = {pk for pk, cut in PAKET_CUT_MAP.items() if cut in selected_cuts}
        is_cut = filtered['product_kode'].isin(CHICKEN_CUTS)
        is_pkg = filtered['product_kode'].isin(PAKET_CUT_MAP.keys())
        filtered = filtered[
            (~is_cut & ~is_pkg)
            | (filtered['product_kode'].isin(selected_cuts))
            | (filtered['product_kode'].isin(allowed_pkgs))
        ]
    return filtered


def filter_movements(
    mov_df: pd.DataFrame,
    start_date,
    end_date,
    selected_cuts: Optional[list[str]] = None,
    include_dummy: bool = True,
) -> pd.DataFrame:
    """Menyaring dataframe mutasi stok berdasarkan rentang tanggal, dummy, dan potongan ayam."""
    mask = (mov_df['tanggal'] >= start_date) & (mov_df['tanggal'] <= end_date)
    if not include_dummy:
        mask &= ~mov_df['is_dummy']
    filtered = mov_df[mask].copy()
    if selected_cuts:
        filtered = filtered[
            (~filtered['product_kode'].isin(CHICKEN_CUTS)) | (filtered['product_kode'].isin(selected_cuts))
        ]
    return filtered


def load_views_from_database(db_url: str) -> dict[str, pd.DataFrame]:
    """
    Membaca 4 view analitik (v_daily_sales, v_hourly_sales, v_hourly_frying, v_perkedel_ratio)
    dari PostgreSQL/Supabase menggunakan DS_DATABASE_URL (role ds_reader).
    """
    if not db_url or not db_url.strip():
        raise DataValidationError("DS_DATABASE_URL kosong. Isi connection string PostgreSQL terlebih dahulu.")
    try:
        import psycopg
    except ImportError as exc:
        raise DataValidationError(
            "Driver 'psycopg' belum terpasang. Jalankan: pip install psycopg[binary]"
        ) from exc

    views = {}
    queries = {
        'v_daily_sales': "SELECT tanggal, jumlah_transaksi, total_omzet, is_dummy FROM v_daily_sales ORDER BY tanggal;",
        'v_hourly_sales': "SELECT tanggal, jam, product_id, qty, omzet, is_dummy FROM v_hourly_sales ORDER BY tanggal, jam;",
        'v_hourly_frying': "SELECT tanggal, jam, product_id, qty_goreng, is_dummy FROM v_hourly_frying ORDER BY tanggal, jam;",
        'v_perkedel_ratio': (
            "SELECT tanggal, qty_alokasi_potong, qty_sisa_tutup, qty_produksi_perkedel, is_dummy "
            "FROM v_perkedel_ratio ORDER BY tanggal;"
        ),
    }
    try:
        with psycopg.connect(db_url.strip(), connect_timeout=5) as conn:
            for name, sql in queries.items():
                views[name] = pd.read_sql_query(sql, conn)
    except Exception as exc:
        raise DataValidationError(f"Gagal mengambil data dari database: {exc}") from exc
    return views
