-- 0002 — profiles dan trigger updated_at (docs/database-schema.md §5.1)
-- Role disimpan di sini, bukan di token frontend (keputusan D2).

create or replace function fn_set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

create table if not exists profiles (
  id         uuid primary key references auth.users (id) on delete cascade,
  nama       text not null check (char_length(btrim(nama)) between 1 and 80),
  role       user_role not null,
  is_active  boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists profiles_role_active_idx on profiles (role) where is_active;

drop trigger if exists trg_profiles_updated_at on profiles;
create trigger trg_profiles_updated_at
  before update on profiles
  for each row execute function fn_set_updated_at();
