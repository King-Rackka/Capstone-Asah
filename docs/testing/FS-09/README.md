# Bukti Pengujian FS-09 — Stock Opname

## Postman

Import koleksi dan environment dari folder [`postman/`](postman/). Environment menargetkan `http://localhost:3000/api/v1` dan menonaktifkan request yang menulis data secara default. Sebelum menjalankan Runner:

1. Pastikan `.env` backend menunjuk ke **DB testing**, bukan DB asli.
2. Di environment lokal Postman, ubah `allow_test_writes` dan `isolated_db_confirmed` menjadi `YES` hanya setelah memastikan target DB.
3. Isi `owner_email` dan `owner_password` langsung di Postman. Jangan commit atau membagikan environment yang berisi kredensial.
4. Jalankan seluruh request `FS-09 Flow Utama` berurutan.

Koleksi menguji health check, login Owner, pembukaan sesi, penolakan batch duplikat secara atomik, simpan sementara sebagian item, verifikasi hasil, pengisian sisa item, penguncian sesi, dan respons sesi tidak ditemukan. Screenshot Runner yang dilampirkan menunjukkan **29/29 assertion lulus**, tanpa kegagalan atau error, dalam satu iterasi.

Koleksi mengunci sesi di akhir dan membuat catatan audit permanen; karena itu jalankan hanya pada DB testing. Nilai fisik mengikuti `system_qty` dari sesi agar tes tidak menghasilkan selisih stok.

## Screenshot UI

### Opname di layar mobile

![Modal stock opname di layar mobile dengan sebagian item terisi](<Screenshot 2026-12-14 100539.png>)

### Indikator ketika simpan sementara sedang diproses

![Indikator Menyimpan perubahan saat batch opname dikirim](<Screenshot 2026-12-14 100611.png>)

### Konfirmasi perubahan yang belum disimpan

![Dialog aplikasi untuk membuang perubahan sebelum menutup stock opname](<Screenshot 2026-12-14 103803.png>)

## Hasil Postman Runner

![Hasil Runner FS-09: 29 assertion lulus, tidak ada kegagalan atau error](<Screenshot 2026-12-14 110914.png>)
