# Supabase (FS + DS)

Migrasi skema, fungsi Postgres untuk perubahan stok, view analisis, dan seed data dummy.
Perubahan di folder ini butuh review 1 FS + 1 DS.

## Migrasi

File di `migrations/` adalah **sumber kebenaran**; database Supabase diterapkan dari file ini
(urutan 0001 → 0013, lewat Supabase MCP `apply_migration` atau `supabase db push`).

- Selama branch FS-02 **belum di-merge**, file migrasi boleh diedit di tempat, asalkan
  database demo di-sinkronkan ulang (`create or replace`).
- Setelah merge, file yang sudah diterapkan **dianggap immutable**: perbaikan apa pun
  ditulis sebagai file baru (0014, 0015, …) — jangan mengedit file lama, supaya histori
  Supabase dan repo tidak berbeda.

## Role Data Science (`0013_ds_roles.sql`)

Role dibuat **tanpa password** di migrasi; kredensial diisi manual dan tidak pernah di-commit:

```sql
alter role ds_reader with login password '<rahasia>';   -- Streamlit (baca view analitik)
alter role ds_writer with login password '<rahasia>';   -- job prediksi (baca view + tulis stock_forecasts)
```

Connection string untuk env `DS_DATABASE_URL`: `postgresql://ds_reader:<password>@db.<ref>.supabase.co:5432/postgres`.

Yang boleh: `ds_reader` → `select` pada 9 view `v_*` saja; `ds_writer` → itu plus `insert, update` pada `stock_forecasts`.
Tidak boleh: tabel dasar apa pun (RLS tanpa policy menolak non-owner), dan view tidak bisa dibaca `anon`/`authenticated`.

Verifikasi setelah pasang (harus: view `true`, tabel `false`):

```sql
select has_table_privilege('ds_reader', 'public.v_daily_sales', 'select')  as view_ok,
       has_table_privilege('ds_reader', 'public.products',      'select')  as tabel_harus_false;
```

**Checklist saat menambah view analitik baru:** tambahkan view itu ke daftar `grant select` di migrasi
baru (jangan mengedit 0013), lalu `grant select on <view> to ds_reader, ds_writer, service_role;`.

## Langkah manual yang butuh hak owner

`revoke select on storage.objects, storage.buckets from anon, authenticated` (temuan red team RT-01)
tidak bisa dijalankan dari role `postgres` karena grant-nya dibuat oleh `supabase_storage_admin`
(pemilik tabel storage). Selama Storage tidak dipakai aplikasi, risikonya hanya metadata kosong.
Begitu akses owner tersedia, jalankan:

```sql
set role supabase_storage_admin;
revoke select on storage.objects, storage.buckets from anon, authenticated;
reset role;
```

lalu buka komentar query ke-4 di `tests/05_acl_regression.sql` dan pastikan 0 baris.

## Aturan menulis fungsi baru (hasil audit + red team)

1. Akhiri migrasi dengan blok revoke eksekusi (lihat penutup 0012) — `create or replace function`
   mengembalikan ACL `PUBLIC EXECUTE`.
2. Fungsi bisnis wajib mengecek `profiles.role` pemanggil di dalam database (lihat `fn_move_stock`
   di 0014), bukan mengandalkan backend sepenuhnya.
