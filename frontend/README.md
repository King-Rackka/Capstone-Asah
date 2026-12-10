# Madani POS — Frontend

Frontend aplikasi POS dan manajemen persediaan Madani Fried Chicken. Aplikasi dirancang mobile-first untuk Owner, Kasir, dan Staf Dapur.

## Teknologi

- React, TypeScript, dan Vite
- Tailwind CSS
- React Router
- Axios
- Lucide React
- ESLint
- Font Plus Jakarta Sans, Inter, dan Fraunces

## Menjalankan frontend

Pastikan Node.js dan npm tersedia serta backend telah dikonfigurasi sesuai dokumentasinya. Dari root repository, jalankan:

```powershell
cd frontend
npm ci
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Sesuaikan `.env` dengan alamat backend:

```env
VITE_API_BASE_URL=http://localhost:3000/api/v1
```

Jalankan backend pada terminal terpisah, kemudian:

```powershell
npm run dev
```

Buka alamat yang ditampilkan Vite (biasanya `http://localhost:5173`). Jangan memasukkan kunci Supabase atau token internal ke environment frontend.

## Fitur

### FS-04 — Setup Frontend

- Konfigurasi React, TypeScript, Vite, Tailwind CSS, dan ESLint.
- Struktur folder berbasis fitur, routing, dan klien Axios.

### FS-05 — Authentication

- Login dan logout melalui aplikasi.
- Pengelolaan sesi dan proteksi halaman berdasarkan role.
- Dashboard dasar, sidebar, dan navbar responsif.
- Penyimpanan sesi dan pembaruan access token otomatis melalui backend.
- Pengaturan profil Owner dan perubahan kata sandi sendiri.
- Manajemen pengguna oleh Owner: tambah, edit, nonaktifkan, reset kata sandi, dan hapus akun yang memenuhi aturan keamanan.
- Konfirmasi penghapusan serta feedback proses, sukses, atau gagal.

### FS-06 — Menu Makanan

- Katalog menu dan paket pada `/owner/menu`.
- Tambah, edit, dan hapus menu serta paket beserta komposisinya.
- Statistik ketersediaan, pencarian, filter kategori dan status.
- Pengaturan minimum stok jual.
- Sorting nama A–Z (default), Z–A, harga terendah dan tertinggi.
- Pagination menu (5/10/20) dan paket (3/5/10).
- Konfirmasi penghapusan dan feedback aksi.
- Tampilan desktop dan mobile.

Produk yang memiliki riwayat atau masih digunakan sebagai komponen paket dapat ditolak penghapusannya oleh backend. Nonaktifkan produk jika penghapusan tidak diizinkan.

### FS-06 — Persediaan

- Halaman Persediaan untuk Owner dan Staf Dapur.
- Stok ayam freezer dan etalase, serta produk lain yang dilacak di gudang.
- Pencatatan stok masuk, alokasi bahan perkedel, penggorengan dan produksi perkedel.
- Koreksi stok dan riwayat mutasi beserta nama petugas khusus Owner.
- Statistik, pencarian, filter kategori/status dan pagination.
- Validasi input dan feedback aksi.

### FS-09 — Stock Opname (Owner)

- Mulai hitung baru atau lanjutkan draf yang tersimpan dengan pilihan yang terpisah dan jelas.
- ID dari perangkat lain dimasukkan melalui bagian lanjutan agar tidak tercampur dengan tombol mulai.
- Bandingkan jumlah di sistem dengan jumlah fisik; selisih terlihat otomatis.
- Tampilan menyesuaikan layar: tabel pada desktop dan kartu per produk pada HP. Modal di HP dibatasi tinggi dan dapat digulir tanpa menutupi layar penuh.
- Ikon bantuan menjelaskan fungsi serta dampak saat hitungan diselesaikan.
- Menyelesaikan hitungan menerapkan selisih ke stok sistem dan tidak dapat dibatalkan.

### FS-10 / AI-11 — Asisten Madani AI (Owner)

