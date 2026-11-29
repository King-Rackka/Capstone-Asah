-- 0004 — closing_sessions (docs/database-schema.md §5.11)
-- Satu baris = satu siklus buka → tutup. business_date boleh berulang
-- karena toko bisa tutup lalu buka lagi di hari yang sama.

create table if not exists closing_sessions (
  id              uuid primary key default gen_random_uuid(),
  business_date   date not null,
  session_no      integer not null check (session_no >= 1),
  status          closing_status not null default 'open',
  opened_by       uuid not null references profiles (id),
  opened_at       timestamptz not null default now(),
  closed_by       uuid references profiles (id),
  closed_at       timestamptz,
  total_omzet     numeric(12,2) check (total_omzet >= 0),
  total_transaksi integer check (total_transaksi >= 0),
  note            text,
  constraint closing_sessions_closed check (
    status <> 'closed'
    or (closed_by is not null and closed_at is not null
        and total_omzet is not null and total_transaksi is not null)
  )
);

create index if not exists closing_sessions_date_idx
  on closing_sessions (business_date desc, session_no);

create unique index if not exists closing_sessions_date_session_uniq
  on closing_sessions (business_date, session_no);

-- Hanya satu sesi terbuka di seluruh sistem (§5.11).
create unique index if not exists closing_sessions_single_open_uniq
  on closing_sessions (status) where status = 'open';
