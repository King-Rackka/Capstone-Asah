-- FS-06: atomicity batch dan validasi produksi perkedel.
begin;

create or replace function fn_move_stock(
  p_product_id uuid,
  p_type movement_type,
  p_qty integer,
  p_actor uuid,
  p_from stock_location default null,
  p_to stock_location default null,
  p_transaction_id uuid default null,
  p_closing_session_id uuid default null,
  p_opname_session_id uuid default null,
  p_reason text default null,
  p_note text default null
) returns stock_movements
language plpgsql
security definer
set search_path = public
as $$
declare
  v_product products;
  v_from_qty integer;
  v_row stock_movements;
begin
  -- 1. qty wajib bilangan bulat > 0.
  if p_qty is null or p_qty <= 0 then
    raise exception 'VALIDATION_ERROR: qty harus bilangan bulat > 0' using errcode = 'P0001';
  end if;

  select * into v_product from products where id = p_product_id;
  if not found then
    raise exception 'VALIDATION_ERROR: produk tidak ditemukan' using errcode = 'P0001';
  end if;

  -- Paket dan produk tanpa saldo tidak punya baris stock_balances.
  if v_product.kategori = 'paket' then
    raise exception 'VALIDATION_ERROR: paket tidak punya saldo sendiri' using errcode = 'P0001';
  end if;
  if not v_product.track_stock then
    raise exception 'VALIDATION_ERROR: produk % tidak mencatat stok', v_product.nama using errcode = 'P0001';
  end if;

  -- 2. Bentuk sah per tipe (§5.4.1), termasuk kolom sesi.
  if p_type = 'masuk' then
    if p_from is not null
       or (p_to is distinct from 'freezer' and p_to is distinct from 'gudang')
       or p_transaction_id is not null then
      raise exception 'VALIDATION_ERROR: bentuk movement masuk tidak sah' using errcode = 'P0001';
    end if;

  elsif p_type = 'goreng' then
    if p_from is distinct from 'freezer' or p_to is distinct from 'etalase'
       or p_transaction_id is not null then
      raise exception 'VALIDATION_ERROR: bentuk movement goreng tidak sah' using errcode = 'P0001';
    end if;

  elsif p_type = 'jual' then
    if p_from is null or p_to is not null or p_transaction_id is null then
      raise exception 'VALIDATION_ERROR: bentuk movement jual tidak sah' using errcode = 'P0001';
    end if;

  elsif p_type = 'sisa_ke_perkedel' then
    if p_from is distinct from 'etalase' or p_to is not null
       or p_transaction_id is not null or p_closing_session_id is null then
      raise exception 'VALIDATION_ERROR: sisa_ke_perkedel wajib dari etalase dan punya sesi tutup' using errcode = 'P0001';
    end if;

  elsif p_type = 'produksi_perkedel' then
    if v_product.kategori <> 'perkedel' then
      raise exception 'VALIDATION_ERROR: produksi perkedel hanya untuk kategori perkedel' using errcode = 'P0001';
    end if;
    if p_from is not null or p_to is distinct from 'gudang' or p_transaction_id is not null then
      raise exception 'VALIDATION_ERROR: bentuk movement produksi_perkedel tidak sah' using errcode = 'P0001';
    end if;

  elsif p_type = 'koreksi' then
    if num_nonnulls(p_from, p_to) <> 1 or p_transaction_id is not null
       or p_reason is null or char_length(btrim(p_reason)) = 0 then
      raise exception 'VALIDATION_ERROR: koreksi wajib satu lokasi dan alasan' using errcode = 'P0001';
    end if;
  end if;

  -- 3. Kategori menentukan lokasi yang sah.
  if v_product.kategori = 'potongan_ayam' then
    if (p_from is not null and p_from is distinct from 'freezer' and p_from is distinct from 'etalase')
       or (p_to is not null and p_to is distinct from 'freezer' and p_to is distinct from 'etalase') then
      raise exception 'VALIDATION_ERROR: % hanya boleh di freezer atau etalase', v_product.nama using errcode = 'P0001';
    end if;
  else
    if (p_from is not null and p_from is distinct from 'gudang')
       or (p_to is not null and p_to is distinct from 'gudang') then
      raise exception 'VALIDATION_ERROR: % hanya boleh di gudang', v_product.nama using errcode = 'P0001';
    end if;
  end if;

  -- Kasir hanya memotong stok dari lokasi jual kategori ini.
  if p_type = 'jual' and p_from is distinct from fn_sales_location(v_product.kategori) then
    raise exception 'VALIDATION_ERROR: % hanya dijual dari %', v_product.nama, fn_sales_location(v_product.kategori) using errcode = 'P0001';
  end if;

  -- 4. Kunci baris asal, pastikan cukup.
  if p_from is not null then
    select qty into v_from_qty
      from stock_balances
     where product_id = p_product_id and location = p_from
       for update;

    if not found then
      raise exception 'STOCK_INSUFFICIENT: % tidak punya saldo di %', v_product.nama, p_from using errcode = 'P0001';
    end if;
    if v_from_qty < p_qty then
      raise exception 'STOCK_INSUFFICIENT: % di % sisa %, butuh %', v_product.nama, p_from, v_from_qty, p_qty using errcode = 'P0001';
    end if;

    -- 5. Kurangi saldo asal.
    update stock_balances
       set qty = qty - p_qty, updated_at = now()
     where product_id = p_product_id and location = p_from;
  end if;

  -- 5b. Tambah saldo tujuan.
  if p_to is not null then
    insert into stock_balances (product_id, location, qty, updated_at)
    values (p_product_id, p_to, p_qty, now())
    on conflict (product_id, location)
      do update set qty = stock_balances.qty + excluded.qty, updated_at = now();
  end if;

  -- 6. Catat ledger.
  insert into stock_movements (
    product_id, type, from_location, to_location, qty,
    transaction_id, opname_session_id, closing_session_id,
    reason, note, created_by
  ) values (
    p_product_id, p_type, p_from, p_to, p_qty,
    p_transaction_id, p_opname_session_id, p_closing_session_id,
    p_reason, p_note, p_actor
  ) returning * into v_row;

  return v_row;
