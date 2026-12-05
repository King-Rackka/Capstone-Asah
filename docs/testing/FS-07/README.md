# Pengujian FS-07 — POS dan transaksi

## Integration testing FS-05–FS-07

Pengujian menggunakan Postman dan database Supabase testing terisolasi, dengan migration sampai 0019. Hasil runner yang dilaporkan pada 3 Desember 2026:

| Metrik | Hasil |
| --- | ---: |
| Iterasi | 1 |
| Assertions | 328 |
| Passed | 328 |
| Failed / skipped / errors | 0 / 0 / 0 |
| Durasi | 1 menit 3 detik |
| Rata-rata respons | 522 ms |

Cakupan collection: autentikasi dan role, menu/paket, persediaan, atomicity batch, POS, status pembayaran, pembatalan, penutupan dan pembukaan ulang toko, produksi perkedel dan riwayat mutasi. QRIS diuji sebagai status pembayaran manual, bukan settlement gateway.

## Pemeriksaan lanjutan

- Migration 0020 menambahkan guard role void; uji owner, kasir sendiri, kasir lain dan staf dapur.
- Uji recovery sesi lintas tanggal, penolakan penutupan dengan draft, stok fisik berbeda, serta penutupan etalase kosong.
- Uji tampilan desktop/HP, build backend, build dan lint frontend.
- Pengujian tulis hanya pada database testing terisolasi. Smoke test Original tidak boleh membuat transaksi dummy tanpa persetujuan tim.

Pengembang melaporkan regression testing, build/lint, sinkronisasi Original dan recovery telah selesai. Output runner terbaru setelah 0020, log build/lint, bukti hash akhir dan screenshot HP belum dilampirkan pada dokumen ini. Angka 328 di atas bukan hasil run setelah 0020. Concurrency dan pemeriksaan integritas SQL terpisah belum memiliki bukti hasil di dokumen ini.

## Bukti

Lampirkan screenshot runner terbaru dan screenshot HP yang sudah menyamarkan data sensitif sebelum PR. Jangan commit token, password, environment berisi secret atau data pelanggan.
