# Backend (FS)

Express 5 + TypeScript + Joi, semua endpoint diawali `/api/v1` dan memakai envelope
`{ success, data }` / `{ success, error: { code, message, details } }`.
Detail endpoint mengacu pada kontrak API (`docs/system-design.md` bagian Kontrak API).

## Cara menjalankan

```bash
cd backend
npm install
cp .env.example .env    # isi SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_KEY, INTERNAL_SERVICE_TOKEN
npm run dev             # http://localhost:3000/api/v1/health
```

| Perintah | Fungsi |
| --- | --- |
| `npm run dev` | server + reload otomatis (tsx watch) |
| `npm run build` / `npm start` | build ke `dist/` dan jalankan (deploy) |
| `npm run typecheck` | tsc strict |
| `npm test` | vitest (41 tes; Supabase di-mock, tanpa kunci) |

## Endpoint

| Kelompok | Endpoint | Role |
| --- | --- | --- |
| Ops | `GET /health` | publik |
| Auth (FS-05) | `POST /auth/login` · `POST /auth/refresh` · `GET /auth/me` · `PATCH /auth/password` | login/refresh tanpa access token; me/password semua role |
| User (FS-05) | `GET/POST /users` · `PATCH /users/:id` · `PATCH /users/:id/password` · `DELETE /users/:id` | owner |
| Menu (FS-06) | `GET /products` · `POST/PUT/DELETE /products(/:id)` · `PUT /paket/:id/items` · `GET /paket-availability` | GET semua; tulis owner |
| Stok (FS-06/13/09) | `GET /stock?location=` · `POST /stock/in` · `POST /stock/fry` · `POST /stock/perkedel-production` | staf dapur, owner (GET semua) |
| Stok (FS-07) | `GET /stock/production-allocations` | staf dapur, owner |
| Stok (FS-13/09/06) | `PUT /stock/thresholds` · `POST /stock/corrections` · `GET /stock/movements?from=&to=&type=` | owner |
| POS (FS-07) | `POST /transactions` · `POST /transactions/:id/void` · `PATCH /transactions/:id/payment` · `PATCH /transactions/:id/loss-settled` (owner) · `POST /transactions/:id/cancel-ojol` · `GET /transactions?date=` | kasir (dengan batasan), owner |
| Toko (FS-06/07) | `POST /store/open` · `POST /store/close` · `POST /store/reopen` · `GET /store/current` | kasir, owner |
| Laporan (FS-08) | `GET /reports/daily?date=` · `GET /reports/hourly?from=&to=` · `GET /reports/losses?from=&to=` · `GET /reports/cancellations?from=&to=` | owner (cancellations + kasir hari ini) |
| Opname (FS-09) | `POST /opname` · `GET/PUT /opname/:id` · `POST /opname/:id/lock` | owner |
| Chatbot (FS-10) | `POST /chat` · `GET /chat-logs?from=&to=&source=&intent=` | owner |
| Sentimen (AI-10) | `POST /reviews` · `GET /reviews?from=&to=&sentiment=` | kasir (hari ini), owner |
| Prediksi (FS-11) | `GET /forecasts?date=` | owner |
| Internal (AI-06) | `GET /internal/stock-summary` · `GET /internal/sales-summary?date=` | AI service via `INTERNAL_SERVICE_TOKEN` |

Detail request/response: `docs/system-design.md` bagian Kontrak API.

## Arsitektur singkat

- Semua perubahan stok/transaksi lewat fungsi Postgres (`fn_*`) via RPC — backend tidak pernah menulis tabel kejadian langsung.
- Token diverifikasi ke Supabase Auth; role dibaca dari `profiles` (perubahan role langsung berlaku).
- `/internal/*` diautentikasi `INTERNAL_SERVICE_TOKEN` (timing-safe) — khusus AI service, bukan frontend.
- `/chat` dan `/reviews` mem-proxy AI service (`AI_SERVICE_URL` + timeout `AI_REQUEST_TIMEOUT_MS`): 422 AI → `VALIDATION_ERROR`, 5xx → `AI_ERROR`, tidak terjangkau → `AI_UNAVAILABLE` (503). Chatbot gagal tidak mematikan fitur lain.
- Error `P0001` fungsi Postgres dengan prefix kode kontrak dipetakan otomatis ke HTTP di `src/lib/pgError.ts`.

## Database & seed

- `supabase/migrations/` — sumber kebenaran skema (0001–0020); rincian di `supabase/README.md`.
- `supabase/seed/seed_users.mjs` — akun demo (butuh `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `SEED_PASSWORD`).
- Data dummy untuk pengujian UI/AI sudah dimuat di project demo (7 produk inti + 4 transaksi berpola + chat_logs + reviews).

## FS-06 — Konsistensi stok

- Migration `0016_stock_atomicity.sql` memperbaiki atomicity batch stok masuk dan penggorengan: kegagalan satu item tidak boleh menyisakan perubahan parsial.
- Produksi perkedel memvalidasi kategori produk.
- Riwayat mutasi menyertakan nama petugas (`petugas_nama`).
- Terapkan migration berurutan setelah review tim dan pengujian database terisolasi.
- Lihat [hasil pengujian FS-06](../docs/testing/FS-06/README.md).

## FS-07 — POS, sesi toko dan rekonsiliasi database

- `0017_store_session_recovery.sql`: recovery sesi toko lintas tanggal dan validasi transaksi terhadap sesi aktif.
- `0018_strict_store_closing.sql`: penutupan mensyaratkan stok fisik sesuai saldo sistem, tanpa koreksi otomatis atau produksi perkedel langsung.
- `0019_reconcile_hardening_and_stock.sql`: rekonsiliasi fungsi stok, transaksi, toko dan opname dengan hardening serta atomicity batch; fungsi internal dibatasi aksesnya.
- `0020_void_transaction_role_guard.sql`: penolakan eksplisit role selain owner dan kasir pada `fn_void_transaction`.
- `GET /stock/production-allocations` memberikan ringkasan alokasi hari ini (WIB) untuk Owner dan Staf Dapur; bukan saldo bahan baku.
- QRIS diverifikasi manual. Pembatalan tidak mengembalikan stok; kerugian dicatat sesuai alasan.
- Selesaikan draft pada tanggal sesi sebelum menutup toko. Sisa etalase dicatat sebagai `sisa_ke_perkedel`; hasil produksi melalui `/stock/perkedel-production`.
- Untuk database yang sudah berjalan, audit definisi dan hak akses fungsi sebelum menerapkan migration yang diperlukan. Jangan mengulang migration lama tanpa memeriksa efeknya. Backup dan uji di database terisolasi terlebih dahulu.
- Lihat [hasil pengujian FS-07](../docs/testing/FS-07/README.md).

## Kontrak API

`docs/system-design.md` bagian Kontrak API. Perubahan endpoint wajib memperbarui dokumen itu di PR yang sama.
