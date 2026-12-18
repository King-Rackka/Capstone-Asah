# FS-08 - Tindak lanjut audit desain PR #86

Basis: upstream/main `0b01641`, setelah PR #74 merged. Audit sumber: PR #86. Perbaikan frontend terkait FS-08 dan temuan lintas halaman FS-06/FS-07/FS-10/FS-11 yang diminta pengguna.

## Cakupan aktual

| Temuan | Perbaikan kode | Status verifikasi |
| --- | --- | --- |
| 1 | Istilah internal DS/tabel/backend/confirmed diganti bahasa pengguna; catatan sumber teknis tetap di komentar kode | Build dan lint lulus; screenshot browser terlampir |
| 2 | ProductCatalog menerima loading/failed; tidak menampilkan menu kosong/pagination saat request memuat atau gagal | Regresi render dan browser loading/refresh lulus |
| 3 | Dashboard memakai Stok perlu perhatian untuk gabungan habis dan di bawah minimum, termasuk kasir/dapur | Browser cocok: 50 perlu perhatian = 1 menipis + 49 habis |
| 4 | Notifikasi belum dikembangkan sesuai koordinasi Fawwaz; lonceng lama masih tersedia | Ditunda, bukan diklaim selesai |
| 5 | Layout Owner memakai padding akhir 112 px + safe area; tinggi viewport tidak dikurangi | Browser memeriksa padding, screenshot akhir Pesanan memperlihatkan Keranjang bebas dari launcher; overlap di tengah masih mungkin |
| 6 | Teks abu-abu yang ditunjuk audit diperjelas dari gray-400 ke gray-600 | Tidak mengklaim audit WCAG menyeluruh |
| 7 | Pagination, edit paket/menu, kategori Pesanan, dan kontrol zoom minimal 44 px | Pagination diperiksa lewat render; tampilan mobile terlampir |
| 8 | Kanvas per jam minimal 1160 px pada zoom 100%, dapat digeser horizontal; 24 slot tetap berurutan | Browser: initial scroll 505 px, 24 tombol, keyboard memilih 23:00 |
| 9 | Ringkasan Produk terlaris tab Penjualan menyaring qty > 0; tab Produk tetap mencakup nol | Periode 7 hari tanpa penjualan tampil kosong; screenshot tablet terlampir |
| 10 | Klik untuk filter daftar diganti Pilih untuk menyaring daftar | Diperiksa di kode |
| 11 | Navbar konsisten Menu Makanan | Diperiksa di kode |
| 12 | Tanggal operasional memakai format panjang Indonesia dan zona WIB | Build lulus |
| 13 | Email kasir/staf memerlukan pemeriksaan alur profil dan hak akses tersendiri | Belum dikerjakan |

## Pemeriksaan yang dijalankan

- `cd frontend` lalu `npm run build`: lulus (TypeScript dan Vite). Ada peringatan chunk JS di atas 500 kB.
- `cd frontend` lalu `npm run lint`: lulus.
- Dari root: `node backend/node_modules/tsx/dist/cli.mjs --tsconfig frontend/tsconfig.app.json frontend/scripts/verify-audit-design.tsx`: lulus, 7 assertion render untuk loading, gagal, kosong, dan target pagination.
- `git diff --check`: lulus.

Pemeriksaan build/lint/render tidak mengakses database. Pengujian browser berikut menggunakan sesi Owner yang diloginkan pengguna pada backend lokal dengan DB testing sesuai konfirmasi pengguna. Tahap screenshot awal hanya membaca data. Tahap lanjutan setelah persetujuan pengguna melengkapi review membuat satu sesi dan satu pembayaran uji, lalu menutup sesi tersebut; rinciannya di bawah. Tidak menjalankan migrasi. Screenshot memuat produk/data pengujian dan tidak memuat token maupun kredensial.

## Hasil browser aktual - 18 Desember 2026

Chrome dikendalikan melalui Playwright pada profil pengujian terpisah. Ukuran utama 375 x 667 CSS px, ditambah 768 x 1024 dan 1280 x 800. Request GET Pesanan ditahan sementara untuk menangkap loading/refresh, lalu diteruskan ke backend; respons data tidak diganti mock.

