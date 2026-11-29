-- 0001 — extension dan enum domain (docs/database-schema.md §4)
-- Urutan file mengikuti §6. Jangan menjalankan ulang file ini di database
-- yang sudah memilikinya; seluruh migrasi idempoten hanya lewat "if not exists"
-- pada objek yang mendukungnya.

create extension if not exists pgcrypto;

do $$
begin
  if not exists (select 1 from pg_type where typname = 'user_role') then
    create type user_role as enum ('staf_dapur', 'kasir', 'owner');
  end if;
  if not exists (select 1 from pg_type where typname = 'product_category') then
    create type product_category as enum ('potongan_ayam', 'paket', 'nasi', 'perkedel', 'minuman', 'es_krim', 'lainnya');
  end if;
  if not exists (select 1 from pg_type where typname = 'product_unit') then
    create type product_unit as enum ('potong', 'porsi', 'buah', 'gelas', 'botol', 'paket');
  end if;
  if not exists (select 1 from pg_type where typname = 'stock_location') then
    create type stock_location as enum ('freezer', 'etalase', 'gudang');
  end if;
  if not exists (select 1 from pg_type where typname = 'movement_type') then
    create type movement_type as enum ('masuk', 'goreng', 'jual', 'alokasi_perkedel', 'sisa_ke_perkedel', 'produksi_perkedel', 'koreksi');
  end if;
  if not exists (select 1 from pg_type where typname = 'transaction_channel') then
    create type transaction_channel as enum ('offline', 'whatsapp', 'ojol');
  end if;
  if not exists (select 1 from pg_type where typname = 'payment_method') then
    create type payment_method as enum ('tunai', 'qr');
  end if;
  if not exists (select 1 from pg_type where typname = 'payment_status') then
    create type payment_status as enum ('pending', 'paid', 'failed');
  end if;
  if not exists (select 1 from pg_type where typname = 'transaction_status') then
    create type transaction_status as enum ('draft', 'confirmed', 'cancelled');
  end if;
  if not exists (select 1 from pg_type where typname = 'cancel_reason_code') then
    create type cancel_reason_code as enum ('salah_input', 'pelanggan_batal', 'ojol_batal', 'stok_habis', 'lainnya');
  end if;
  if not exists (select 1 from pg_type where typname = 'loss_bearer') then
    create type loss_bearer as enum ('kasir', 'toko');
  end if;
  if not exists (select 1 from pg_type where typname = 'closing_status') then
    create type closing_status as enum ('open', 'closed');
  end if;
  if not exists (select 1 from pg_type where typname = 'opname_status') then
    create type opname_status as enum ('draft', 'locked');
  end if;
  if not exists (select 1 from pg_type where typname = 'chat_source') then
    create type chat_source as enum ('database', 'rag', 'fallback', 'out_of_scope', 'keluhan');
  end if;
  if not exists (select 1 from pg_type where typname = 'sentiment_label') then
    create type sentiment_label as enum ('positif', 'negatif');
  end if;
end;
$$;
