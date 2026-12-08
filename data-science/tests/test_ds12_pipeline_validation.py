"""
Suite Pengujian Pipeline Data End-to-End (DS-12).

Menguji seluruh pipeline Data Science dengan:
A. Sampel Normal:
   1. Output pipeline (loader + filter dasbor DS-09) dibandingkan dengan hitungan manual
      (modul csv, tanpa pandas) pada seed 22 Nov (DS-03) & dataset 1 bulan (DS-07):
      total omzet, jumlah transaksi, potongan terjual, sisa stok per potongan per lokasi,
      serta jam sibuk goreng dan jual per jam. Filter kanal & tanggal ikut diuji.
   2. Anti-leakage split berbasis waktu pada model prediksi stok (DS-08).
   3. Anti-leakage group_id, deduplikasi teks, & 100% test manual pada dataset teks (DS-05 & DS-06).
B. Sampel Bermasalah:
   1. Penolakan stok/qty negatif (<= 0), harga/subtotal negatif, dan subtotal != qty x harga.
   2. Penolakan nilai null/kosong (missing value) pada kolom wajib, file kosong, dan kolom hilang.
   3. Penolakan nilai prediksi negatif atau tanggal tidak valid.
   4. Deteksi mutasi kronologis tidak sah yang menyebabkan saldo etalase negatif.
"""

import csv
import io
import os
import re
import string
import sys
import unittest
from collections import defaultdict

import pandas as pd

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
DS_DIR = os.path.dirname(TESTS_DIR)
DATASETS_DIR = os.path.join(DS_DIR, 'datasets')
SCRIPTS_DIR = os.path.join(DS_DIR, 'scripts')
DASHBOARD_DIR = os.path.join(DS_DIR, 'dashboard')

sys.path.insert(0, SCRIPTS_DIR)
sys.path.insert(0, DASHBOARD_DIR)

from data_loader import (
    DataValidationError,
    filter_movements,
    filter_transactions,
    load_and_validate_forecasts,
    load_and_validate_movements,
    load_and_validate_transactions,
)
from predict_stock_daily import CHICKEN_CUTS, build_daily_dataset, evaluate_models

# Catatan: di 0011_views.sql (v_stock_reconciliation), saldo hanya bergerak untuk tipe berikut;
# alokasi_perkedel hanya dicatat.
LEDGER_TYPES = {'masuk', 'goreng', 'jual', 'sisa_ke_perkedel', 'produksi_perkedel', 'koreksi'}


def _norm_text(text: str) -> str:
    t = text.lower().translate(str.maketrans('', '', string.punctuation))
    return re.sub(r'\s+', ' ', t).strip()


def _read_rows(path: str) -> list[dict]:
    with open(path, encoding='utf-8') as f:
        return list(csv.DictReader(f))


# ------------------------------------------------------------------------------
# Hitungan manual: hanya modul csv + aritmetika biasa, tanpa pandas dan tanpa
# fungsi pipeline, supaya menjadi pembanding yang independen.
# ------------------------------------------------------------------------------
def _manual_tx_summary(rows: list[dict], channels=None, date_from=None, date_to=None) -> dict:
    """Omzet, jumlah transaksi, potongan terjual, dan penjualan per jam (WIB)."""
    omzet = 0
    trx = set()
    per_cut = defaultdict(int)
    sell_per_hour = defaultdict(int)
    for r in rows:
        tanggal = r['waktu'][:10]  # waktu ditulis dengan offset +07, jadi 10 karakter pertama = tanggal WIB
        if channels and r['channel'] not in channels:
            continue
        if date_from and tanggal < date_from:
            continue
        if date_to and tanggal > date_to:
            continue
        omzet += round(float(r['subtotal']))
        trx.add(r['transaction_kode'])
        if r['product_kode'] in CHICKEN_CUTS:
            per_cut[r['product_kode']] += int(r['qty'])
            sell_per_hour[int(r['waktu'][11:13])] += int(r['qty'])
    return {
        'omzet': omzet,
        'transaksi': len(trx),
        'per_cut': dict(per_cut),
        'sell_per_hour': dict(sell_per_hour),
    }


