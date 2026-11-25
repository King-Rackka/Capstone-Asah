# Seed akun

Akun yang dibutuhkan agar impor seed DS-03 punya nilai sah untuk `kasir_id`, `created_by`, dan `opened_by`/`closed_by` (lihat `docs/database-schema.md` §9.6):

| Email | Role |
| --- | --- |
| `kasir-seed@madani.local` | `kasir` |
| `staf_dapur-seed@madani.local` | `staf_dapur` |
| `owner-seed@madani.local` | `owner` |

Cara menjalankan (setelah FS-04 menyiapkan backend dan `@supabase/supabase-js` terpasang):

```bash
SUPABASE_URL=... SUPABASE_SERVICE_KEY=... SEED_PASSWORD=... node backend/supabase/seed/seed_users.mjs
```

Script memakai Supabase Admin API (`auth.admin.createUser`) lalu `upsert` baris `profiles` dengan `id = auth.users.id`. Kalau akun sudah ada, script memakai akun itu dan memperbarui `profiles`-nya.

Aturan:

- `SEED_PASSWORD` dan `SUPABASE_SERVICE_KEY` **tidak boleh** di-commit; pakai environment.
- Nonaktifkan (`is_active = false`) atau hapus akun seed sebelum demo ke mitra.
- Jalankan **sebelum** impor DS-03, bukan sesudah.
