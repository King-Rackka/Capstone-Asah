-- 0007 — stock_balances dan stock_movements (docs/database-schema.md §5.3, §5.4)
-- Ledger append-only. Saldo hanya diubah fungsi Postgres (§7).

create table if not exists stock_balances (
  product_id uuid not null references products (id) on delete cascade,
  location   stock_location not null,
  -- Aturan bisnis "stok tidak boleh negatif" dijaga di database.
  qty        integer not null default 0 check (qty >= 0),
  updated_at timestamptz not null default now(),
  primary key (product_id, location)
);

create index if not exists stock_balances_location_idx on stock_balances (location);

create table if not exists stock_movements (
  id                 bigserial primary key,
  product_id         uuid not null references products (id) on delete restrict,
  type               movement_type not null,
  from_location      stock_location,
  to_location        stock_location,
  qty                integer not null check (qty > 0),
  transaction_id     uuid references transactions (id) on delete restrict,
  opname_session_id  uuid references opname_sessions (id),
  closing_session_id uuid references closing_sessions (id),
  reason             text,
  note               text,
  is_dummy           boolean not null default false,
  created_by         uuid not null references profiles (id),
  created_at         timestamptz not null default now(),
  -- Bentuk sah per tipe persis §5.4.1. closing_session_id wajib untuk
  -- sisa_ke_perkedel dan opsional untuk produksi_perkedel.
  constraint stock_movements_shape check (
       (type = 'masuk' and from_location is null and to_location in ('freezer', 'gudang') and transaction_id is null)
    or (type = 'goreng' and from_location = 'freezer' and to_location = 'etalase' and transaction_id is null)
    or (type = 'jual' and from_location in ('etalase', 'gudang') and to_location is null and transaction_id is not null)
    or (type = 'alokasi_perkedel' and from_location is null and to_location is null and transaction_id is null)
    or (type = 'sisa_ke_perkedel' and from_location = 'etalase' and to_location is null and transaction_id is null and closing_session_id is not null)
    or (type = 'produksi_perkedel' and from_location is null and to_location = 'gudang' and transaction_id is null)
    or (type = 'koreksi' and num_nonnulls(from_location, to_location) = 1 and transaction_id is null and reason is not null)
  )
);

create index if not exists stock_movements_created_idx on stock_movements (created_at);
create index if not exists stock_movements_type_created_idx on stock_movements (type, created_at);
create index if not exists stock_movements_product_created_idx on stock_movements (product_id, created_at);
create index if not exists stock_movements_transaction_idx on stock_movements (transaction_id);
create index if not exists stock_movements_opname_idx on stock_movements (opname_session_id);
create index if not exists stock_movements_closing_idx on stock_movements (closing_session_id);