end;
$$;

create or replace function public.fn_stock_in_batch(p_actor uuid, p_items jsonb, p_note text default null)
returns jsonb
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_item jsonb;
  v_product products;
  v_pid uuid;
  v_qty integer;
  v_alokasi integer;
  v_total integer;
  v_location stock_location;
  v_hasil jsonb := '[]'::jsonb;
begin
  if p_items is null or jsonb_typeof(p_items) is distinct from 'array' then
    raise exception 'VALIDATION_ERROR: items wajib array' using errcode = 'P0001';
  end if;
  if jsonb_array_length(p_items) = 0 then
    raise exception 'VALIDATION_ERROR: items tidak boleh kosong' using errcode = 'P0001';
  end if;
  if exists (select 1 from jsonb_array_elements(p_items) as x(item)
      group by (item->>'product_id')::uuid having count(*) > 1) then
    raise exception 'VALIDATION_ERROR: Ada produk yang duplikat dalam daftar stok masuk' using errcode = 'P0001';
  end if;
  for v_item in select value from jsonb_array_elements(p_items) loop
    v_pid := (v_item->>'product_id')::uuid;
    v_qty := (v_item->>'qty')::integer;
    if v_qty is null or v_qty not between 1 and 999 then
      raise exception 'VALIDATION_ERROR: qty harus 1 sampai 999' using errcode = 'P0001';
    end if;
    select * into v_product from products where id = v_pid;
    if not found then
      raise exception 'VALIDATION_ERROR: produk tidak ditemukan' using errcode = 'P0001';
    end if;
    v_alokasi := coalesce((v_item->>'alokasi_perkedel')::integer, 0);
    v_total := (v_item->>'total_potong')::integer;
    if v_alokasi < 0 or v_alokasi > 999 then
      raise exception 'VALIDATION_ERROR: alokasi perkedel tidak sah' using errcode = 'P0001';
    end if;
    if v_alokasi > 0 and (v_product.kategori <> 'potongan_ayam' or v_total is null or v_qty + v_alokasi <> v_total) then
      raise exception 'VALIDATION_ERROR: alokasi hanya untuk ayam dan qty + alokasi harus sama dengan total_potong' using errcode = 'P0001';
    end if;
    v_location := case when v_product.kategori = 'potongan_ayam' then 'freezer'::stock_location else 'gudang'::stock_location end;
    perform fn_move_stock(p_product_id => v_pid, p_type => 'masuk', p_qty => v_qty, p_actor => p_actor, p_to => v_location, p_note => p_note);
    if v_alokasi > 0 then
      perform fn_log_perkedel_allocation(v_pid, v_alokasi, p_actor, p_note);
    end if;
    v_hasil := v_hasil || jsonb_build_array(jsonb_build_object('product_id', v_pid, 'nama', v_product.nama, 'masuk', v_qty, 'lokasi', v_location, 'alokasi_perkedel', v_alokasi));
  end loop;
  return jsonb_build_object('diisi', v_hasil);
