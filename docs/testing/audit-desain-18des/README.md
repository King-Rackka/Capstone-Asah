# Audit Desain Web Demo, 18 Desember 2026

Dokumen ini hanya mencatat temuan. Tidak ada kode yang diubah, dan perbaikannya diputuskan FS.

| Atribut | Keterangan |
|---|---|
| Pemeriksa | Abdur (ketua) |
| Situs | https://madani-pos-madanipos.vercel.app, login sebagai owner |
| Versi kode | `main` di `0b01641` |
| Ukuran layar | HP 375 x 812 dan desktop 1280 x 800, simulasi di browser |
| Halaman | Dashboard, Pesanan, Menu Makanan, Persediaan, Laporan, dan Pengaturan (Pengaturan hanya di ukuran HP) |

Secara umum warna, font, dan tata letak konsisten. Tidak ada halaman yang melebar ke samping di ukuran HP. Path kode di bawah relatif terhadap `frontend/src/`.

## Penting, terlihat saat rekam video

### 1. Istilah internal tim tampil di layar pengguna

| Teks di layar | Lokasi |
|---|---|
| "Output DS-08 perlu dimuat ke tabel stock_forecasts ... konfirmasi pemuatan data kepada tim DS" | `features/reports/ReportsInsightsPanels.tsx:142` |
| "Output DS-08 ridge-v1 dilatih dari data simulasi ..." (muncul kalau prediksi sudah terisi) | `features/reports/ReportsInsightsPanels.tsx:127` |
| "Ringkasan EDA DS-07" dan "EDA simulasi menunjukkan ..." | `features/reports/ReportsInsightsPanels.tsx:146`, `:157` |
| "... sesuai aturan backend" di jendela pembatalan | `features/orders/VoidTransactionModal.tsx:47` |
| "Transaksi confirmed" dan "Status confirmed" | `features/dashboard/DashboardPage.tsx:89`, `:180` |

Owner, kasir, dan staf dapur tidak mengenal kode tugas, nama tabel, atau istilah "backend". Teks jendela pembatalan, "Status confirmed", dan baris 127 ditemukan dari kode, bukan dari layar.

![Tab Prediksi di HP](prediksi-hp.jpg)

### 2. Pesan salah saat halaman Pesanan masih memuat

Selama data dimuat, katalog menulis "Menu tidak ditemukan" dan "Menampilkan 0-0 dari 0", seolah menunya kosong. Lokasi: `features/orders/ProductCatalog.tsx:68`.

![Halaman Pesanan saat memuat](pesanan-loading-hp.jpg)

### 3. Angka "stok menipis" berbeda antarhalaman

Dari data yang sama, Dashboard menulis **Stok menipis: 18**, sedangkan Persediaan menulis **Stok Menipis: 1** dan **Stok Habis: 17**. Dashboard menggabungkan stok habis ke label "menipis". Lokasi: `features/dashboard/DashboardPage.tsx:108` dan `features/inventory/InventoryPage.tsx:85`.

| Dashboard | Persediaan |
|---|---|
| ![Dashboard](dashboard-hp.jpg) | ![Persediaan](persediaan-hp.jpg) |

### 4. Lonceng notifikasi selalu kosong

Panel selalu menulis "Belum ada notifikasi", termasuk saat ada 18 stok habis atau menipis. Teksnya tetap dan tidak tersambung ke data. Lokasi: `components/common/Navbar.tsx:199`.

## Sedang

### 5. Tombol Asisten AI menutupi isi halaman di HP

Tombol berukuran 64 px menutupi ujung tombol "Keranjang", angka stok di Dashboard, dan label status di Menu Makanan. Saat halaman digulir sampai bawah, tombol "Keranjang" tetap tertutup sebagian. Lokasi: `components/common/Navbar.tsx:220` dan `layouts/DashboardLayout.tsx:32`.

### 6. Teks abu-abu terlalu pucat

Patokan umum WCAG AA untuk teks kecil adalah 4,5:1.

| Teks | Kontras | Lokasi |
|---|---:|---|
| "Harga" dan "Stok Jual" di daftar menu HP | 2,6 | `features/menu/MenuTable.tsx:281`, `:291` |
| "Produk menu" di kartu ringkasan | 2,6 | `features/menu/MenuStats.tsx:90` |
| Baris tanggal tanpa penjualan di Laporan | 2,6 | `features/reports/ReportsPage.tsx:916` |
| "Kloter 1" sampai "Kloter 5" | 2,5 | `features/reports/ReportsInsightsPanels.tsx:155` |
| "diperbarui 16.19" di Laporan | 2,5 | `features/reports/ReportsPage.tsx:686` |
| "Ringkasan hari ini" di Dashboard | 2,5 | `features/dashboard/DashboardPage.tsx:428` |

![Daftar menu di HP](menu-hp.jpg)

### 7. Beberapa tombol kecil untuk jari

| Tombol | Ukuran | Lokasi |
|---|---|---|
| Edit paket | 32 x 32 px | `features/menu/PackageList.tsx:153` |
| Halaman sebelumnya dan berikutnya | 35 x 35 px | `components/ui/Pagination.tsx:6` |
| Filter kategori di Pesanan | tinggi 34 px | `features/orders/OrderFilters.tsx:45` |

### 8. Grafik per jam sulit disentuh di HP

Area sentuh tiap jam hanya selebar 9 px. Lokasi: `features/reports/ReportsPage.tsx:456`.

## Kecil

| No. | Temuan | Lokasi |
|---|---|---|
| 9 | Tanpa penjualan pada periode terpilih, "Produk terlaris" tetap menampilkan lima produk dengan 0 terjual (mis. Bubble Gum) | `features/reports/ReportsPage.tsx:884` |
| 10 | "Klik untuk filter daftar" dipakai juga di HP | `features/orders/OrderStats.tsx:33` |
| 11 | "Menu makanan" di bilah atas, "Menu Makanan" di judul halaman | `components/common/Navbar.tsx:27` |
| 12 | Tanggal operasional ditulis "2026-12-18" | `features/dashboard/components/DashboardWidgets.tsx:339` |
| 13 | Email profil hanya diambil untuk owner, jadi kasir dan staf dapur akan selalu melihat "Email belum tersedia" (dari kode, belum dicek di layar) | `features/settings/ProfileSettings.tsx:27` |

## Belum diperiksa

- Tampilan akun kasir dan staf dapur.
- Alur pembayaran sampai selesai, serta jendela pembatalan di layar.
- HP asli.
- Kesesuaian dengan mockup Figma (FS-03), karena tautannya tidak ditemukan di dokumen yang dicari.
