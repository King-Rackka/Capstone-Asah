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

Stock opname merupakan cakupan FS-09 dan belum dinyatakan selesai. Dashboard operasional, POS, dan chatbot tidak dinyatakan selesai dalam cakupan dokumentasi ini.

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

Lihat [hasil pengujian FS-05](../docs/testing/FS-05/README.md) dan [FS-06](../docs/testing/FS-06/README.md).

Uji fitur pada layar desktop dan HP sebelum mengajukan Pull Request. Lampirkan screenshot HP untuk perubahan tampilan pengguna.