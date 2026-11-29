-- 0009 — stock_forecasts (docs/database-schema.md §5.14)
-- Ditulis job batch DS (keputusan D5), dibaca FS-11.

create table if not exists stock_forecasts (
  forecast_date date not null,
  product_id    uuid not null references products (id) on delete restrict,
  predicted_qty numeric(10,2) not null check (predicted_qty >= 0),
  model_version text not null,
  created_at    timestamptz not null default now(),
  primary key (forecast_date, product_id, model_version)
);

create index if not exists stock_forecasts_date_idx on stock_forecasts (forecast_date);
