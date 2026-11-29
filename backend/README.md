# Backend (FS)

Express 5 + TypeScript + Joi, semua endpoint diawali `/api/v1` dan memakai envelope
`{ success, data }` / `{ success, false, error: { code, message, details } }`.

## Cara menjalankan

```bash
cd backend
npm install
cp .env.example .env    # isi SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_KEY
npm run dev             # http://localhost:3000/api/v1/health
```

Verifikasi cepat tanpa kunci asli: `npm run typecheck` lalu `npm test` (semua
dependensi Supabase di-mock, tidak butuh koneksi database).

| Perintah | Fungsi |
| --- | --- |
| `npm run dev` | server + reload otomatis (tsx watch) |
| `npm run build` / `npm start` | build ke `dist/` dan jalankan (untuk deploy) |
| `npm run typecheck` | tsc strict |
| `npm test` | vitest |

## Endpoint yang sudah ada (FS-04/FS-05)

| Method | Path | Role | Keterangan |
| --- | --- | --- | --- |
| GET | `/api/v1/health` | publik | `{ status, db: up/down }` |
| POST | `/api/v1/auth/login` | publik | token + profil; akun `is_active=false` ditolak |
| POST | `/api/v1/auth/refresh` | publik | perbarui access token |
| GET | `/api/v1/auth/me` | semua | profil + role dari `profiles` |
| GET/POST | `/api/v1/users` | owner | daftar & buat akun (Supabase Admin API + `profiles`) |
| PATCH | `/api/v1/users/:id` | owner | ubah nama/role/nonaktifkan; larang nonaktifkan diri sendiri |

Role dicek dari tabel `profiles` (bukan klaim token), token diverifikasi ke
Supabase Auth via `auth.getUser` (anon key), database diakses via service key.

## Koneksi ke frontend

Frontend (folder `frontend/`) memanggil `VITE_API_BASE_URL`; isi `frontend/.env`
dengan `VITE_API_BASE_URL=http://localhost:3000/api/v1`. CORS backend sudah
mengizinkan origin itu lewat `CORS_ORIGIN`.

## Database & seed

- `supabase/migrations/` — sumber kebenaran skema (0001–0013), sudah diterapkan
  ke project Supabase demo; rincian di `supabase/README.md`.
- `supabase/seed/seed_users.mjs` — buat akun demo (kasir/staf_dapur/owner)
  sebelum mencoba login; butuh `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`,
  `SEED_PASSWORD` di environment.

## Kontrak API

Lihat `docs/system-design.md` bagian Kontrak API. Kode error mengikuti tabel
kontrak; error `P0001` dari fungsi Postgres dipetakan otomatis ke HTTP di
`src/lib/pgError.ts`.
