# Frontend — Madani Fried Chicken

Frontend POS dan manajemen stok tim A26-CS177. Dokumentasi ini mencakup FS-04 (setup frontend) dan FS-05 (autentikasi).

## Teknologi

React, TypeScript, Vite, Tailwind CSS, React Router, Axios, Lucide React, serta font Plus Jakarta Sans, Inter dan Fraunces.

## Menjalankan secara lokal

Dari folder `frontend`:

```powershell
npm ci
Copy-Item .env.example .env
npm run dev
```

Atur `VITE_API_BASE_URL=http://localhost:3000/api/v1` di `.env` sesuai alamat backend. Jalankan backend secara terpisah. Jangan memasukkan kunci Supabase atau kredensial ke frontend maupun Git.

## Fitur FS-05

- Login dan logout, navigasi serta proteksi halaman berdasarkan role owner, kasir dan staf dapur.
- Penyimpanan sesi dan pembaruan access token otomatis melalui backend.
- Pengaturan profil owner dan perubahan kata sandi sendiri.
- Manajemen pengguna oleh owner: tambah, edit, nonaktifkan, reset kata sandi dan hapus akun yang memenuhi aturan keamanan.
- Konfirmasi penghapusan dan feedback proses, sukses atau gagal; tampilan responsif.

Dashboard operasional, POS, persediaan dan chatbot tidak dinyatakan selesai dalam cakupan FS-05.

## Struktur utama

`src/features/` memuat fitur, `src/components/` komponen bersama, `src/layouts/` layout, `src/routes/` routing, `src/context/` konteks autentikasi, dan `src/services/` klien API serta sesi. Frontend mengakses backend melalui Axios, bukan database langsung.

## Pemeriksaan

```powershell
npx tsc --noEmit -p tsconfig.app.json
npm run lint
npm run build
```

Lihat [panduan pengguna](../docs/user-guide.md), [kontrak API](../docs/system-design.md) dan [hasil pengujian FS-05](../docs/testing/FS-05/README.md).
