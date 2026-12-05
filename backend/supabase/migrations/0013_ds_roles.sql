-- 0013 — role Data Science dan penguatan hak akses view (docs/database-schema.md §9.1, §9.1.1)
--
-- Dua tujuan:
-- 1. Menutup celah 0012: revoke pada view. Loop 0012 membaca pg_tables yang
--    hanya memuat tabel dasar, sedangkan default privileges Supabase memberi
--    SELECT pada view ke anon/authenticated — frontend bisa membaca data
--    penjualan/stok lewat view. Di sini dicabut.
-- 2. Membuat role DS (§9.1.1). View dijalankan dengan hak pemilik (lihat
--    komentar 0011), jadi role DS cukup diberi select pada view dan tetap
--    tanpa akses tabel dasar (RLS tanpa policy menolak non-owner).
--
-- Role dibuat TANPA password. Kredensial diisi manual lewat Supabase
-- Dashboard / SQL editor:
--   alter role ds_reader with login password '<rahasia>';
--   alter role ds_writer with login password '<rahasia>';
-- dan tidak pernah di-commit (aturan "Rahasia dan data" di AGENTS.md).
-- Connection string untuk Streamlit/job DS: DS_DATABASE_URL.

do $$
begin
  if not exists (select 1 from pg_roles where rolname = 'ds_reader') then
    create role ds_reader nologin;
  end if;
  if not exists (select 1 from pg_roles where rolname = 'ds_writer') then
    create role ds_writer nologin;
  end if;
end;
$$;

-- ---------------------------------------------------------------------------
-- 1. Cabut hak view dari klien (melengkapi revoke tabel dasar di 0012).
-- ---------------------------------------------------------------------------
revoke all on
  v_daily_sales, v_hourly_sales, v_hourly_frying, v_perkedel_ratio,
  v_stock_current, v_paket_availability, v_daily_losses,
  v_cancelled_transactions, v_stock_reconciliation
from public, anon, authenticated;

grant select on
  v_daily_sales, v_hourly_sales, v_hourly_frying, v_perkedel_ratio,
  v_stock_current, v_paket_availability, v_daily_losses,
  v_cancelled_transactions, v_stock_reconciliation
to service_role;

-- ---------------------------------------------------------------------------
-- 2. Role DS: hanya view analitik; ds_writer tambah tulis prediksi (D5).
-- ---------------------------------------------------------------------------
grant usage on schema public to ds_reader, ds_writer;

grant select on
  v_daily_sales, v_hourly_sales, v_hourly_frying, v_perkedel_ratio,
  v_stock_current, v_paket_availability, v_daily_losses,
  v_cancelled_transactions, v_stock_reconciliation
to ds_reader;

grant select on
  v_daily_sales, v_hourly_sales, v_hourly_frying, v_perkedel_ratio,
  v_stock_current, v_paket_availability, v_daily_losses,
  v_cancelled_transactions, v_stock_reconciliation
to ds_writer;

grant insert, update on stock_forecasts to ds_writer;