def _manual_fry_per_hour(mov_rows: list[dict]) -> dict:
    out = defaultdict(int)
    for m in mov_rows:
        if m['type'] == 'goreng' and m['product_kode'] in CHICKEN_CUTS:
            out[int(m['waktu'][11:13])] += int(m['qty'])
    return dict(out)


def _manual_ledger_check(mov_rows: list[dict]) -> dict:
    """Saldo akhir per (produk, lokasi); gagal jika saldo pernah negatif secara kronologis."""
    balances = defaultdict(int)
    for m in sorted(mov_rows, key=lambda r: r['waktu']):  # sort stabil: urutan file dipakai untuk waktu yang sama
        if m['type'] not in LEDGER_TYPES:
            continue
        p = m['product_kode']
        q = int(m['qty'])
        if q <= 0:
            raise AssertionError(f"Qty mutasi harus > 0: {m}")
        if m['from_location']:
            balances[(p, m['from_location'])] -= q
            if balances[(p, m['from_location'])] < 0:
                raise AssertionError(
                    f"Saldo negatif pada {m['waktu']} {(p, m['from_location'])}: {balances[(p, m['from_location'])]}"
                )
        if m['to_location']:
            balances[(p, m['to_location'])] += q
    return dict(balances)


# ------------------------------------------------------------------------------
# Sisi pipeline: loader + filter dasbor (data_loader.py) dan agregasi yang sama
# dengan KPI / grafik di dashboard/app.py.
# ------------------------------------------------------------------------------
def _pipeline_tx_summary(tx_f: pd.DataFrame) -> dict:
    leaf = tx_f[tx_f['product_kode'].isin(CHICKEN_CUTS)]
    return {
        'omzet': round(float(tx_f['subtotal'].sum())),
        'transaksi': int(tx_f['transaction_kode'].nunique()),
        'per_cut': {k: int(v) for k, v in leaf.groupby('product_kode')['qty'].sum().items()},
        'sell_per_hour': {int(k): int(v) for k, v in leaf.groupby('jam')['qty'].sum().items()},
    }


def _pipeline_fry_per_hour(mov_f: pd.DataFrame) -> dict:
    fry = mov_f[(mov_f['type'] == 'goreng') & (mov_f['product_kode'].isin(CHICKEN_CUTS))]
    return {int(k): int(v) for k, v in fry.groupby('jam')['qty'].sum().items()}


def _pipeline_balances(mov_df: pd.DataFrame) -> dict:
    """Saldo akhir dengan cara yang sama seperti v_stock_reconciliation (masuk ke lokasi - keluar dari lokasi)."""
    led = mov_df[mov_df['type'].isin(LEDGER_TYPES)]
    masuk = led.dropna(subset=['to_location']).groupby(['product_kode', 'to_location'])['qty'].sum()
    keluar = led.dropna(subset=['from_location']).groupby(['product_kode', 'from_location'])['qty'].sum()
    masuk.index.names = keluar.index.names = ['product_kode', 'location']
    saldo = masuk.sub(keluar, fill_value=0)
    return {(p, loc): int(v) for (p, loc), v in saldo.items()}


def _full_range(tx_df: pd.DataFrame):
    return tx_df['tanggal'].min(), tx_df['tanggal'].max()