end;
$$;
revoke all on function public.fn_stock_in_batch(uuid, jsonb, text) from public, anon, authenticated;
grant execute on function public.fn_stock_in_batch(uuid, jsonb, text) to service_role;

create or replace function public.fn_fry_batch(p_actor uuid, p_items jsonb, p_note text default null)
returns jsonb
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_item jsonb;
  v_product products;
  v_pid uuid;
  v_qty integer;
  v_alokasi integer;
  v_total integer;
  v_location stock_location;
  v_hasil jsonb := '[]'::jsonb;
begin
  if p_items is null or jsonb_typeof(p_items) is distinct from 'array' then
    raise exception 'VALIDATION_ERROR: items wajib array' using errcode = 'P0001';
  end if;
  if jsonb_array_length(p_items) = 0 then
    raise exception 'VALIDATION_ERROR: items tidak boleh kosong' using errcode = 'P0001';
  end if;
  for v_item in select value from jsonb_array_elements(p_items) loop
    v_pid := (v_item->>'product_id')::uuid;
    v_qty := (v_item->>'qty')::integer;
    if v_qty is null or v_qty not between 1 and 999 then
      raise exception 'VALIDATION_ERROR: qty harus 1 sampai 999' using errcode = 'P0001';
    end if;
    perform fn_move_stock(p_product_id => v_pid, p_type => 'goreng', p_qty => v_qty, p_actor => p_actor, p_from => 'freezer', p_to => 'etalase', p_note => p_note);
  end loop;
  return jsonb_build_object('digoreng', jsonb_array_length(p_items));
end;
$$;
revoke all on function public.fn_fry_batch(uuid, jsonb, text) from public, anon, authenticated;
grant execute on function public.fn_fry_batch(uuid, jsonb, text) to service_role;

create or replace function public.fn_perkedel_production_batch(p_actor uuid, p_items jsonb, p_note text default null)
returns jsonb
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_item jsonb;
  v_product products;
  v_pid uuid;
  v_qty integer;
  v_alokasi integer;
  v_total integer;
  v_location stock_location;
  v_hasil jsonb := '[]'::jsonb;
begin
  if p_items is null or jsonb_typeof(p_items) is distinct from 'array' then
    raise exception 'VALIDATION_ERROR: items wajib array' using errcode = 'P0001';
  end if;
  if jsonb_array_length(p_items) = 0 then
    raise exception 'VALIDATION_ERROR: items tidak boleh kosong' using errcode = 'P0001';
  end if;
  for v_item in select value from jsonb_array_elements(p_items) loop
    v_pid := (v_item->>'product_id')::uuid;
    v_qty := (v_item->>'qty')::integer;
    if v_qty is null or v_qty not between 1 and 999 then
      raise exception 'VALIDATION_ERROR: qty harus 1 sampai 999' using errcode = 'P0001';
    end if;
    perform fn_move_stock(p_product_id => v_pid, p_type => 'produksi_perkedel', p_qty => v_qty, p_actor => p_actor, p_to => 'gudang', p_note => p_note);
  end loop;
  return jsonb_build_object('diproduksi', jsonb_array_length(p_items));
end;
$$;
revoke all on function public.fn_perkedel_production_batch(uuid, jsonb, text) from public, anon, authenticated;
grant execute on function public.fn_perkedel_production_batch(uuid, jsonb, text) to service_role;

commit;
