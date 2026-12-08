-- 0023 — akses baca Data Science ke ledger bahan perkedel (tindak lanjut review #23)
--
-- Tabel `perkedel_material_movements` dikunci RLS tanpa policy (0022, §9.1),
-- jadi mengikuti pola §9.1.1 (0011/0013): DS membaca lewat view ber-hak-pemilik,
-- bukan tabel dasar. Grant select langsung ke tabel dasar hanya menghasilkan
-- nol baris dan melanggar pola ACL yang berlaku.
--
-- `created_by` sengaja tidak diekspos di view: analisis rasio perkedel tidak
-- membutuhkannya, dan jejak petugas tetap dapat diaudit admin lewat tabel.

begin;
set local search_path = public;

-- Ledger bahan perkedel tingkat baris untuk analisis rasio DS (0022).
create or replace view v_perkedel_material_movements as
select id,
       source,
       kind,
       qty,
       stock_movement_id,
       reason,
       is_dummy,
       (created_at at time zone 'Asia/Jakarta')::date as tanggal,
       created_at
  from perkedel_material_movements;

-- View baru juga mewarisi default grant Supabase ke anon/authenticated
-- (lubang yang sama yang ditutup 0013 untuk view 0011) — dicabut lagi di sini.
revoke all on v_perkedel_material_movements from public, anon, authenticated;

-- ds_reader/ds_writer membaca lewat view (pola §9.1.1); ds_writer konsisten
-- dengan 0013 (ds_writer = ds_reader + tulis prediksi). service_role diberi
-- select eksplisit agar pola 0013 seragam.
grant select on
  v_perkedel_material_movements,
  perkedel_material_balance
to service_role, ds_reader, ds_writer;

commit;
