-- 05 — Uji regresi ACL (keamanan). Kedua query HARUS mengembalikan 0 baris.
--
-- Latar (audit keamanan 29 Nov): fungsi `security definer` yang bisa dieksekusi
-- anon dipanggil lewat /rest/v1/rpc/ dan MELEWATI RLS — matriks hak akses
-- §9.2 hilang. `create or replace function` dan objek yang dibuat lewat
-- koneksi lain mengembalikan ACL default (PUBLIC EXECUTE), sehingga blok
-- revoke di 0012 wajib diulang setiap kali fungsi baru dibuat.

-- 1. Tidak ada fungsi public yang boleh dieksekusi anon/authenticated.
select p.proname
from pg_proc p
join pg_namespace n on n.oid = p.pronamespace
where n.nspname = 'public'
  and (has_function_privilege('anon', p.oid, 'execute')
    or has_function_privilege('authenticated', p.oid, 'execute'));

-- 2. Tidak ada sequence public yang boleh dipakai anon/authenticated.
select s.relname
from pg_class s
join pg_namespace n on n.oid = s.relnamespace
where n.nspname = 'public'
  and s.relkind = 'S'
  and (has_sequence_privilege('anon', s.oid, 'usage')
    or has_sequence_privilege('authenticated', s.oid, 'usage'));

-- 3. Tidak ada tabel/view public yang bisa dibaca anon/authenticated.
select c.relname, c.relkind
from pg_class c
join pg_namespace n on n.oid = c.relnamespace
where n.nspname = 'public'
  and c.relkind in ('r', 'v')
  and has_table_privilege('anon', c.oid, 'select');

-- 4. Metadata Storage tidak boleh dibaca klien publik (RT-01).
--    CATATAN: revoke storage.objects/buckets butuh hak owner
--    (supabase_storage_admin) — belum bisa dari koneksi postgres; jalankan
--    manual lewat akun berhak:
--      set role supabase_storage_admin;
--      revoke select on storage.objects, storage.buckets from anon, authenticated;
--    Reset role sebelumnya, lalu aktifkan blok ini. Selama dikomentari,
--    laporan di bawah hanya informasi (2 baris = kondisi default Supabase).
-- select c.relname
-- from pg_class c
-- join pg_namespace n on n.oid = c.relnamespace
-- where n.nspname = 'storage'
--   and c.relname in ('objects', 'buckets')
--   and has_table_privilege('anon', c.oid, 'select');

-- 5. Fungsi bisnis wajib mengecek role pelaku di dalam database (RT-02):
--    pastikan probe berikut DITOLAK FORBIDDEN (jalankan manual, rollback):
--      do $$ begin
--        -- buat profiles uji ber-role staf_dapur, lalu:
--        perform fn_create_transaction(<staf_dapur_id>, gen_random_uuid(),
--          'offline', 'tunai', '[{"product_id":"<uuid>","qty":1}]'::jsonb, 5000);
--      exception when others then
--        if sqlerrm like 'FORBIDDEN%' then raise exception 'OK ditolak'; end if;
--        raise;
--      end $$;
