-- 0005 — transactions dan transaction_items (docs/database-schema.md §5.5, §5.6)
-- status (sah/tidak) terpisah dari payment_status (uang masuk/tidak) §5.5.

create table if not exists transactions (
  id                 uuid primary key default gen_random_uuid(),
  client_ref         uuid not null unique,
  kasir_id           uuid not null references profiles (id) on delete restrict,
  channel            transaction_channel not null default 'offline',
  payment_method     payment_method not null default 'tunai',
  payment_status     payment_status not null default 'paid',
  payment_ref        text,
  paid_at            timestamptz,
  status             transaction_status not null default 'confirmed',
  total              numeric(12,2) not null check (total >= 0),
  total_verified     boolean not null default false,
  loss_amount        numeric(12,2) not null default 0 check (loss_amount >= 0),
  loss_bearer        loss_bearer,
  loss_settled_at    timestamptz,
  cancel_reason_code cancel_reason_code,
  cancel_reason      text,
  cancelled_by       uuid references profiles (id),
  cancelled_at       timestamptz,
  note               text,
  is_dummy           boolean not null default false,
  created_at         timestamptz not null default now(),
  constraint transactions_paid_at check (payment_status <> 'paid' or paid_at is not null),
  constraint transactions_cancel check (
    status <> 'cancelled'
    or (cancel_reason_code is not null
        and cancel_reason is not null and length(btrim(cancel_reason)) >= 5
        and cancelled_by is not null
        and cancelled_at is not null)
  ),
  constraint transactions_loss check (loss_amount = 0 or status = 'cancelled'),
  constraint transactions_loss_bearer check (loss_amount = 0 or loss_bearer is not null)
);

create index if not exists transactions_created_idx on transactions (created_at desc);
create index if not exists transactions_kasir_idx on transactions (kasir_id, created_at desc);
create index if not exists transactions_not_confirmed_idx
  on transactions (status) where status <> 'confirmed';

create table if not exists transaction_items (
  id             uuid primary key default gen_random_uuid(),
  transaction_id uuid not null references transactions (id) on delete cascade,
  product_id     uuid not null references products (id) on delete restrict,
  qty            integer not null check (qty > 0),
  unit_price     numeric(12,2) not null check (unit_price >= 0),
  subtotal       numeric(12,2) not null check (subtotal >= 0),
  parent_item_id uuid references transaction_items (id) on delete cascade,
  is_from_paket  boolean not null default false,
  constraint transaction_items_subtotal check (subtotal = qty * unit_price)
);

create index if not exists transaction_items_transaction_idx on transaction_items (transaction_id);
create index if not exists transaction_items_product_idx on transaction_items (product_id);
create index if not exists transaction_items_parent_idx on transaction_items (parent_item_id);
