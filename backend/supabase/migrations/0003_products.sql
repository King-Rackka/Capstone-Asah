-- 0003 — products, paket_items, stock_thresholds (docs/database-schema.md §5.2, §5.3.1, §5.8)
-- Lokasi penyimpanan diturunkan dari kategori, bukan kolom tersendiri (§5.2).

create table if not exists products (
  id          uuid primary key default gen_random_uuid(),
  nama        text not null,
  kategori    product_category not null,
  unit        product_unit not null,
  harga       numeric(12,2) not null check (harga >= 0),
  is_active   boolean not null default true,
  track_stock boolean not null default true,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),
  constraint products_paket_unit check (
    (kategori = 'paket' and unit = 'paket')
    or (kategori <> 'paket' and unit <> 'paket')
  )
);

-- Nama unik hanya di antara produk aktif, sehingga nama produk lama yang
-- dinonaktifkan bisa dipakai ulang (§5.2).
create unique index if not exists products_nama_active_uniq
  on products (lower(nama)) where is_active;

create index if not exists products_kategori_active_idx
  on products (kategori) where is_active;

drop trigger if exists trg_products_updated_at on products;
create trigger trg_products_updated_at
  before update on products
  for each row execute function fn_set_updated_at();

-- Resep paket: satu baris = satu komponen tetap, menunjuk produk spesifik (§5.8).
create table if not exists paket_items (
  paket_product_id     uuid not null references products (id) on delete cascade,
  component_product_id uuid not null references products (id) on delete restrict,
  qty                  integer not null check (qty > 0),
  primary key (paket_product_id, component_product_id),
  constraint paket_items_not_self check (paket_product_id <> component_product_id)
);

create index if not exists paket_items_component_idx
  on paket_items (component_product_id);

-- Paket bersarang tidak diizinkan: induk wajib kategori 'paket',
-- komponen tidak boleh paket (§5.8).
create or replace function fn_paket_items_no_nested()
returns trigger
language plpgsql
as $$
declare
  v_paket_kategori product_category;
  v_component_kategori product_category;
begin
  select kategori into v_paket_kategori from products where id = new.paket_product_id;
  select kategori into v_component_kategori from products where id = new.component_product_id;

  if v_paket_kategori is distinct from 'paket' then
    raise exception 'VALIDATION_ERROR: induk resep harus produk kategori paket'
      using errcode = 'P0001';
  end if;

  if v_component_kategori = 'paket' then
    raise exception 'VALIDATION_ERROR: komponen paket tidak boleh paket (tidak boleh bersarang)'
      using errcode = 'P0001';
  end if;

  return new;
end;
$$;

drop trigger if exists trg_paket_items_no_nested on paket_items;
create trigger trg_paket_items_no_nested
  before insert or update on paket_items
  for each row execute function fn_paket_items_no_nested();

-- Ambang peringatan stok menipis per produk per lokasi (§5.3.1).
-- null = belum ditetapkan; 0 = ambang sah "ingatkan saat habis".
create table if not exists stock_thresholds (
  product_id uuid not null references products (id) on delete cascade,
  location   stock_location not null,
  min_stock  integer check (min_stock >= 0),
  updated_at timestamptz not null default now(),
  primary key (product_id, location)
);

drop trigger if exists trg_stock_thresholds_updated_at on stock_thresholds;
create trigger trg_stock_thresholds_updated_at
  before update on stock_thresholds
  for each row execute function fn_set_updated_at();