class TestDS12PipelineNormal(unittest.TestCase):
    """Pengujian sampel normal: output pipeline (loader + filter dasbor) 100% sama dengan hitungan manual."""

    def _assert_pipeline_matches_manual(self, tx_path: str, mov_path: str):
        tx_rows, mov_rows = _read_rows(tx_path), _read_rows(mov_path)
        tx_df = load_and_validate_transactions(tx_path)
        mov_df = load_and_validate_movements(mov_path)
        start, end = _full_range(tx_df)
        tx_f = filter_transactions(tx_df, start, end)
        mov_f = filter_movements(mov_df, start, end)

        # Omzet, jumlah transaksi, potongan terjual, dan jam sibuk jual
        manual = _manual_tx_summary(tx_rows)
        self.assertEqual(_pipeline_tx_summary(tx_f), manual)

        # Jam sibuk goreng: seluruh jam, bukan hanya puncaknya
        manual_fry = _manual_fry_per_hour(mov_rows)
        self.assertEqual(_pipeline_fry_per_hour(mov_f), manual_fry)

        # Sisa stok per potongan per lokasi
        manual_bal = _manual_ledger_check(mov_rows)
        pipe_bal = _pipeline_balances(mov_df)
        self.assertEqual(
            {k: v for k, v in pipe_bal.items() if v != 0},
            {k: v for k, v in manual_bal.items() if v != 0},
        )
        for cut in CHICKEN_CUTS:
            self.assertEqual(manual_bal.get((cut, 'etalase'), 0), 0, f"Etalase {cut} saat tutup harus 0")
            self.assertGreaterEqual(manual_bal.get((cut, 'freezer'), 0), 0)

        # Anak paket berharga 0 agar omzet tidak dihitung ganda
        children = [r for r in tx_rows if r.get('parent_item_kode')]
        self.assertTrue(children)
        self.assertTrue(all(round(float(r['subtotal'])) == 0 for r in children))
        return manual, manual_fry, manual_bal

    def test_seed_22nov_manual_reconciliation(self):
        manual, manual_fry, _ = self._assert_pipeline_matches_manual(
            os.path.join(DATASETS_DIR, 'transactions_20261122.csv'),
            os.path.join(DATASETS_DIR, 'stock_movements_20261122.csv'),
        )
        # Angka acuan DS-03: 796 potong ayam terjual pada 22 Nov
        self.assertEqual(manual['per_cut'], {
            'ayam-dada-atas': 125,
            'ayam-paha-atas': 133,
            'ayam-sayap': 94,
            'ayam-paha-bwh': 226,
            'ayam-dada-bwh': 218,
        })
        self.assertEqual(max(manual_fry, key=manual_fry.get), 10)  # kloter goreng terbesar jam 10:xx

    def test_monthly_dataset_manual_reconciliation(self):
        tx_path = os.path.join(DATASETS_DIR, 'transactions_202611_month.csv')
        manual, manual_fry, _ = self._assert_pipeline_matches_manual(
            tx_path, os.path.join(DATASETS_DIR, 'stock_movements_202611_month.csv'),
        )
        # Angka acuan EDA DS-07 / KPI dasbor DS-09
        self.assertEqual(manual['omzet'], 206_933_250)
        self.assertEqual(manual['transaksi'], 10_541)
        self.assertEqual(sum(manual['per_cut'].values()), 18_416)
        # Tidak ada penjualan di luar jam operasional 08.00-20.00 WIB
        self.assertTrue(all(8 <= h <= 20 for h in manual['sell_per_hour']))
        self.assertEqual(max(manual_fry, key=manual_fry.get), 10)  # kloter goreng terbesar jam 10:xx
        self.assertEqual(max(manual['sell_per_hour'], key=manual['sell_per_hour'].get), 11)  # puncak jual 11:xx

    def test_dashboard_filters_match_manual(self):
        tx_path = os.path.join(DATASETS_DIR, 'transactions_202611_month.csv')
        tx_rows = _read_rows(tx_path)
        tx_df = load_and_validate_transactions(tx_path)
        start, end = _full_range(tx_df)

        # Filter kanal
        ojol = _pipeline_tx_summary(filter_transactions(tx_df, start, end, selected_channels=['ojol']))
        self.assertEqual(ojol, _manual_tx_summary(tx_rows, channels={'ojol'}))
        self.assertEqual((ojol['omzet'], ojol['transaksi']), (52_263_000, 2_700))

        # Filter tanggal (satu hari, batas tanggal WIB)
        d = pd.Timestamp('2026-11-22').date()
        one_day = _pipeline_tx_summary(filter_transactions(tx_df, d, d))
        self.assertEqual(one_day, _manual_tx_summary(tx_rows, date_from='2026-11-22', date_to='2026-11-22'))

        # Dummy dimatikan: semua baris dummy, jadi hasilnya kosong
        self.assertTrue(filter_transactions(tx_df, start, end, include_dummy=False).empty)

    def test_ds08_time_split_no_leakage(self):
        tx_path = os.path.join(DATASETS_DIR, 'transactions_202611_month.csv')
        df = build_daily_dataset(tx_path)
        _, train_df, test_df, _, _ = evaluate_models(df)

        # Train dan test terpisah ketat berbasis waktu
        self.assertLess(train_df['tanggal'].max(), test_df['tanggal'].min())
        self.assertEqual(len(train_df), 80)
        self.assertEqual(len(test_df), 35)

        # Pastikan lag_1 di hari pertama test sama dengan actual_qty hari terakhir train per potongan
        last_train_date = train_df['tanggal'].max()
        first_test_date = test_df['tanggal'].min()
        for cut in CHICKEN_CUTS:
            tr_val = float(train_df[(train_df['tanggal'] == last_train_date) & (train_df['product_kode'] == cut)]['actual_qty'].iloc[0])
            te_lag1 = float(test_df[(test_df['tanggal'] == first_test_date) & (test_df['product_kode'] == cut)]['lag_1'].iloc[0])
            self.assertEqual(tr_val, te_lag1)

        # Seluruh fitur lag/rolling hanya memakai hari sebelumnya (shift(1)), tidak memakai actual hari itu
        for cut in CHICKEN_CUTS:
            g = df[df['product_kode'] == cut].sort_values('tanggal').reset_index(drop=True)
            prev = g['actual_qty'].shift(1)
            ok = g['lag_1'].notna()
            self.assertTrue((g.loc[ok, 'lag_1'] == prev[ok]).all(), f"lag_1 {cut} tidak sama dengan actual hari sebelumnya")
            roll3 = g['actual_qty'].shift(1).rolling(3).mean()
            ok3 = g['rolling_mean_3'].notna()
            self.assertTrue(((g.loc[ok3, 'rolling_mean_3'] - roll3[ok3]).abs() < 1e-9).all(), f"rolling_mean_3 {cut} bocor")

    def test_text_datasets_no_leakage_and_manual_test(self):
        # DS-05 Intent
        intent_files = ['intent_train.csv', 'intent_val.csv', 'intent_test.csv']
        groups_per_file = {}
        norms_per_file = {}
        for fn in intent_files:
            with open(os.path.join(DATASETS_DIR, fn), encoding='utf-8') as f:
                rows = list(csv.DictReader(f))
            groups_per_file[fn] = {r['group_id'] for r in rows}
            norms_per_file[fn] = {_norm_text(r['text']) for r in rows}
            if fn == 'intent_test.csv':
                self.assertEqual({r['source'] for r in rows}, {'manual'})

        self.assertFalse(groups_per_file['intent_train.csv'] & groups_per_file['intent_val.csv'])
        self.assertFalse(groups_per_file['intent_train.csv'] & groups_per_file['intent_test.csv'])
        self.assertFalse(groups_per_file['intent_val.csv'] & groups_per_file['intent_test.csv'])
        self.assertFalse(norms_per_file['intent_train.csv'] & norms_per_file['intent_val.csv'])
        self.assertFalse(norms_per_file['intent_train.csv'] & norms_per_file['intent_test.csv'])

        # DS-06 Sentimen
        sen_norms = {}
        for fn in ['sentiment_train.csv', 'sentiment_val.csv', 'sentiment_test.csv']:
            with open(os.path.join(DATASETS_DIR, fn), encoding='utf-8') as f:
                rows = list(csv.DictReader(f))
            sen_norms[fn] = {_norm_text(r['text']) for r in rows}
            if fn == 'sentiment_test.csv':
                self.assertEqual({r['source'] for r in rows}, {'manual'})
        self.assertFalse(sen_norms['sentiment_train.csv'] & sen_norms['sentiment_val.csv'])
        self.assertFalse(sen_norms['sentiment_train.csv'] & sen_norms['sentiment_test.csv'])
        self.assertFalse(sen_norms['sentiment_val.csv'] & sen_norms['sentiment_test.csv'])