- Tombol Asisten Madani AI di navbar membuka panel percakapan dari sisi kanan, tanpa meninggalkan halaman yang sedang dibuka.
- Panel menampilkan riwayat percakapan per tanggal, status saat memuat atau mengirim, serta pesan jika permintaan gagal.
- Pesan dan riwayat diambil melalui backend (`POST /chat` dan `GET /chat-logs`); frontend tidak mengakses AI service atau Supabase secara langsung.
- Panel dapat ditutup melalui tombol, klik area di luar panel, atau tombol Escape. Pada layar HP panel menyesuaikan lebar layar dan area pesan dapat digulir terpisah dari kolom kirim.

Jawaban tetap bergantung pada ketersediaan AI service dan konfigurasi backend.

### FS-08 — Laporan penjualan (Owner)

- Ringkasan omzet, jumlah transaksi, rata-rata transaksi, dan pembatalan untuk 7 atau 30 hari terakhir.
- Grafik tren omzet harian dan tabel rincian per hari, dengan ekspor CSV.
- Aktivitas penjualan dan penggorengan per jam ditampilkan bersama di bagian Penjualan agar pola permintaan dan persiapan stok mudah dibandingkan.
- Daftar produk terlaris menampilkan peringkat pada tanggal terakhir yang dipilih.
- Tab Stok, Prediksi, Ulasan, dan Riwayat Asisten memberi keterangan bila datanya belum tersedia di API laporan; halaman tidak mengisi angka contoh seolah-olah data nyata.
- Tata letak responsif: kartu ringkasan menyesuaikan lebar layar dan navigasi laporan dapat digulir mendatar di HP.

### FS-07 — POS dan transaksi

- Halaman Pesanan untuk Owner dan Kasir (`/owner/orders` dan `/kasir/orders`).
- Katalog menu dan paket, pencarian, keranjang, jumlah item, catatan dan konfirmasi total.
- Pembayaran tunai dan QRIS dengan verifikasi manual; tidak terintegrasi dengan payment gateway.
- Riwayat transaksi, detail, status pembayaran, pembatalan beralasan dan pelunasan kerugian oleh Owner.
- Buka toko, tutup toko, buka ulang dengan alasan dan recovery sesi lama.
- Tutup toko memerlukan penyelesaian transaksi draft dan pencocokan stok fisik ayam etalase. Selisih dikoreksi oleh Owner melalui Persediaan sebelum penutupan.
- Sisa ayam dicatat sebagai bahan perkedel; hasil produksi aktual dicatat terpisah oleh Owner atau Staf Dapur. Ringkasan alokasi berdasarkan tanggal WIB bukan saldo bahan baku.
- Tampilan responsif dan feedback aksi.

## Struktur frontend

```text
src/
├── assets/
├── components/
├── context/
├── features/
├── hooks/
├── layouts/
├── routes/
├── services/
├── types/
└── utils/
```

## Integrasi API

Frontend mengakses backend melalui Axios dengan `VITE_API_BASE_URL`. Frontend tidak mengakses Supabase atau AI service secara langsung. Hak akses tetap divalidasi oleh backend.

Referensi: [Kontrak API](../docs/api-contract.md), [System Design](../docs/system-design.md), dan [Panduan Pengguna](../docs/user-guide.md).

## Pemeriksaan kode

```powershell
npx tsc --noEmit -p tsconfig.app.json
npm run lint
npm run build
```

Lihat [hasil pengujian FS-05](../docs/testing/FS-05/README.md) [FS-06](../docs/testing/FS-06/README.md), dan [FS-07](../docs/testing/FS-07/README.md).

Uji fitur pada layar desktop dan HP sebelum mengajukan Pull Request. Lampirkan screenshot HP untuk perubahan tampilan pengguna.
### Penyempurnaan persediaan (FS-06, draft)

Owner membuka Koreksi Stok, mencari produk atau memilih lokasi, mengisi stok aktual di beberapa halaman, menulis alasan, lalu mengonfirmasi semua perubahan. Staf dapur/owner membuka Produksi Perkedel, memilih sumber bahan, mengisi bahan yang dipakai dan hasil aktual, lalu menyimpan. Gunakan hanya bahan yang layak konsumsi. Jika stok berubah atau permintaan gagal, tutup modal dan muat ulang sebelum mencoba lagi.