- 10 pemeriksaan browser lulus, lihat [hasil terstruktur](audit-86-screenshots/browser-results.json).
- Loading pertama menampilkan Memuat menu dan tidak menampilkan hasil kosong.
- Katalog tetap tampil saat Muat ulang menunggu respons. Kondisi disabled tetap mengikuti loading/error; toko testing juga belum buka.
- Dashboard 50 perlu perhatian cocok dengan Persediaan: 1 menipis + 49 habis.
- Grafik 30 hari (19 Nov-18 Des) otomatis bergeser sekitar 505 px pada viewport grafik 295 px, langsung memperlihatkan data jam 13-14. Terdapat 24 kontrol jam; keyboard dapat memilih 23:00. Label jam 03/09/15/21 tidak disembunyikan lagi.
- Tidak ditemukan overflow horizontal pada dokumen pada lebar 375, 768, dan 1280; grafik memiliki scroll horizontal sendiri.
- Padding akhir menggantikan margin bawah 96 px sehingga tidak ada pita kosong permanen yang mengurangi tinggi viewport. Keranjang dan pagination dapat digulir hingga melewati launcher. Launcher masih bisa menutupi sebagian isi saat berada di tengah halaman, sesuai kompromi yang dicatat reviewer.

## Screenshot hasil revisi

| Bukti | Berkas |
| --- | --- |
| Dashboard ringkasan | [375 px](audit-86-screenshots/dashboard-375.png) |
| Dashboard stok perlu perhatian | [375 px](audit-86-screenshots/dashboard-stock-375.png) |
| Dashboard bagian bawah | [375 px](audit-86-screenshots/dashboard-bottom-375.png) |
| Persediaan pembanding angka stok | [375 px](audit-86-screenshots/inventory-375.png) |
| Pesanan loading awal | [375 px](audit-86-screenshots/orders-loading-375.png) |
| Katalog tetap tampil saat refresh | [375 px](audit-86-screenshots/orders-refresh-375.png) |
| Keranjang/pagination di akhir halaman | [375 px](audit-86-screenshots/orders-bottom-375.png) |
| Grafik langsung menampilkan jam berisi data | [375 px](audit-86-screenshots/reports-hourly-375.png) |
| Laporan bagian bawah | [375 px](audit-86-screenshots/reports-bottom-375.png) |
| Laporan tablet, periode 7 hari tanpa penjualan | [768 px](audit-86-screenshots/reports-tablet-768.png) |
| Dashboard desktop | [1280 px](audit-86-screenshots/dashboard-desktop-1280.png) |

## Verifikasi setelah transaksi aktual

Pengguna meminta melengkapi sisa catatan ketua. Satu transaksi tunai dibuat lewat UI Owner pada DB testing yang sama, menggunakan **Cheese x1, Rp5.000**, produk tanpa pencatatan stok. Catatan transaksi: `[UJI FS-08 PR87] Regresi katalog setelah pembayaran`.

| Pemeriksaan | Hasil |
| --- | --- |
| Buka toko testing | HTTP 201, sesi `0d10785c-9f54-443a-8936-89b1c7798bbb` |
| Pembayaran aktual | HTTP 201, transaksi `f34141d6-26e6-4530-b216-63dbbf056616`, status `confirmed`, total 5000 |
| Katalog selama GET pascapembayaran ditahan | Tetap 6 kartu, tidak muncul Memuat menu, tombol Tambah disabled |
| Setelah pemuatan halaman kembali | Tetap 6 kartu; Tambah aktif pada produk yang tersedia; transaksi tetap tercatat |
| Tutup sesi pengujian | HTTP 200; tanpa saldo etalase positif yang perlu dialokasikan |

[Hasil terstruktur transaksi](audit-86-screenshots/transaction-results.json).

- [Pembayaran berhasil 375 px](audit-86-screenshots/payment-success-375.png).
- [Katalog selama pemuatan setelah pembayaran 375 px](audit-86-screenshots/orders-after-payment-loading-375.png).
- [Katalog setelah transaksi tersimpan dan halaman dimuat kembali, desktop 1920 x 948](audit-86-screenshots/orders-after-payment-desktop.png).

Request GET ditahan lalu diteruskan untuk menangkap state, bukan respons pembayaran palsu. Pengujian membuat catatan operasional permanen hanya di DB testing; transaksi tidak dihapus atau di-void dan ditandai melalui catatan uji. Produk tidak melacak stok. Sesi testing ditutup kembali. DB asli/demo tidak digunakan. Screenshot Dashboard/angka stok sebelumnya berasal dari tahap sebelum pembayaran ini; angka omzet testing sekarang bertambah Rp5.000.

- [Status final mobile setelah sesi ditutup, 375 px](audit-86-screenshots/orders-after-test-closed-375.png).

## Batasan yang masih perlu diuji
- Belum menguji HP fisik, gestur sentuh nyata, atau keyboard virtual. Pemeriksaan grafik memakai pointer/keyboard pada browser desktop dengan viewport mobile.
- Notifikasi (4) dan email profil non-owner (13) tetap ditunda.
- Bukti wajib review ketua untuk loading, pascatransaksi, Dashboard, grafik jam dan bagian bawah halaman sudah dilengkapi. PR siap diminta review ulang FS/ketua setelah CI hijau. Screenshot audit #86 adalah bukti sebelum perbaikan, bukan hasil revisi.
