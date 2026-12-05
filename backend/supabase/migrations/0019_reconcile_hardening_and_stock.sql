-- FS-07: rekonsiliasi hardening 0015, batch 0016, recovery 0017, closing 0018.
-- Jalankan pada database testing terlebih dahulu. Tidak ada perubahan data langsung.
BEGIN;
SET LOCAL search_path = public;

create or replace function fn_assert_active(p_actor uuid)
returns void
language plpgsql
security definer
set search_path = public
as $$
declare
  v_active boolean;
begin
  select is_active into v_active from profiles where id = p_actor;
  if not found then
    raise exception 'FORBIDDEN: pelaku tidak dikenal' using errcode = 'P0001';
  end if;
  if not v_active then
    raise exception 'FORBIDDEN: akun dinonaktifkan' using errcode = 'P0001';
  end if;
end;
$$;

create or replace function fn_move_stock_internal(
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
  if p_qty is null or p_qty <= 0 then
    raise exception 'VALIDATION_ERROR: qty harus bilangan bulat > 0' using errcode = 'P0001';
  end if;

  select * into v_product from products where id = p_product_id;
  if not found then
    raise exception 'VALIDATION_ERROR: produk tidak ditemukan' using errcode = 'P0001';
  end if;

  if v_product.kategori = 'paket' then
    raise exception 'VALIDATION_ERROR: paket tidak punya saldo sendiri' using errcode = 'P0001';
  end if;
  if not v_product.track_stock then
    raise exception 'VALIDATION_ERROR: produk % tidak mencatat stok', v_product.nama using errcode = 'P0001';
  end if;

  -- N-3: produksi_perkedel hanya untuk produk kategori perkedel.
  if p_type = 'produksi_perkedel' and v_product.kategori <> 'perkedel' then
    raise exception 'VALIDATION_ERROR: produksi perkedel hanya untuk produk kategori perkedel' using errcode = 'P0001';
  end if;

  -- Bentuk sah per tipe (§5.4.1).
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
    if p_from is not null or p_to is distinct from 'gudang' or p_transaction_id is not null then
      raise exception 'VALIDATION_ERROR: bentuk movement produksi_perkedel tidak sah' using errcode = 'P0001';
    end if;
  elsif p_type = 'koreksi' then
    if num_nonnulls(p_from, p_to) <> 1 or p_transaction_id is not null
       or p_reason is null or char_length(btrim(p_reason)) = 0 then
      raise exception 'VALIDATION_ERROR: koreksi wajib satu lokasi dan alasan' using errcode = 'P0001';
    end if;
  end if;

  -- Kategori menentukan lokasi yang sah.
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

  if p_type = 'jual' and p_from is distinct from fn_sales_location(v_product.kategori) then
    raise exception 'VALIDATION_ERROR: % hanya dijual dari %', v_product.nama, fn_sales_location(v_product.kategori) using errcode = 'P0001';
  end if;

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

    update stock_balances
       set qty = qty - p_qty, updated_at = now()
     where product_id = p_product_id and location = p_from;
  end if;

  if p_to is not null then
    insert into stock_balances (product_id, location, qty, updated_at)
    values (p_product_id, p_to, p_qty, now())
    on conflict (product_id, location)
      do update set qty = stock_balances.qty + excluded.qty, updated_at = now();
  end if;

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
  v_role user_role;
begin
  if p_qty is null or p_qty <= 0 then
    raise exception 'VALIDATION_ERROR: qty harus bilangan bulat > 0' using errcode = 'P0001';
  end if;

  -- N-2: aktor wajib dikenal dan aktif.
  perform fn_assert_active(p_actor);
  perform pg_advisory_xact_lock(71007, 1);

  select role into v_role from profiles where id = p_actor;
  if v_role is null then
    raise exception 'FORBIDDEN: pelaku tidak dikenal' using errcode = 'P0001';
  end if;

  if p_type is null then
    raise exception 'VALIDATION_ERROR: tipe mutasi wajib diisi' using errcode = 'P0001';
  elsif p_type = 'alokasi_perkedel' then
    raise exception 'VALIDATION_ERROR: alokasi_perkedel hanya dicatat lewat fn_log_perkedel_allocation' using errcode = 'P0001';
  elsif p_type in ('masuk', 'goreng') then
    if v_role not in ('staf_dapur', 'owner') then
      raise exception 'FORBIDDEN: hanya staf dapur atau owner yang boleh mencatat %', p_type using errcode = 'P0001';
    end if;
  elsif p_type in ('jual', 'sisa_ke_perkedel') then
    if v_role not in ('kasir', 'owner') then
      raise exception 'FORBIDDEN: hanya kasir atau owner yang boleh mencatat %', p_type using errcode = 'P0001';
    end if;
  elsif p_type = 'produksi_perkedel' then
    -- N-3: kasir hanya lewat fn_close_store (jalur internal); jalur langsung
    -- (POST /stock/perkedel-production) adalah staf dapur/owner.
    if v_role not in ('staf_dapur', 'owner') then
      raise exception 'FORBIDDEN: hanya staf dapur atau owner yang bisa mencatat produksi perkedel langsung' using errcode = 'P0001';
    end if;
  elsif p_type = 'koreksi' then
    -- N-4: koreksi owner-only. Auto-koreksi tutup toko oleh kasir kini
    -- ditulis langsung fn_close_store lewat fn_move_stock_internal.
    if v_role <> 'owner' then
      raise exception 'FORBIDDEN: hanya owner yang boleh mengoreksi stok' using errcode = 'P0001';
    end if;
  end if;

  return fn_move_stock_internal(
    p_product_id, p_type, p_qty, p_actor, p_from, p_to,
    p_transaction_id, p_closing_session_id, p_opname_session_id,
    p_reason, p_note
  );
end;
$$;

CREATE OR REPLACE FUNCTION public.fn_create_transaction(p_kasir uuid, p_client_ref uuid, p_channel transaction_channel, p_method payment_method, p_items jsonb, p_total_confirm numeric, p_note text DEFAULT NULL::text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare
  v_existing transactions;
  v_business_date date := (now() at time zone 'Asia/Jakarta')::date;
  v_latest closing_sessions;
  v_item jsonb;
  v_product products;
  v_pid uuid;
  v_qty integer;
  v_total numeric(12,2) := 0;
  v_tx transactions;
  v_tx_id uuid;
  v_pay_status payment_status;
  v_status transaction_status;
  v_paid_at timestamptz;
  v_parent_id uuid;
  v_comp record;
  v_req record;
  v_avail_qty integer;
  v_items jsonb;
  v_low_stock jsonb;
  v_available jsonb;
  v_role user_role;
  v_fp_in text;
  v_fp_db text;
begin
  if p_client_ref is null then
    raise exception 'VALIDATION_ERROR: client_ref wajib diisi' using errcode = 'P0001';
  end if;

  perform fn_assert_active(p_kasir);

  select role into v_role from profiles where id = p_kasir;
  if v_role is null or v_role not in ('kasir', 'owner') then
    raise exception 'FORBIDDEN: hanya kasir atau owner yang bisa membuat transaksi' using errcode = 'P0001';
  end if;

  perform pg_advisory_xact_lock(71007, 1);
  select * into v_existing from transactions where client_ref = p_client_ref;
  if found then
    v_fp_in := null;
    if p_items is not null and jsonb_typeof(p_items) = 'array' then
      begin
        select coalesce(string_agg(pid || ':' || qty::text, ',' order by pid, qty::text), '')
          into v_fp_in
          from (
            select (e ->> 'product_id')::uuid::text as pid, (e ->> 'qty')::integer as qty
              from jsonb_array_elements(p_items) e
          ) t;
      exception when others then
        raise exception 'VALIDATION_ERROR: product_id atau qty pada items tidak valid' using errcode = 'P0001';
      end;
    end if;
    v_fp_in := coalesce(p_channel::text, '') || '|' || coalesce(p_method::text, '') || '|' || coalesce(v_fp_in, '');

    select coalesce(string_agg(product_id::text || ':' || qty::text, ',' order by product_id::text, qty::text), '')
      into v_fp_db
      from transaction_items
     where transaction_id = v_existing.id and parent_item_id is null;
    v_fp_db := v_existing.channel::text || '|' || v_existing.payment_method::text || '|' || coalesce(v_fp_db, '');

    if v_fp_in is distinct from v_fp_db then
      raise exception 'VALIDATION_ERROR: client_ref sudah dipakai untuk pesanan yang berbeda' using errcode = 'P0001';
    end if;

    select coalesce(jsonb_agg(to_jsonb(ti)), '[]'::jsonb) into v_items
      from transaction_items ti where ti.transaction_id = v_existing.id;
    return jsonb_build_object(
      'transaction', to_jsonb(v_existing),
      'items', v_items,
      'low_stock', '[]'::jsonb,
      'available_paket', '[]'::jsonb,
      'deduplicated', true
    );
  end if;

  select * into v_latest from closing_sessions
   where status = 'open' and business_date = v_business_date
   limit 1 for update;
  if not found then
    raise exception 'STORE_NOT_OPEN: buka toko hari ini atau selesaikan sesi sebelumnya' using errcode = 'P0001';
  end if;

  if p_items is null or jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) = 0 then
    raise exception 'VALIDATION_ERROR: items wajib array dan tidak kosong' using errcode = 'P0001';
  end if;

  drop table if exists pg_temp._req;
  create temp table _req (product_id uuid primary key, qty integer not null) on commit drop;

  for v_item in select * from jsonb_array_elements(p_items) loop
    if not (v_item ? 'product_id') or not (v_item ? 'qty') then
      raise exception 'VALIDATION_ERROR: setiap item wajib punya product_id dan qty' using errcode = 'P0001';
    end if;

    if jsonb_typeof(v_item -> 'qty') is distinct from 'number' then
      raise exception 'VALIDATION_ERROR: qty harus berupa angka' using errcode = 'P0001';
    end if;

    begin
      v_pid := (v_item ->> 'product_id')::uuid;
    exception when others then
      raise exception 'VALIDATION_ERROR: product_id tidak valid' using errcode = 'P0001';
    end;

    begin
      v_qty := (v_item ->> 'qty')::integer;
    exception when others then
      raise exception 'VALIDATION_ERROR: qty harus bilangan bulat' using errcode = 'P0001';
    end;

    if v_qty is null or v_qty <= 0 or v_qty > 99 then
      raise exception 'VALIDATION_ERROR: qty harus bilangan bulat 1-99' using errcode = 'P0001';
    end if;

    select * into v_product from products where id = v_pid;
    if not found then
      raise exception 'VALIDATION_ERROR: produk % tidak ditemukan', v_pid using errcode = 'P0001';
    end if;
    if not v_product.is_active then
      raise exception 'VALIDATION_ERROR: produk % nonaktif', v_product.nama using errcode = 'P0001';
    end if;

    v_total := v_total + (v_product.harga * v_qty);

    if v_product.kategori = 'paket' then
      if not exists (select 1 from paket_items where paket_product_id = v_product.id) then
        raise exception 'VALIDATION_ERROR: paket % belum punya resep', v_product.nama using errcode = 'P0001';
      end if;

      for v_comp in
        select pi.component_product_id, pi.qty as comp_qty, p2.nama, p2.is_active, p2.track_stock
          from paket_items pi
          join products p2 on p2.id = pi.component_product_id
         where pi.paket_product_id = v_product.id
      loop
        if not v_comp.is_active then
          raise exception 'VALIDATION_ERROR: paket % tidak bisa dijual: komponen % nonaktif', v_product.nama, v_comp.nama using errcode = 'P0001';
        end if;

        if v_comp.track_stock then
          insert into _req (product_id, qty)
          values (v_comp.component_product_id, v_comp.comp_qty * v_qty)
          on conflict (product_id) do update set qty = _req.qty + excluded.qty;
        end if;
      end loop;
    elsif v_product.track_stock then
      insert into _req (product_id, qty)
      values (v_product.id, v_qty)
      on conflict (product_id) do update set qty = _req.qty + excluded.qty;
    end if;
  end loop;

  for v_req in
    select r.product_id, r.qty, p.nama, fn_sales_location(p.kategori) as loc
      from _req r
      join products p on p.id = r.product_id
     order by r.product_id
  loop
    select qty into v_avail_qty
      from stock_balances
     where product_id = v_req.product_id and location = v_req.loc
       for update;

    if not found or v_avail_qty < v_req.qty then
      raise exception 'STOCK_INSUFFICIENT: % di % sisa %, butuh %',
        v_req.nama, v_req.loc, coalesce(v_avail_qty, 0), v_req.qty using errcode = 'P0001';
    end if;
  end loop;

  if p_total_confirm is null or v_total <> p_total_confirm then
    raise exception 'TOTAL_MISMATCH: total database % tidak sama dengan total dikonfirmasi %',
      v_total, p_total_confirm using errcode = 'P0001';
  end if;

  if p_method = 'tunai' then
    v_pay_status := 'paid';
    v_status := 'confirmed';
    v_paid_at := now();
  else
    v_pay_status := 'pending';
    v_status := 'draft';
    v_paid_at := null;
  end if;

  insert into transactions (
    client_ref, kasir_id, channel, payment_method, payment_status,
    paid_at, status, total, total_verified, note
  ) values (
    p_client_ref, p_kasir, p_channel, p_method, v_pay_status,
    v_paid_at, v_status, v_total, true, p_note
  ) returning * into v_tx;
  v_tx_id := v_tx.id;

  for v_item in select * from jsonb_array_elements(p_items) loop
    v_pid := (v_item ->> 'product_id')::uuid;
    v_qty := (v_item ->> 'qty')::integer;
    select * into v_product from products where id = v_pid;

    if v_product.kategori = 'paket' then
      insert into transaction_items (transaction_id, product_id, qty, unit_price, subtotal, is_from_paket)
      values (v_tx_id, v_product.id, v_qty, v_product.harga, v_product.harga * v_qty, false)
      returning id into v_parent_id;

      for v_comp in
        select pi.component_product_id, pi.qty as comp_qty
          from paket_items pi
         where pi.paket_product_id = v_product.id
      loop
        insert into transaction_items (
          transaction_id, product_id, qty, unit_price, subtotal, parent_item_id, is_from_paket
        ) values (
          v_tx_id, v_comp.component_product_id, v_comp.comp_qty * v_qty, 0, 0, v_parent_id, true
        );
      end loop;
    else
      insert into transaction_items (transaction_id, product_id, qty, unit_price, subtotal)
      values (v_tx_id, v_product.id, v_qty, v_product.harga, v_product.harga * v_qty);
    end if;
  end loop;

  for v_req in
    select r.product_id, r.qty, fn_sales_location(p.kategori) as loc
      from _req r
      join products p on p.id = r.product_id
     order by r.product_id
  loop
    perform fn_move_stock(
      p_product_id := v_req.product_id,
      p_type := 'jual',
      p_qty := v_req.qty,
      p_actor := p_kasir,
      p_from := v_req.loc,
      p_transaction_id := v_tx_id
    );
  end loop;

  select coalesce(jsonb_agg(jsonb_build_object(
           'product_id', sb.product_id, 'nama', p.nama, 'location', sb.location,
           'qty', sb.qty, 'min_stock', st.min_stock)), '[]'::jsonb)
    into v_low_stock
    from stock_balances sb
    join products p on p.id = sb.product_id
    join stock_thresholds st on st.product_id = sb.product_id and st.location = sb.location
   where st.min_stock is not null and sb.qty <= st.min_stock
     and sb.product_id in (select product_id from _req);

  select coalesce(jsonb_agg(jsonb_build_object(
           'paket_product_id', va.paket_product_id, 'paket_nama', va.paket_nama,
           'available', va.available, 'komponen_penghambat', va.komponen_penghambat)), '[]'::jsonb)
    into v_available
    from v_paket_availability va
   where va.paket_product_id in (
     select pi.paket_product_id from paket_items pi
      where pi.component_product_id in (select product_id from _req)
   );

  select coalesce(jsonb_agg(to_jsonb(ti)), '[]'::jsonb) into v_items
    from transaction_items ti where ti.transaction_id = v_tx_id;

  return jsonb_build_object(
    'transaction', to_jsonb(v_tx),
    'items', v_items,
    'low_stock', v_low_stock,
    'available_paket', v_available,
    'deduplicated', false
  );
end;
$function$;

create or replace function fn_void_transaction(
  p_transaction_id uuid,
  p_actor uuid,
  p_reason_code cancel_reason_code,
  p_reason text
) returns transactions
language plpgsql
security definer
set search_path = public
as $$
declare
  v_tx transactions;
  v_role user_role;
  v_bearer loss_bearer;
begin
  perform fn_assert_active(p_actor);

  select * into v_tx from transactions where id = p_transaction_id for update;
  if not found then
    raise exception 'NOT_FOUND: transaksi tidak ditemukan' using errcode = 'P0001';
  end if;

  if v_tx.status not in ('confirmed', 'draft') then
    raise exception 'VALIDATION_ERROR: transaksi sudah dibatalkan' using errcode = 'P0001';
  end if;

  if p_reason_code is null or p_reason is null or char_length(btrim(p_reason)) < 5 then
    raise exception 'VALIDATION_ERROR: kode alasan dan alasan minimal 5 karakter wajib diisi' using errcode = 'P0001';
  end if;

  select role into v_role from profiles where id = p_actor;

  if v_role = 'kasir' and p_reason_code <> 'salah_input' then
    raise exception 'FORBIDDEN: kasir hanya boleh membatalkan dengan alasan salah_input' using errcode = 'P0001';
  end if;

  if v_role = 'kasir' and v_tx.kasir_id is distinct from p_actor then
    raise exception 'FORBIDDEN: kasir hanya bisa membatalkan transaksi miliknya sendiri' using errcode = 'P0001';
  end if;

  v_bearer := case when p_reason_code = 'salah_input' then 'kasir'::loss_bearer
                   else 'toko'::loss_bearer end;

  update transactions
     set status = 'cancelled',
         cancel_reason_code = p_reason_code,
         cancel_reason = p_reason,
         cancelled_by = p_actor,
         cancelled_at = now(),
         loss_amount = total,
         loss_bearer = v_bearer,
         payment_status = case when payment_status = 'pending' then 'failed'::payment_status
                               else payment_status end
   where id = p_transaction_id
   returning * into v_tx;

  return v_tx;
end;
$$;

create or replace function fn_cancel_ojol_order(
  p_transaction_id uuid,
  p_actor uuid,
  p_reason text,
  p_platform text default null
) returns transactions
language plpgsql
security definer
set search_path = public
as $$
declare
  v_tx transactions;
  v_role user_role;
begin
  perform fn_assert_active(p_actor);

  select * into v_tx from transactions where id = p_transaction_id for update;
  if not found then
    raise exception 'NOT_FOUND: transaksi tidak ditemukan' using errcode = 'P0001';
  end if;

  select role into v_role from profiles where id = p_actor;
  if v_role is null or v_role not in ('kasir', 'owner') then
    raise exception 'FORBIDDEN: hanya kasir atau owner yang bisa membatalkan pesanan ojol' using errcode = 'P0001';
  end if;

  if v_tx.channel <> 'ojol' then
    raise exception 'VALIDATION_ERROR: pembatalan ojol hanya untuk transaksi channel ojol' using errcode = 'P0001';
  end if;
  if v_tx.status not in ('confirmed', 'draft') then
    raise exception 'VALIDATION_ERROR: transaksi sudah dibatalkan' using errcode = 'P0001';
  end if;
  if p_reason is null or char_length(btrim(p_reason)) < 5 then
    raise exception 'VALIDATION_ERROR: alasan minimal 5 karakter wajib diisi' using errcode = 'P0001';
  end if;

  update transactions
     set status = 'cancelled',
         cancel_reason_code = 'ojol_batal',
         cancel_reason = p_reason,
         cancelled_by = p_actor,
         cancelled_at = now(),
         loss_amount = total,
         loss_bearer = 'toko',
         payment_status = case when payment_status = 'pending' then 'failed'::payment_status
                               else payment_status end,
         note = case when p_platform is null then note
                     else coalesce(note || ' | ', '') || 'ojol batal - ' || p_platform end
   where id = p_transaction_id
   returning * into v_tx;

  return v_tx;
end;
$$;

create or replace function fn_settle_payment(
  p_transaction_id uuid,
  p_actor uuid,
  p_result payment_status,
  p_switch_to_cash boolean default false
) returns transactions
language plpgsql
security definer
set search_path = public
as $$
declare
  v_tx transactions;
  v_role user_role;
begin
  perform fn_assert_active(p_actor);

  select * into v_tx from transactions where id = p_transaction_id for update;
  if not found then
    raise exception 'NOT_FOUND: transaksi tidak ditemukan' using errcode = 'P0001';
  end if;

  select role into v_role from profiles where id = p_actor;
  if v_role is null or v_role not in ('kasir', 'owner') then
    raise exception 'FORBIDDEN: hanya kasir atau owner yang bisa menyelesaikan pembayaran' using errcode = 'P0001';
  end if;

  if not (v_tx.payment_status = 'pending' and v_tx.status = 'draft')
     and not (v_tx.payment_status = 'failed' and v_tx.status = 'draft') then
    raise exception 'VALIDATION_ERROR: hanya transaksi QR pending atau failed berstatus draft yang bisa diselesaikan' using errcode = 'P0001';
  end if;

  if p_switch_to_cash then
    update transactions
       set payment_method = 'tunai', payment_status = 'paid',
           paid_at = now(), status = 'confirmed'
     where id = p_transaction_id
     returning * into v_tx;
    return v_tx;
  end if;

  if v_tx.payment_status = 'failed' then
    raise exception 'VALIDATION_ERROR: transaksi gagal hanya bisa diganti ke tunai atau di-void' using errcode = 'P0001';
  end if;

  if p_result = 'pending' or p_result is null then
    raise exception 'VALIDATION_ERROR: hasil pelunasan harus paid atau failed' using errcode = 'P0001';
  end if;

  if p_result = 'paid' then
    update transactions
       set payment_status = 'paid', paid_at = now(), status = 'confirmed'
     where id = p_transaction_id
     returning * into v_tx;
  else
    update transactions
       set payment_status = 'failed'
     where id = p_transaction_id
     returning * into v_tx;
  end if;

  return v_tx;
end;
$$;

CREATE OR REPLACE FUNCTION public.fn_open_store(p_actor uuid, p_note text DEFAULT NULL::text)
 RETURNS uuid
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare
  v_date date := (now() at time zone 'Asia/Jakarta')::date;
  v_session_no integer;
  v_id uuid;
  v_role user_role;
begin
  perform fn_assert_active(p_actor);

  select role into v_role from profiles where id = p_actor;
  if v_role is null or v_role not in ('kasir', 'owner') then
    raise exception 'FORBIDDEN: hanya kasir atau owner yang bisa membuka toko' using errcode = 'P0001';
  end if;

  perform pg_advisory_xact_lock(71007, 1);

  -- N-1: toko tidak boleh dibuka selama ada opname draft.
  if exists (select 1 from opname_sessions where status = 'draft') then
    raise exception 'OPNAME_ALREADY_OPEN: masih ada sesi opname draft - selesaikan opname sebelum membuka toko' using errcode = 'P0001';
  end if;

  if exists (select 1 from closing_sessions where status = 'open') then
    raise exception 'STORE_ALREADY_OPEN: tutup sesi yang masih terbuka sebelum membuka lagi' using errcode = 'P0001';
  end if;

  select coalesce(max(session_no), 0) + 1 into v_session_no
    from closing_sessions where business_date = v_date;

  if v_session_no > 1 and (p_note is null or char_length(btrim(p_note)) = 0) then
    raise exception 'VALIDATION_ERROR: alasan buka ulang wajib diisi' using errcode = 'P0001';
  end if;

  insert into closing_sessions (business_date, session_no, status, opened_by, note)
  values (v_date, v_session_no, 'open', p_actor, p_note)
  returning id into v_id;

  return v_id;
end;
$function$;

CREATE OR REPLACE FUNCTION public.fn_close_store(p_actor uuid, p_sisa_etalase jsonb, p_hasil_perkedel jsonb, p_note text DEFAULT NULL::text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare
  v_date date := (now() at time zone 'Asia/Jakarta')::date;
  v_sess closing_sessions;
  v_item jsonb;
  v_product products;
  v_qty integer;
  v_saldo integer;
  v_warnings jsonb := '[]'::jsonb;
  v_total_omzet numeric(12,2);
  v_total_trx integer;
  v_role user_role;
begin
  perform fn_assert_active(p_actor);

  select role into v_role from profiles where id = p_actor;
  if v_role is null or v_role not in ('kasir', 'owner') then
    raise exception 'FORBIDDEN: hanya kasir atau owner yang bisa menutup toko' using errcode = 'P0001';
  end if;

  perform pg_advisory_xact_lock(71007, 1);
  select * into v_sess from closing_sessions
   where status = 'open' and business_date <= v_date
   order by business_date, session_no
   limit 1 for update;
  if not found then
    raise exception 'STORE_NOT_OPEN: tidak ada sesi terbuka' using errcode = 'P0001';
  end if;
  v_date := v_sess.business_date;

  select coalesce(sum(total), 0), count(*)::int
    into v_total_omzet, v_total_trx
    from transactions
   where status = 'confirmed'
     and (created_at at time zone 'Asia/Jakarta')::date = v_date;

  select coalesce(jsonb_agg(jsonb_build_object('transaction_id', t.id, 'total', t.total)), '[]'::jsonb)
    into v_warnings
    from transactions t
   where t.status = 'draft'
     and (t.created_at at time zone 'Asia/Jakarta')::date = v_date;

  if jsonb_array_length(v_warnings) > 0 then
    raise exception 'VALIDATION_ERROR: selesaikan transaksi draft pada tanggal sesi sebelum menutup toko' using errcode = 'P0001';
  end if;

  -- Penutupan tidak boleh melakukan koreksi atau mencatat hasil produksi.
  if jsonb_typeof(coalesce(p_sisa_etalase, '[]'::jsonb)) <> 'array'
     or jsonb_typeof(coalesce(p_hasil_perkedel, '[]'::jsonb)) <> 'array' then
    raise exception 'VALIDATION_ERROR: input harus array' using errcode = 'P0001';
  end if;
  if jsonb_array_length(coalesce(p_hasil_perkedel, '[]'::jsonb)) > 0 then
    raise exception 'VALIDATION_ERROR: catat produksi melalui Persediaan' using errcode = 'P0001';
  end if;
  -- Kunci saldo sebelum validasi; termasuk produk nonaktif yang masih bersaldo.
  perform 1 from stock_balances b join products p on p.id=b.product_id
    where b.location='etalase' and p.kategori='potongan_ayam'
    order by b.product_id for update of b;
  if exists (select 1 from jsonb_array_elements(coalesce(p_sisa_etalase,'[]'::jsonb)) x
    group by x->>'product_id' having count(*)>1) then
    raise exception 'VALIDATION_ERROR: produk duplikat' using errcode = 'P0001';
  end if;
  for v_item in select * from jsonb_array_elements(coalesce(p_sisa_etalase,'[]'::jsonb)) loop
    select * into v_product from products where id=(v_item->>'product_id')::uuid;
    if not found or v_product.kategori <> 'potongan_ayam' or not v_product.track_stock then
      raise exception 'VALIDATION_ERROR: produk ayam tidak valid' using errcode = 'P0001';
    end if;
    v_qty := (v_item->>'qty_sisa')::integer;
    select qty into v_saldo from stock_balances where product_id=v_product.id and location='etalase';
    if v_qty is null or v_qty<=0 or v_saldo is null or v_qty<>v_saldo then
      raise exception 'VALIDATION_ERROR: stok fisik berbeda; koreksi oleh owner terlebih dahulu' using errcode = 'P0001';
    end if;
  end loop;
  if exists (select 1 from stock_balances b join products p on p.id=b.product_id
    where b.location='etalase' and p.kategori='potongan_ayam' and b.qty>0
    and not exists (select 1 from jsonb_array_elements(coalesce(p_sisa_etalase,'[]'::jsonb)) x
      where (x->>'product_id')::uuid=b.product_id)) then
    raise exception 'VALIDATION_ERROR: masih ada stok ayam etalase yang belum dicatat; periksa juga produk nonaktif' using errcode = 'P0001';
  end if;
  for v_item in select * from jsonb_array_elements(coalesce(p_sisa_etalase,'[]'::jsonb)) loop
    perform fn_move_stock(p_product_id := (v_item->>'product_id')::uuid,
      p_type := 'sisa_ke_perkedel', p_qty := (v_item->>'qty_sisa')::integer,
      p_actor := p_actor, p_from := 'etalase', p_closing_session_id := v_sess.id);
  end loop;

  update closing_sessions
     set status = 'closed', closed_by = p_actor, closed_at = now(),
         total_omzet = v_total_omzet, total_transaksi = v_total_trx
   where id = v_sess.id
   returning * into v_sess;

  return jsonb_build_object('session', to_jsonb(v_sess), 'warnings', v_warnings);
end;
$function$;

create or replace function fn_open_opname(p_actor uuid)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
  v_role user_role;
  v_session_id uuid;
begin
  perform fn_assert_active(p_actor);
  perform pg_advisory_xact_lock(71007, 1);

  select role into v_role from profiles where id = p_actor;
  if not found or v_role <> 'owner' then
    raise exception 'FORBIDDEN: hanya owner yang boleh membuka opname' using errcode = 'P0001';
  end if;

  if exists (select 1 from opname_sessions where status = 'draft') then
    raise exception 'OPNAME_ALREADY_OPEN: masih ada sesi opname draft' using errcode = 'P0001';
  end if;

  if exists (select 1 from closing_sessions where status = 'open') then
    raise exception 'STORE_OPEN: opname hanya boleh dibuka di luar jam layanan' using errcode = 'P0001';
  end if;

  insert into opname_sessions (opened_by) values (p_actor) returning id into v_session_id;

  insert into opname_items (session_id, product_id, location, system_qty)
  select v_session_id, sb.product_id, sb.location, sb.qty
    from stock_balances sb;

  return v_session_id;
end;
$$;

create or replace function fn_lock_opname(p_session_id uuid, p_actor uuid)
returns void
language plpgsql
security definer
set search_path = public
as $$
declare
  v_role user_role;
  v_item record;
begin
  perform fn_assert_active(p_actor);
  perform pg_advisory_xact_lock(71007, 1);

  select role into v_role from profiles where id = p_actor;
  if not found or v_role <> 'owner' then
    raise exception 'FORBIDDEN: hanya owner yang boleh mengunci opname' using errcode = 'P0001';
  end if;

  if not exists (select 1 from opname_sessions where id = p_session_id and status = 'draft') then
    raise exception 'OPNAME_LOCKED: sesi opname tidak ditemukan atau sudah terkunci' using errcode = 'P0001';
  end if;

  -- N-1 (cermin): bila toko sempat dibuka selama opname berjalan, kunci ditolak —
  -- system_qty sudah basi dan koreksi akan salah.
  if exists (select 1 from closing_sessions where status = 'open') then
    raise exception 'STORE_OPEN: toko sedang melayani — opname tidak bisa dikunci' using errcode = 'P0001';
  end if;

  update opname_sessions
     set status = 'locked', locked_by = p_actor, locked_at = now()
   where id = p_session_id and status = 'draft';

  for v_item in
    select * from opname_items
     where session_id = p_session_id and physical_qty is not null and diff <> 0
  loop
    if v_item.diff > 0 then
      perform fn_move_stock(
        p_product_id := v_item.product_id, p_type := 'koreksi', p_qty := v_item.diff,
        p_actor := p_actor, p_to := v_item.location,
        p_opname_session_id := p_session_id, p_reason := 'hasil opname'
      );
    else
      perform fn_move_stock(
        p_product_id := v_item.product_id, p_type := 'koreksi', p_qty := abs(v_item.diff),
        p_actor := p_actor, p_from := v_item.location,
        p_opname_session_id := p_session_id, p_reason := 'hasil opname'
      );
    end if;
  end loop;
end;
$$;

create or replace function fn_correct_stock(
  p_product_id uuid,
  p_location stock_location,
  p_qty integer,
  p_direction text,
  p_reason text,
  p_actor uuid,
  p_session_id uuid default null
) returns stock_movements
language plpgsql
security definer
set search_path = public
as $$
declare
  v_role user_role;
begin
  perform fn_assert_active(p_actor);

  select role into v_role from profiles where id = p_actor;
  if not found or v_role <> 'owner' then
    raise exception 'FORBIDDEN: hanya owner yang boleh mengoreksi stok' using errcode = 'P0001';
  end if;

  if p_direction not in ('tambah', 'kurang') then
    raise exception 'VALIDATION_ERROR: arah koreksi harus tambah atau kurang' using errcode = 'P0001';
  end if;
  if p_reason is null or char_length(btrim(p_reason)) = 0 then
    raise exception 'VALIDATION_ERROR: koreksi wajib beralasan' using errcode = 'P0001';
  end if;

  if p_direction = 'tambah' then
    return fn_move_stock(
      p_product_id := p_product_id, p_type := 'koreksi', p_qty := p_qty, p_actor := p_actor,
      p_to := p_location, p_opname_session_id := p_session_id, p_reason := p_reason
    );
  end if;

  return fn_move_stock(
    p_product_id := p_product_id, p_type := 'koreksi', p_qty := p_qty, p_actor := p_actor,
    p_from := p_location, p_opname_session_id := p_session_id, p_reason := p_reason
  );
end;
$$;

create or replace function fn_log_perkedel_allocation(
  p_product_id uuid,
  p_qty integer,
  p_actor uuid,
  p_note text default null
) returns stock_movements
language plpgsql
security definer
set search_path = public
as $$
declare
  v_row stock_movements;
  v_role user_role;
  v_product products;
begin
  perform fn_assert_active(p_actor);

  select role into v_role from profiles where id = p_actor;
  if not found or v_role not in ('staf_dapur', 'owner') then
    raise exception 'FORBIDDEN: hanya staf dapur atau owner yang boleh mencatat alokasi perkedel' using errcode = 'P0001';
  end if;

  if p_qty is null or p_qty <= 0 then
    raise exception 'VALIDATION_ERROR: qty harus bilangan bulat > 0' using errcode = 'P0001';
  end if;

  -- F-02: alokasi bahan perkedel hanya bermakna untuk potongan ayam berstok.
  select * into v_product from products where id = p_product_id;
  if not found then
    raise exception 'VALIDATION_ERROR: produk tidak ditemukan' using errcode = 'P0001';
  end if;
  if v_product.kategori <> 'potongan_ayam' or not v_product.track_stock then
    raise exception 'VALIDATION_ERROR: alokasi perkedel hanya untuk potongan ayam yang mencatat stok' using errcode = 'P0001';
  end if;

  insert into stock_movements (product_id, type, qty, created_by, note)
  values (p_product_id, 'alokasi_perkedel', p_qty, p_actor, p_note)
  returning * into v_row;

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

-- Batasi RPC yang direkonsiliasi; helper internal tidak boleh dipanggil langsung.
DO $$
DECLARE
  r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure AS signature, p.proname
    FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public' AND p.proname IN ('fn_assert_active', 'fn_move_stock_internal', 'fn_move_stock', 'fn_create_transaction', 'fn_void_transaction', 'fn_cancel_ojol_order', 'fn_settle_payment', 'fn_open_store', 'fn_close_store', 'fn_open_opname', 'fn_lock_opname', 'fn_correct_stock', 'fn_log_perkedel_allocation', 'fn_stock_in_batch', 'fn_fry_batch', 'fn_perkedel_production_batch')
  LOOP
    EXECUTE format('REVOKE ALL ON FUNCTION %s FROM PUBLIC, anon, authenticated', r.signature);
    IF r.proname IN ('fn_move_stock_internal', 'fn_assert_active') THEN
      EXECUTE format('REVOKE ALL ON FUNCTION %s FROM service_role', r.signature);
    ELSE
      EXECUTE format('GRANT EXECUTE ON FUNCTION %s TO service_role', r.signature);
    END IF;
  END LOOP;
END;
$$;

REVOKE ALL ON SEQUENCE public.stock_movements_id_seq FROM PUBLIC, anon, authenticated;
GRANT ALL ON SEQUENCE public.stock_movements_id_seq TO service_role;

COMMIT;
