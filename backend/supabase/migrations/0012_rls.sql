-- 0012 — RLS, hak akses, dan trigger penjaga (docs/database-schema.md §7 pembuka, §9)
-- Frontend tidak pernah membaca tabel (keputusan D2): RLS aktif tanpa policy,
-- akses hanya lewat backend yang memakai service_role.

-- ---------------------------------------------------------------------------
-- 9.1 RLS
-- ---------------------------------------------------------------------------
do $$
declare
  v_table text;
begin
  for v_table in
    select tablename from pg_tables
     where schemaname = 'public'
       and tablename <> 'spatial_ref_sys'
  loop
    execute format('alter table public.%I enable row level security', v_table);
  end loop;
end;
$$;

do $$
declare
  v_table text;
begin
  for v_table in
    select tablename from pg_tables where schemaname = 'public'
  loop
    execute format('revoke all on table public.%I from public, anon, authenticated', v_table);
  end loop;
end;
$$;

-- ---------------------------------------------------------------------------
-- 7 pembuka: cabut EXECUTE fungsi dari klien.
-- Tanpa ini, fungsi security definer bisa dipanggil lewat /rest/v1/rpc/ dan
-- melewati RLS, sehingga matriks hak akses §9.2 hilang seluruhnya.
-- ---------------------------------------------------------------------------
do $$
begin
  revoke execute on all functions in schema public from public, anon, authenticated;

  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on all functions in schema public to service_role;
    execute 'alter default privileges for role postgres in schema public
             revoke execute on functions from public, anon, authenticated';
  end if;
end;
$$;

-- ---------------------------------------------------------------------------
-- Ledger append-only: update/delete ditolak trigger, bukan sekadar konvensi.
-- ---------------------------------------------------------------------------
create or replace function fn_stock_movements_append_only()
returns trigger
language plpgsql
as $$
begin
  raise exception 'FORBIDDEN: stock_movements bersifat append-only (tidak boleh % )', lower(tg_op)
    using errcode = 'P0001';
end;
$$;

drop trigger if exists trg_stock_movements_append_only on stock_movements;
create trigger trg_stock_movements_append_only
  before update or delete on stock_movements
  for each row execute function fn_stock_movements_append_only();

-- ---------------------------------------------------------------------------
-- 9.3 Baris saldo dan ambang dibuat di muka.
-- Tanpa ini, produk yang belum pernah bergerak tidak ikut dihitung opname.
-- ---------------------------------------------------------------------------
create or replace function fn_sync_stock_rows()
returns trigger
language plpgsql
as $$
begin
  -- Perubahan kategori/track_stock pada produk berjejak ditolak diam-diam?
  -- Tidak: tolak dengan kode kontrak agar backend bisa membalas 409.
  if tg_op = 'UPDATE' and (old.kategori is distinct from new.kategori
                           or old.track_stock is distinct from new.track_stock) then
    if exists (select 1 from stock_movements  where product_id = new.id)
       or exists (select 1 from transaction_items where product_id = new.id)
       or exists (select 1 from opname_items  where product_id = new.id)
       -- §9.4: paket_items dihitung dua sisi — sebagai induk resep maupun komponen.
       or exists (select 1 from paket_items
                   where paket_product_id = new.id or component_product_id = new.id)
       or exists (select 1 from stock_forecasts where product_id = new.id) then
      raise exception 'PRODUCT_HAS_HISTORY: kategori/track_stock % tidak boleh diubah karena sudah punya riwayat', new.nama
        using errcode = 'P0001';
    end if;
  end if;

  if new.kategori = 'paket' or not new.track_stock then
    delete from stock_balances   where product_id = new.id;
    delete from stock_thresholds where product_id = new.id;
    return new;
  end if;

  insert into stock_balances (product_id, location, qty)
  select new.id, loc.location, 0
    from unnest(
      case new.kategori
        when 'potongan_ayam' then array['freezer', 'etalase']::stock_location[]
        else array['gudang']::stock_location[]
      end
    ) as loc(location)
  on conflict (product_id, location) do nothing;

  insert into stock_thresholds (product_id, location, min_stock)
  select new.id, loc.location, null
    from unnest(
      case new.kategori
        when 'potongan_ayam' then array['freezer', 'etalase']::stock_location[]
        else array['gudang']::stock_location[]
      end
    ) as loc(location)
  on conflict (product_id, location) do nothing;

  -- track_stock true -> false: hapus baris saldo/ambang produk itu.
  if tg_op = 'UPDATE' and not new.track_stock then
    delete from stock_balances   where product_id = new.id;
    delete from stock_thresholds where product_id = new.id;
  end if;

  return new;
end;
$$;

drop trigger if exists trg_products_sync_stock_rows on products;
create trigger trg_products_sync_stock_rows
  after insert or update of kategori, track_stock on products
  for each row execute function fn_sync_stock_rows();

-- Backfill sekali untuk produk yang sudah ada sebelum trigger dipasang.
insert into stock_balances (product_id, location, qty)
select p.id, loc.location, 0
  from products p
  cross join lateral (
    select unnest(
      case p.kategori
        when 'potongan_ayam' then array['freezer', 'etalase']::stock_location[]
        else array['gudang']::stock_location[]
      end
    ) as location
  ) loc
 where p.kategori <> 'paket' and p.track_stock
on conflict (product_id, location) do nothing;

insert into stock_thresholds (product_id, location, min_stock)
select p.id, loc.location, null
  from products p
  cross join lateral (
    select unnest(
      case p.kategori
        when 'potongan_ayam' then array['freezer', 'etalase']::stock_location[]
        else array['gudang']::stock_location[]
      end
    ) as location
  ) loc
 where p.kategori <> 'paket' and p.track_stock
on conflict (product_id, location) do nothing;

-- ---------------------------------------------------------------------------
-- 7 pembuka (blok penutup): revoke dieksekusi SEKALI LAGI di akhir file.
-- fn_stock_movements_append_only dan fn_sync_stock_rows dibuat SETELAH blok
-- revoke pertama, sehingga keduanya mendapat ACL default PUBLIC EXECUTE lagi
-- (terbukti lewat audit keamanan: fn_settle_payment yang dibuat ulang lewat
-- koneksi MCP juga kembali terbuka untuk anon). ALTER DEFAULT PRIVILEGES
-- tidak menahan PUBLIC EXECUTE untuk objek yang dibuat lewat jalur lain.
-- Blok penutup ini menjamin ACL akhir benar; WAJIB diulang setiap kali
-- fungsi baru dibuat, dan dicek lewat tests/05_acl_regression.sql.
-- ---------------------------------------------------------------------------
revoke execute on all functions in schema public from public, anon, authenticated;
grant execute on all functions in schema public to service_role;

revoke all on sequence stock_movements_id_seq from public, anon, authenticated;
grant all on sequence stock_movements_id_seq to service_role;
