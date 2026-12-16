# Bukti FS-14 — deploy, token internal, dan data demo

## Data demo November

Importer: `backend/supabase/seed/seed_demo_november.mjs` (dry-run default).

| Langkah | Hasil |
| --- | --- |
| Dry-run CSV | 10.541 transaksi, 20.130 item, 19.780 movement, 30 closing, omzet Rp206.933.250 |
| Apply ke Supabase demo | transaksi 10.541/10.541, movement 19.780/19.780, closing 30/30, omzet 206.933.250 |
| Verifikasi SQL | `transaction_items` 20.130; November Rp206.933.250; Desember Rp64.000 tetap ada |
| Saldo stok | 24 baris, total qty 59 — **sama sebelum dan sesudah impor** |
| View jam sibuk | `v_hourly_sales` November 4.370 baris (**>1.000**), `v_hourly_frying` 750 baris |
| Rekonsiliasi saldo | 18 dari 24 pasangan produk/lokasi berselisih karena saldo Desember sengaja tidak diubah dan view masih menghitung ledger dummy |

- **Impor sekali jalan.** Jika baris `seed:202611` sudah ada, script berhenti tanpa menulis. Tidak ada `--force`; `stock_movements` append-only sehingga ledger tidak bisa dihapus. Untuk mengulang, reset project demo dari backup.
- **Selisih rekonsiliasi wajar** untuk seed historis ini; bukan bug operasional. Perbaikan `v_stock_reconciliation` agar hanya menghitung movement non-dummy direncanakan di PR terpisah.
- Data seed hanya sampai 30 November 2026. Laporan **7 hari terakhir** bisa kosong; gunakan periode **30 hari** saat demo.
- 4.370 baris > batas 1.000 Supabase PostgREST. Pagination/urutan sudah ditangani di #49 (`readAllPages`); menunggu merge.

## Token internal

- Sebelum perbaikan: `GET /api/v1/internal/stock-summary` tanpa env token = **500** (TypeError `undefined.length`).
- Perbaikan kode di PR #57: token opsional default `''`; tanpa/salah token → 401, env kosong → 503 `AI_UNAVAILABLE`.
- Live setelah merge + env Vercel diset: diisi pada PR #57.
