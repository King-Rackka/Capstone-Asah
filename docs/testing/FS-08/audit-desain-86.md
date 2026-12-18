# FS-08 - Tindak lanjut audit desain PR #86

Basis: upstream/main `0b01641`, setelah PR #74 merged. Audit sumber: PR #86. Perbaikan frontend terkait FS-08 dan temuan lintas halaman FS-06/FS-07/FS-10/FS-11 yang diminta pengguna.

## Cakupan aktual

| Temuan | Perbaikan kode | Status verifikasi |
| --- | --- | --- |
| 1 | Istilah internal DS/tabel/backend/confirmed diganti bahasa pengguna; catatan sumber teknis tetap di komentar kode | Build dan lint lulus; screenshot menyusul |
| 2 | ProductCatalog menerima loading/failed; tidak menampilkan menu kosong/pagination saat request memuat atau gagal | Regresi render lulus |
| 3 | Dashboard memakai Stok perlu perhatian untuk gabungan habis dan di bawah minimum, termasuk kasir/dapur | Label diperiksa; cocokkan angka DB testing di browser |
| 4 | Notifikasi belum dikembangkan sesuai koordinasi Fawwaz; lonceng lama masih tersedia | Ditunda, bukan diklaim selesai |
| 5 | Layout Owner menyediakan area bawah di luar viewport scroll untuk launcher; role lain tidak mendapat ruang ini | Build lulus; periksa mobile/desktop dan panel keyboard |
| 6 | Teks abu-abu yang ditunjuk audit diperjelas dari gray-400 ke gray-600 | Tidak mengklaim audit WCAG menyeluruh |
| 7 | Pagination, edit paket/menu, kategori Pesanan, dan kontrol zoom minimal 44 px | Pagination diperiksa lewat render; browser menyusul |
| 8 | Kanvas per jam minimal 1160 px pada zoom 100%, dapat digeser horizontal; 24 slot tetap berurutan | Periksa sentuh dan scroll di HP |
| 9 | Ringkasan Produk terlaris tab Penjualan menyaring qty > 0; tab Produk tetap mencakup nol | Build/lint lulus; uji periode kosong di browser |
| 10 | Klik untuk filter daftar diganti Pilih untuk menyaring daftar | Diperiksa di kode |
| 11 | Navbar konsisten Menu Makanan | Diperiksa di kode |
| 12 | Tanggal operasional memakai format panjang Indonesia dan zona WIB | Build lulus |
| 13 | Email kasir/staf memerlukan pemeriksaan alur profil dan hak akses tersendiri | Belum dikerjakan |

## Pemeriksaan yang dijalankan

- `cd frontend` lalu `npm run build`: lulus (TypeScript dan Vite). Ada peringatan chunk JS di atas 500 kB.
- `cd frontend` lalu `npm run lint`: lulus.
- Dari root: `node backend/node_modules/tsx/dist/cli.mjs --tsconfig frontend/tsconfig.app.json frontend/scripts/verify-audit-design.tsx`: lulus, 7 assertion render untuk loading, gagal, kosong, dan target pagination.
- `git diff --check`: lulus.

Pemeriksaan di atas tidak mengakses database atau AI service. Tidak menjalankan migrasi. Pengujian browser yang membuat data wajib memakai **DB testing**, bukan DB asli/demo; belum ada hasil pengujian DB baru dalam revisi ini.

## Pemeriksaan browser yang masih diperlukan

Gunakan akun Owner testing pada 375 x 667 CSS px, tablet, dan desktop:

1. Pesanan pada koneksi lambat: Memuat menu tampil, pagination/menu kosong tidak muncul sebelum selesai; gagal request menampilkan petunjuk muat ulang.
2. Bandingkan Dashboard Stok perlu perhatian dengan jumlah habis + menipis di Persediaan pada data yang sama.
3. Gulir Dashboard/Pesanan/Menu/Laporan sampai bawah dan tengah; launcher tetap di ruang bawah, tidak menutupi angka, pagination, atau Keranjang. Buka panel chatbot dengan keyboard aktif.
4. Geser grafik per jam hingga 23:00, pilih jam dengan sentuhan/keyboard dan coba zoom.
5. Gunakan periode tanpa penjualan: ringkasan terlaris kosong, tab Produk tetap bisa menampilkan produk dengan nol terjual.
6. Ambil screenshot baru untuk PR perbaikan. Screenshot audit #86 menggambarkan sebelum perbaikan, bukan bukti hasil revisi.
