import io
import os
import sys
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data_loader import (
    DataValidationError,
    filter_movements,
    filter_transactions,
    load_and_validate_forecasts,
    load_and_validate_movements,
    load_and_validate_transactions,
    load_default_datasets,
    load_views_from_database,
)


class TestDashboardDataLoader(unittest.TestCase):
    def test_load_default_datasets_valid(self):
        tx, mov, fc = load_default_datasets()
        self.assertGreater(len(tx), 0)
        self.assertGreater(len(mov), 0)
        self.assertEqual(len(fc), 155)

    def test_reject_empty_csv(self):
        with self.assertRaises(DataValidationError) as ctx:
            load_and_validate_transactions(io.StringIO(""))
        self.assertIn("kosong", str(ctx.exception).lower())

        with self.assertRaises(DataValidationError) as ctx2:
            load_and_validate_movements(io.StringIO("movement_kode,waktu,product_kode,type,qty\n"))
        self.assertIn("0 baris", str(ctx2.exception).lower())

    def test_reject_wrong_columns(self):
        bad_tx = io.StringIO("waktu,produk,qty\n2026-11-22 08:00:00+07,Dada Atas,2\n")
        with self.assertRaises(DataValidationError) as ctx:
            load_and_validate_transactions(bad_tx)
        self.assertIn("Kolom wajib transaksi tidak lengkap", str(ctx.exception))

        bad_mov = io.StringIO("waktu,product_kode,qty\n2026-11-22 08:00:00+07,ayam-dada-atas,2\n")
        with self.assertRaises(DataValidationError) as ctx2:
            load_and_validate_movements(bad_mov)
        self.assertIn("Kolom wajib mutasi stok tidak lengkap", str(ctx2.exception))

        bad_fc = io.StringIO("forecast_date,predicted_qty\n2026-12-01,10\n")
        with self.assertRaises(DataValidationError) as ctx3:
            load_and_validate_forecasts(bad_fc)
        self.assertIn("Kolom wajib prediksi stok tidak lengkap", str(ctx3.exception))

    def test_reject_negative_or_zero_values(self):
        neg_qty_tx = io.StringIO(
            "transaction_kode,waktu,item_kode,product_kode,produk,qty,harga_satuan,subtotal,channel,payment_method,status\n"
            "TRX-1,2026-11-22 08:00:00+07,TRX-1-1,ayam-dada-atas,Dada Atas,-1,12000,12000,offline,tunai,confirmed\n"
        )
        with self.assertRaises(DataValidationError) as ctx:
            load_and_validate_transactions(neg_qty_tx)
        self.assertIn("qty", str(ctx.exception).lower())

        neg_sub_tx = io.StringIO(
            "transaction_kode,waktu,item_kode,product_kode,produk,qty,harga_satuan,subtotal,channel,payment_method,status\n"
            "TRX-1,2026-11-22 08:00:00+07,TRX-1-1,ayam-dada-atas,Dada Atas,1,12000,-500,offline,tunai,confirmed\n"
        )
        with self.assertRaises(DataValidationError) as ctx2:
            load_and_validate_transactions(neg_sub_tx)
        self.assertIn("negatif", str(ctx2.exception).lower())

    def test_filters_period_cut_and_channel(self):
        tx, mov, _ = load_default_datasets()
        tx_f = filter_transactions(
            tx,
            start_date=date(2026, 11, 22),
            end_date=date(2026, 11, 22),
            selected_cuts=["ayam-dada-atas"],
            selected_channels=["offline"],
            include_dummy=True,
        )
        self.assertTrue((tx_f["tanggal"] == date(2026, 11, 22)).all())
        self.assertTrue((tx_f["channel"] == "offline").all())
        cuts_in_tx = set(tx_f["product_kode"].unique()) & {"ayam-dada-atas", "ayam-paha-atas", "ayam-sayap", "ayam-paha-bwh", "ayam-dada-bwh"}
        self.assertEqual(cuts_in_tx, {"ayam-dada-atas"})
        pkgs_in_tx = {p for p in tx_f["product_kode"].unique() if str(p).startswith("pkt-")}
        self.assertTrue(pkgs_in_tx.issubset({"pkt-besar-dada"}))

        mov_f = filter_movements(
            mov,
            start_date=date(2026, 11, 22),
            end_date=date(2026, 11, 22),
            selected_cuts=["ayam-dada-atas"],
            include_dummy=True,
        )
        self.assertTrue((mov_f["tanggal"] == date(2026, 11, 22)).all())

    def test_reject_empty_db_url(self):
        with self.assertRaises(DataValidationError) as ctx:
            load_views_from_database("")
        self.assertIn("DS_DATABASE_URL", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
