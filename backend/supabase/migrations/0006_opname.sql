-- 0006 — opname_sessions dan opname_items (docs/database-schema.md §5.9, §5.10)

create table if not exists opname_sessions (
  id         uuid primary key default gen_random_uuid(),
  status     opname_status not null default 'draft',
  opened_by  uuid not null references profiles (id),
  opened_at  timestamptz not null default now(),
  locked_by  uuid references profiles (id),
  locked_at  timestamptz,
  note       text,
  constraint opname_sessions_locked check (
    status <> 'locked' or (locked_by is not null and locked_at is not null)
  )
);

-- Hanya satu sesi draft dalam satu waktu (§5.9).
create unique index if not exists opname_sessions_single_draft_uniq
  on opname_sessions (status) where status = 'draft';

create table if not exists opname_items (
  id           uuid primary key default gen_random_uuid(),
  session_id   uuid not null references opname_sessions (id) on delete cascade,
  product_id   uuid not null references products (id) on delete restrict,
  location     stock_location not null,
  system_qty   integer not null check (system_qty >= 0),
  physical_qty integer check (physical_qty >= 0),
  diff         integer generated always as (physical_qty - system_qty) stored,
  checked_at   timestamptz,
  unique (session_id, product_id, location)
);

create index if not exists opname_items_session_checked_idx
  on opname_items (session_id) where physical_qty is not null;
