# Seed akun

Akun yang dibutuhkan agar impor seed DS-03 punya nilai sah untuk `kasir_id`, `created_by`, dan `opened_by`/`closed_by` (lihat `docs/database-schema.md` §9.6):

| Email | Role |
| --- | --- |
| `kasir-seed@madani.local` | `kasir` |
| `staf_dapur-seed@madani.local` | `staf_dapur` |
| `owner-seed@madani.local` | `owner` |

Cara menjalankan (setelah FS-04 menyiapkan backend dan `@supabase/supabase-js` terpasang):

```bash
SUPABASE_URL=... SUPABASE_SERVICE_KEY=... SEED_PASSWORD=... node backend/supabase/seed/seed_users.mjs
```

Script memakai Supabase Admin API (`auth.admin.createUser`) lalu `upsert` baris `profiles` dengan `id = auth.users.id`. Kalau akun sudah ada, script memakai akun itu dan memperbarui `profiles`-nya.

Aturan:

- `SEED_PASSWORD` dan `SUPABASE_SERVICE_KEY` **tidak boleh** di-commit; pakai environment.
- Nonaktifkan (`is_active = false`) akun seed sebelum demo ke mitra. Akun seed yang sudah punya riwayat transaksi tidak dapat dihapus.
- Jalankan **sebelum** impor DS-03, bukan sesudah.

## Impor data demo November

`seed_demo_november.mjs` mengimpor `data-science/datasets/transactions_202611_month.csv` dan `stock_movements_202611_month.csv` ke project demo.

```bash
# dari root repo; butuh SUPABASE_URL dan SUPABASE_SERVICE_KEY (backend/.env)
node backend/supabase/seed/seed_demo_november.mjs            # dry-run
node backend/supabase/seed/seed_demo_november.mjs --apply    # tulis, hanya sekali
```

- Jalankan `seed_users.mjs` lebih dulu; importer memetakan `kasir-seed`, `staf_dapur-seed`, dan `owner-seed` ke profil.
- **Impor hanya sekali jalan.** Jika baris bertanda `seed:202611` sudah ada, script berhenti tanpa menulis. Tidak ada `--force`: `stock_movements` bersifat append-only, sehingga penghapusan ledger untuk mengulang akan ditolak trigger. Untuk mengulang, reset project demo dari backup, lalu jalankan `--apply` lagi.
- Importer tidak memanggil fungsi saldo. `stock_balances` dibandingkan sebelum/sesudah dan harus tetap sama.
- Hasil 14 Des 2026: 10.541 transaksi, 20.130 item, 19.780 movement, 30 closing session, omzet November Rp206.933.250.
- **Rekonsiliasi:** karena saldo Desember sengaja tidak diubah, `v_stock_reconciliation` yang masih menghitung seluruh ledger (termasuk dummy) menunjukkan **18 dari 24** pasangan produk/lokasi berselisih. Ini wajar untuk seed historis, bukan bug operasional. Perbaikan view agar hanya menghitung movement non-dummy direncanakan di PR terpisah.
- Data seed hanya sampai 30 November 2026. Laporan **7 hari terakhir** bisa kosong dari data dummy; gunakan periode **30 hari** saat demo.
- `v_hourly_sales` November berisi 4.370 baris (>1.000). Pagination/urutan sudah ditangani di #49 (`readAllPages`); menunggu merge.

## Impor prediksi DS-08 (Desember)

`seed_forecasts_desember.mjs` memuat `data-science/datasets/stock_forecasts_202612_w1.csv` (155 baris, 1–31 Des 2026, `ridge-v1`) ke tabel `stock_forecasts`, supaya tab **Prediksi** di halaman Laporan (FS-11) punya data.

```bash
# dari root repo; butuh SUPABASE_URL dan SUPABASE_SERVICE_KEY (backend/.env)
node backend/supabase/seed/seed_forecasts_desember.mjs            # dry-run, hanya membaca
node backend/supabase/seed/seed_forecasts_desember.mjs --apply    # tulis
```

- `product_kode` di CSV dipetakan ke `products.id` lewat nama produk, sama seperti seed November. Script berhenti kalau ada produk yang tidak ditemukan atau namanya ganda.
- Isi CSV divalidasi dulu: kolom, format tanggal, `predicted_qty >= 0`, dan tidak ada duplikat.
- **Boleh diulang.** `stock_forecasts` bukan ledger, dan baris ditulis dengan upsert pada PK `(forecast_date, product_id, model_version)`, jadi menjalankan `--apply` lagi hanya menimpa angka yang sama.
- Prediksi ini dilatih dari data simulasi dan tidak punya kolom `is_dummy`. Impor **hanya ke project demo**. UI FS-11 memberi label "Data simulasi" untuk `ridge-v1`.
