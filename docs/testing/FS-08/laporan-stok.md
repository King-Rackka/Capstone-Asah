# FS-08 — Tab Stok pada Laporan

## Cakupan

Saldo saat ini dari GET /stock dan produk aktif yang melacak stok dari GET /products. Riwayat dari GET /stock/movements sesuai periode dan jenis. Tidak ada endpoint baru, migrasi, maupun penulisan database.

Saldo bukan saldo historis. Riwayat maksimal 200 catatan; filter lokasi/pencarian hanya berlaku pada hasil yang dimuat. Penanda dummy belum disediakan endpoint mutasi sehingga riwayat tidak diklaim sebagai rekap operasional. Tidak menjumlahkan unit yang berbeda. CSV penjualan dinonaktifkan pada tab selain Penjualan/Produk.

## Verifikasi 18 Desember 2026

- Build frontend (termasuk typecheck): lulus; peringatan chunk >500 kB tetap ada.
- Lint frontend: lulus.
- Browser Chrome dengan viewport 375×667, sesi Owner DB testing: 10 pemeriksaan lulus.
- API nyata: muat data, CSV nonaktif, lima baris saldo, pencarian kosong, filter lokasi, pagination, tanpa overflow horizontal.
- Respons yang disimulasikan di browser: error riwayat tidak menghilangkan saldo; respons 200 baris memunculkan peringatan batas; pagination riwayat lima baris. Ini bukan pengujian database.
- Tidak menulis DB testing, demo, atau asli. Bukan pengujian sentuhan perangkat fisik.

## Bukti

![Saldo stok 375 px](stock-screenshots/saldo-375.png)

![Riwayat mutasi 375 px](stock-screenshots/mutasi-375.png)

[Hasil pemeriksaan](stock-screenshots/results.json)

## Ulangi manual

1. Login Owner testing dan buka Laporan → Stok.
2. Pastikan saldo muncul, cari produk, pilih lokasi, dan pindahkan halaman.
3. Ubah periode 7/30 hari serta jenis mutasi; saldo tetap merupakan kondisi saat dimuat.
4. Tekan Perbarui laporan. Pastikan kegagalan tidak ditampilkan sebagai saldo nol.
5. Periksa bahwa CSV penjualan tidak dapat diunduh dari tab Stok.

## Tindak lanjut review PR #89

Arah lokasi yang tidak tercatat pada ledger kini ditampilkan sebagai `—`, selaras dengan tabel mutasi Persediaan. Contoh alokasi perkedel: `— → —`; produksi perkedel: `— → Gudang`. Ini verifikasi berdasarkan bentuk data pada kontrak/constraint dan kode tampilan, bukan uji transaksi baru pada DB testing. Kalimat README yang menyebut tab Stok masih menunggu integrasi telah dihapus.

## Bukti revisi desain setelah review ketua

![Tab Stok dengan saldo DB testing pada viewport 375 px](stock-screenshots/revisi-desain-stok-375.png)

Tangkapan Chrome setelah respons GET /stock, /products, dan /stock/movements dari DB testing selesai. Ringkasan menampilkan 82 baris lokasi produk, 49 habis, dan 1 menipis. Pengujian ini hanya membaca data.