class TestDS12PipelineCorruptData(unittest.TestCase):
    """Pengujian sampel bermasalah: stok negatif, null, kolom salah, & mutasi invalid wajib ditolak."""

    def test_reject_negative_stock_and_qty(self):
        neg_tx = io.StringIO(
            "transaction_kode,waktu,item_kode,product_kode,produk,qty,harga_satuan,subtotal,channel,payment_method,status\n"
            "TRX-1,2026-11-22 09:00:00+07,TRX-1-1,ayam-dada-atas,Dada Atas,-3,12000,36000,offline,tunai,confirmed\n"
        )
        with self.assertRaises(DataValidationError):
            load_and_validate_transactions(neg_tx)

        zero_mov = io.StringIO(
            "movement_kode,waktu,product_kode,type,qty\n"
            "MOV-1,2026-11-22 09:00:00+07,ayam-dada-atas,goreng,0\n"
        )
        with self.assertRaises(DataValidationError):
            load_and_validate_movements(zero_mov)

        neg_mov = io.StringIO(
            "movement_kode,waktu,product_kode,type,qty\n"
            "MOV-1,2026-11-22 09:00:00+07,ayam-dada-atas,masuk,-10\n"
        )
        with self.assertRaises(DataValidationError):
            load_and_validate_movements(neg_mov)

    def test_reject_wrong_subtotal_and_negative_price(self):
        header = "transaction_kode,waktu,item_kode,product_kode,produk,qty,harga_satuan,subtotal,channel,payment_method,status\n"
        wrong_subtotal = io.StringIO(header + "TRX-1,2026-11-22 09:00:00+07,TRX-1-1,ayam-dada-atas,Dada Atas,2,12000,99999,offline,tunai,confirmed\n")
        with self.assertRaises(DataValidationError):
            load_and_validate_transactions(wrong_subtotal)

        neg_price = io.StringIO(header + "TRX-1,2026-11-22 09:00:00+07,TRX-1-1,ayam-dada-atas,Dada Atas,1,-12000,0,offline,tunai,confirmed\n")
        with self.assertRaises(DataValidationError):
            load_and_validate_transactions(neg_price)

        null_qty = io.StringIO(header + "TRX-1,2026-11-22 09:00:00+07,TRX-1-1,ayam-dada-atas,Dada Atas,,12000,12000,offline,tunai,confirmed\n")
        with self.assertRaises(DataValidationError):
            load_and_validate_transactions(null_qty)

        # Anak paket (harga 0, subtotal 0) tetap lolos
        child = io.StringIO(header + "TRX-1,2026-11-22 09:00:00+07,TRX-1-2,ayam-dada-atas,Dada Atas,1,0,0,offline,tunai,confirmed\n")
        self.assertEqual(len(load_and_validate_transactions(child)), 1)

    def test_reject_null_and_missing_columns(self):
        null_tx = io.StringIO(
            "transaction_kode,waktu,item_kode,product_kode,produk,qty,harga_satuan,subtotal,channel,payment_method,status\n"
            "TRX-1,2026-11-22 09:00:00+07,TRX-1-1,,Dada Atas,1,12000,12000,offline,tunai,confirmed\n"
        )
        with self.assertRaises(DataValidationError):
            load_and_validate_transactions(null_tx)

        null_mov = io.StringIO(
            "movement_kode,waktu,product_kode,type,qty\n"
            "MOV-1,,ayam-dada-atas,goreng,5\n"
        )
        with self.assertRaises(DataValidationError):
            load_and_validate_movements(null_mov)

        with self.assertRaises(DataValidationError):
            load_and_validate_transactions(io.StringIO(""))

        with self.assertRaises(DataValidationError):
            load_and_validate_movements(io.StringIO("waktu,qty\n2026-11-22 09:00:00+07,5\n"))

    def test_reject_negative_forecast_and_bad_date(self):
        neg_fc = io.StringIO("forecast_date,product_kode,predicted_qty,model_version\n2026-12-01,ayam-dada-atas,-2.0,ridge-v1\n")
        with self.assertRaises(DataValidationError):
            load_and_validate_forecasts(neg_fc)

        bad_date_fc = io.StringIO("forecast_date,product_kode,predicted_qty,model_version\nbukan-tanggal,ayam-dada-atas,10.0,ridge-v1\n")
        with self.assertRaises(DataValidationError):
            load_and_validate_forecasts(bad_date_fc)

    def test_detect_negative_etalase_balance_in_ledger(self):
        bad_movs = [
            {'waktu': '2026-11-22 07:30:00+07', 'product_kode': 'ayam-dada-atas', 'type': 'goreng', 'from_location': 'freezer', 'to_location': 'etalase', 'qty': '5'},
            {'waktu': '2026-11-22 09:00:00+07', 'product_kode': 'ayam-dada-atas', 'type': 'jual', 'from_location': 'etalase', 'to_location': '', 'qty': '10'},
        ]
        with self.assertRaises(AssertionError):
            _manual_ledger_check(bad_movs)


if __name__ == '__main__':
    unittest.main()
