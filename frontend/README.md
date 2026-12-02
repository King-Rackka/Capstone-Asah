# Frontend — POS & Stok Madani Fried Chicken

Bagian frontend project Capstone A26-CS177. Tahap FS-04 menyiapkan fondasi aplikasi untuk pengembangan fitur berikutnya.

## Teknologi

- React + TypeScript + Vite
- Tailwind CSS
- React Router DOM
- Axios
- Lucide React
- ESLint

## Menjalankan frontend

Prasyarat: Node.js yang kompatibel dengan versi Vite pada `package.json` dan npm.

Dari root repository:

```bash
cd frontend
npm ci
```

Salin `.env.example` menjadi `.env`. Contoh PowerShell:

```powershell
Copy-Item .env.example .env
```

Sesuaikan alamat backend pada `.env`:

```env
VITE_API_BASE_URL=http://localhost:3000/api/v1
```

Jangan menyimpan key Supabase atau token rahasia di frontend. Jangan commit `.env`.

```bash
npm run dev
```

Buka alamat lokal yang ditampilkan Vite (biasanya `http://localhost:5173`). Backend diperlukan untuk permintaan API nyata; setup halaman awal dapat diperiksa tanpa backend.

## Struktur frontend

```text
src/
├── assets/       # Gambar, ikon, font
├── components/   # Komponen UI dan komponen umum
├── context/      # State lintas komponen
├── features/     # Modul berdasarkan fitur
├── hooks/        # Custom hooks
├── layouts/      # Layout aplikasi
├── routes/       # Routing aplikasi
├── services/     # Klien Axios dan layanan API
├── types/        # Tipe TypeScript
└── utils/        # Fungsi utilitas
```

## Cakupan FS-04

Setup konfigurasi, dependensi, struktur folder, routing dasar, klien Axios, dan halaman awal Login serta Dashboard. Halaman awal belum merupakan implementasi autentikasi berbasis role (FS-05). Setup backend dikerjakan terpisah oleh tim FS.

## Pemeriksaan

```bash
npm run build
npm run lint
```

Pastikan kedua perintah berhasil dan halaman awal dapat dibuka. Hasil build berada di `dist/` dan tidak perlu di-commit.

## Referensi tim

- [PRD](../docs/PRD.md)
- [System design](../docs/system-design.md)
- [Git workflow](../docs/git-workflow.md)