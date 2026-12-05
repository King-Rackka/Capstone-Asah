-- FS-07: recovery sesi lintas hari; review FS/DS sebelum production.
BEGIN;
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

  if p_sisa_etalase is not null then
    for v_item in select * from jsonb_array_elements(p_sisa_etalase) loop
      select * into v_product from products where id = (v_item ->> 'product_id')::uuid;
      v_qty := (v_item ->> 'qty_sisa')::integer;

      if not found or v_product.kategori <> 'potongan_ayam' then
        raise exception 'VALIDATION_ERROR: sisa etalase hanya untuk potongan ayam' using errcode = 'P0001';
      end if;
      if v_qty is null or v_qty <= 0 then
        raise exception 'VALIDATION_ERROR: qty_sisa harus bilangan bulat > 0' using errcode = 'P0001';
      end if;

      select qty into v_saldo from stock_balances
       where product_id = v_product.id and location = 'etalase'
         for update;

      -- N-4: auto-koreksi ditulis langsung (bukan fn_move_stock yang kini owner-only)
      if coalesce(v_saldo, 0) < v_qty then
        insert into stock_movements (product_id, type, to_location, qty, closing_session_id, reason, created_by)
        values (v_product.id, 'koreksi', 'etalase', v_qty - coalesce(v_saldo, 0), v_sess.id,
                'selisih saat tutup toko: fisik lebih banyak dari sistem', p_actor);

        update stock_balances
           set qty = qty + (v_qty - coalesce(v_saldo, 0)), updated_at = now()
         where product_id = v_product.id and location = 'etalase';

        v_warnings := v_warnings || jsonb_build_object(
          'type', 'fisik_lebih_banyak', 'product_id', v_product.id,
          'nama', v_product.nama, 'selisih', v_qty - coalesce(v_saldo, 0)
        );
      end if;

      perform fn_move_stock(
        p_product_id := v_product.id, p_type := 'sisa_ke_perkedel', p_qty := v_qty,
        p_actor := p_actor, p_from := 'etalase', p_closing_session_id := v_sess.id
      );
    end loop;
  end if;

  if p_hasil_perkedel is not null then
    for v_item in select * from jsonb_array_elements(p_hasil_perkedel) loop
      select * into v_product from products where id = (v_item ->> 'product_id')::uuid;
      v_qty := (v_item ->> 'qty_hasil')::integer;

      if not found or v_product.kategori <> 'perkedel' then
        raise exception 'VALIDATION_ERROR: hasil perkedel harus produk kategori perkedel' using errcode = 'P0001';
      end if;
      if v_qty is null or v_qty <= 0 then
        raise exception 'VALIDATION_ERROR: qty_hasil harus bilangan bulat > 0' using errcode = 'P0001';
      end if;

      -- N-3/N-4: produksi perkedel oleh kasir ditulis langsung di sini.
      insert into stock_movements (product_id, type, to_location, qty, closing_session_id, note, created_by)
      values (v_product.id, 'produksi_perkedel', 'gudang', v_qty, v_sess.id, p_note, p_actor);

      update stock_balances
         set qty = qty + v_qty, updated_at = now()
       where product_id = v_product.id and location = 'gudang';
    end loop;
  end if;

  update closing_sessions
     set status = 'closed', closed_by = p_actor, closed_at = now(),
         total_omzet = v_total_omzet, total_transaksi = v_total_trx
   where id = v_sess.id
   returning * into v_sess;

  return jsonb_build_object('session', to_jsonb(v_sess), 'warnings', v_warnings);
end;
$function$;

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

  drop table if exists _req;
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
COMMIT;
