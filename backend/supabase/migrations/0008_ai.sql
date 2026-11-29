-- 0008 — chat_logs dan reviews (docs/database-schema.md §5.12, §5.13)

create table if not exists chat_logs (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null references profiles (id) on delete restrict,
  question    text not null check (char_length(btrim(question)) >= 1),
  intent      text check (intent in ('cek_stok_potongan', 'cek_omzet', 'tanya_sop', 'keluhan', 'out_of_scope')),
  confidence  numeric(5,4) check (confidence >= 0 and confidence <= 1),
  answer      text,
  source      chat_source not null,
  latency_ms  integer check (latency_ms >= 0),
  created_at  timestamptz not null default now()
);

create index if not exists chat_logs_created_idx on chat_logs (created_at desc);
create index if not exists chat_logs_intent_idx on chat_logs (intent);

create table if not exists reviews (
  id         uuid primary key default gen_random_uuid(),
  isi        text not null check (char_length(btrim(isi)) >= 1),
  sentiment  sentiment_label,
  confidence numeric(5,4) check (confidence >= 0 and confidence <= 1),
  created_by uuid not null references profiles (id),
  is_dummy   boolean not null default false,
  created_at timestamptz not null default now()
);

create index if not exists reviews_created_idx on reviews (created_at desc);
create index if not exists reviews_sentiment_idx on reviews (sentiment);
