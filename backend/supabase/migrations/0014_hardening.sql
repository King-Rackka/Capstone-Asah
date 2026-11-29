-- 0014 — hardening hasil red team 29 Nov (RT-02 s.d. RT-07, sebagian RT-01)
-- Tidak mengubah perilaku jalur normal; menambah penjaga yang selama ini
-- hanya ada di backend, sehingga matriks hak akses §9.2 tidak hilang meski
-- service_role bocor atau backend lupa memeriksa.
--
-- Ringkasan:
--  * RT-02: role pemanggil dicek di dalam fungsi (pola yang sudah dipakai
--    fn_correct_stock/fn_open_opname).
--  * RT-03: kasir hanya bisa void transaksi miliknya sendiri.
--  * RT-04: alokasi_perkedel ditolak di fn_move_stock (jalur tunggal
--    fn_log_perkedel_allocation, §7.5).
--  * RT-05: teks bebas dibatasi 500 karakter (transactions.note,
--    cancel_reason, stock_movements.note/reason).
--  * RT-06: replay client_ref dengan payload berbeda ditolak.
--  * RT-07: qty wajib JSON number (string "2" ditolak).
--  * RT-01 (parsial): revoke storage.objects/buckets butuh hak owner
--    (supabase_storage_admin) — lihat supabase/README.md.

-- ---------------------------------------------------------------------------
-- fn_move_stock: RT-02 (role per tipe) + RT-04 (tolak alokasi_perkedel)
-- ---------------------------------------------------------------------------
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
  v_role user_role;
begin
  -- 1. qty wajib bilangan bulat > 0.
  if p_qty is null or p_qty <= 0 then
    raise exception 'VALIDATION_ERROR: qty harus bilangan bulat > 0' using errcode = 'P0001';
  end if;

  -- 2. Matriks §9.2 dijaga di database, bukan hanya backend.
  select role into v_role from profiles where id = p_actor;
  if not found then
    raise exception 'FORBIDDEN: pelaku tidak dikenal' using errcode = 'P0001';
  end if;

  if p_type = 'alokasi_perkedel' then
    -- RT-04: tipe ini tidak mengubah saldo dan hanya dicatat lewat
    -- fn_log_perkedel_allocation (§7.5).
    raise exception 'VALIDATION_ERROR: alokasi_perkedel hanya dicatat lewat fn_log_perkedel_allocation' using errcode = 'P0001';
  elsif p_type in ('masuk', 'goreng') then
    if v_role not in ('staf_dapur', 'owner') then
      raise exception 'FORBIDDEN: hanya staf dapur atau owner yang boleh mencatat %', p_type using errcode = 'P0001';
    end if;
  elsif p_type in ('jual', 'sisa_ke_perkedel') then
    if v_role not in ('kasir', 'owner') then
      raise exception 'FORBIDDEN: hanya kasir atau owner yang boleh mencatat %', p_type using errcode = 'P0001';
    end if;
  elsif p_type = 'koreksi' then
    -- kasir hanya lewat fn_close_store (auto-koreksi saat tutup toko);
    -- jalur API tetap fn_correct_stock yang owner-only.
    if v_role not in ('kasir', 'owner') then
      raise exception 'FORBIDDEN: hanya owner yang boleh mengoreksi stok' using errcode = 'P0001';
    end if;
  end if;
  -- produksi_perkedel: staf_dapur (jalur pagi) dan kasir/owner (fn_close_store)
  -- sama-sama sah, jadi tanpa gate role.

  -- 3. Produk harus punya saldo.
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

  -- 4. Bentuk sah per tipe (§5.4.1), termasuk kolom sesi.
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

  -- 5. Kategori menentukan lokasi yang sah.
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

  -- 6. Kunci baris asal, pastikan cukup.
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

  -- 7. Tambah saldo tujuan.
  if p_to is not null then
    insert into stock_balances (product_id, location, qty, updated_at)
    values (p_product_id, p_to, p_qty, now())
    on conflict (product_id, location)
      do update set qty = stock_balances.qty + excluded.qty, updated_at = now();
  end if;

  -- 8. Catat ledger.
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

-- ---------------------------------------------------------------------------
-- fn_create_transaction: RT-02 (role) + RT-06 (fingerprint replay) + RT-07 (qty number)
-- ---------------------------------------------------------------------------
create or replace function fn_create_transaction(
  p_kasir uuid,
  p_client_ref uuid,
  p_channel transaction_channel,
  p_method payment_method,
  p_items jsonb,
  p_total_confirm numeric,
  p_note text default null
) returns jsonb
language plpgsql
security definer
set search_path = public
as $$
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

  -- Matriks §9.2: hanya kasir dan owner yang bisa berjualan.
  select role into v_role from profiles where id = p_kasir;
  if not found or v_role not in ('kasir', 'owner') then
    raise exception 'FORBIDDEN: hanya kasir atau owner yang bisa membuat transaksi' using errcode = 'P0001';
  end if;

  -- 1. Idempotensi: request ulang mengembalikan transaksi lama.
  select * into v_existing from transactions where client_ref = p_client_ref;
  if found then
    -- RT-06: client_ref yang sama wajib berasal dari payload yang sama;
    -- keranjang/kanal berbeda berarti bug klien, jangan diam-diam dedup.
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

  -- 2. Tolak bila sesi terbaru hari ini sudah ditutup.
  select * into v_latest from closing_sessions
   where business_date = v_business_date
   order by session_no desc
   limit 1;
  if found and v_latest.status = 'closed' then
    raise exception 'STORE_CLOSED: toko sudah tutup untuk %', v_business_date using errcode = 'P0001';
  end if;

  -- 3. Struktur items.
  if p_items is null or jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) = 0 then
    raise exception 'VALIDATION_ERROR: items wajib array dan tidak kosong' using errcode = 'P0001';
  end if;

  drop table if exists _req;
  create temp table _req (product_id uuid primary key, qty integer not null) on commit drop;

  -- 4-6a. Hitung total dari database dan kumpulkan kebutuhan daun.
  for v_item in select * from jsonb_array_elements(p_items) loop
    if not (v_item ? 'product_id') or not (v_item ? 'qty') then
      raise exception 'VALIDATION_ERROR: setiap item wajib punya product_id dan qty' using errcode = 'P0001';
    end if;

    -- RT-07: qty wajib JSON number, bukan string yang dikonversi diam-diam.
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

    -- Harga selalu dari database, bukan dari frontend.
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

  -- 6b. Cek ketersediaan: kunci saldo urut product_id agar tidak deadlock.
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

  -- 7. Total di layar kasir harus sama dengan hitungan database.
  if p_total_confirm is null or v_total <> p_total_confirm then
    raise exception 'TOTAL_MISMATCH: total database % tidak sama dengan total dikonfirmasi %',
      v_total, p_total_confirm using errcode = 'P0001';
  end if;

  -- 8. Status pembayaran: tunai lunas, QR pending dan belum masuk omzet.
  if p_method = 'tunai' then
    v_pay_status := 'paid';
    v_status := 'confirmed';
    v_paid_at := now();
  else
    v_pay_status := 'pending';
    v_status := 'draft';
    v_paid_at := null;
  end if;

  -- 9. Simpan transaksi lalu itemnya (induk dulu, anak sesudahnya).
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

  -- 10. Potong stok satu baris ledger per produk daun.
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

  -- 11. Data tambahan untuk kasir: stok menipis + ketersediaan paket.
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
$$;

-- ---------------------------------------------------------------------------
-- fn_void_transaction: RT-03 (kasir hanya void transaksi miliknya)
-- ---------------------------------------------------------------------------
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
  if not found then
    raise exception 'FORBIDDEN: pelaku tidak dikenal' using errcode = 'P0001';
  end if;

  -- Kasir hanya boleh salah_input; pembatalan lain urusan owner.
  if v_role = 'kasir' and p_reason_code <> 'salah_input' then
    raise exception 'FORBIDDEN: kasir hanya boleh membatalkan dengan alasan salah_input' using errcode = 'P0001';
  end if;

  -- RT-03: dan hanya untuk transaksi yang ia catat sendiri (matriks §9.2
  -- "Kasir (miliknya)"); owner boleh membatalkan transaksi siapa pun.
  if v_role = 'kasir' and v_tx.kasir_id is distinct from p_actor then
    raise exception 'FORBIDDEN: kasir hanya bisa membatalkan transaksi miliknya sendiri' using errcode = 'P0001';
  end if;

  -- Penanggung kerugian diturunkan dari kode, bukan dikirim bebas.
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

  -- Stok tidak dipulihkan: keputusan bisnis, bukan kelalaian (Q3 menunggu).
  return v_tx;
end;
$$;

-- ---------------------------------------------------------------------------
-- fn_cancel_ojol_order, fn_settle_payment, fn_open_store, fn_close_store:
-- RT-02 (gate role kasir/owner)
-- ---------------------------------------------------------------------------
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
  select * into v_tx from transactions where id = p_transaction_id for update;
  if not found then
    raise exception 'NOT_FOUND: transaksi tidak ditemukan' using errcode = 'P0001';
  end if;

  select role into v_role from profiles where id = p_actor;
  if not found or v_role not in ('kasir', 'owner') then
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
  select * into v_tx from transactions where id = p_transaction_id for update;
  if not found then
    raise exception 'NOT_FOUND: transaksi tidak ditemukan' using errcode = 'P0001';
  end if;

  select role into v_role from profiles where id = p_actor;
  if not found or v_role not in ('kasir', 'owner') then
    raise exception 'FORBIDDEN: hanya kasir atau owner yang bisa menyelesaikan pembayaran' using errcode = 'P0001';
  end if;

  -- Hanya transaksi QR yang menunggu keputusan yang bisa diselesaikan.
  if not (v_tx.payment_status = 'pending' and v_tx.status = 'draft')
     and not (v_tx.payment_status = 'failed' and v_tx.status = 'draft') then
    raise exception 'VALIDATION_ERROR: hanya transaksi QR pending atau failed berstatus draft yang bisa diselesaikan' using errcode = 'P0001';
  end if;

  if p_switch_to_cash then
    -- Ganti ke tunai: uang tunai benar-benar diterima, satu langkah atomik.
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

create or replace function fn_open_store(p_actor uuid, p_note text default null)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
  v_date date := (now() at time zone 'Asia/Jakarta')::date;
  v_session_no integer;
  v_id uuid;
  v_role user_role;
begin
  select role into v_role from profiles where id = p_actor;
  if not found or v_role not in ('kasir', 'owner') then
    raise exception 'FORBIDDEN: hanya kasir atau owner yang bisa membuka toko' using errcode = 'P0001';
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
$$;

create or replace function fn_close_store(
  p_actor uuid,
  p_sisa_etalase jsonb,
  p_hasil_perkedel jsonb,
  p_note text default null
) returns jsonb
language plpgsql
security definer
set search_path = public
as $$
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
  select role into v_role from profiles where id = p_actor;
  if not found or v_role not in ('kasir', 'owner') then
    raise exception 'FORBIDDEN: hanya kasir atau owner yang bisa menutup toko' using errcode = 'P0001';
  end if;

  -- 1. Sesi terbaru hari ini, atau buat sendiri bila belum ada.
  select * into v_sess from closing_sessions
   where business_date = v_date
   order by session_no desc
   limit 1
     for update;

  if not found then
    insert into closing_sessions (business_date, session_no, status, opened_by, note)
    values (v_date, 1, 'open', p_actor, 'dibuka otomatis saat tutup toko')
    returning * into v_sess;
  elsif v_sess.status = 'closed' then
    raise exception 'STORE_ALREADY_CLOSED: sesi % hari % sudah ditutup', v_sess.session_no, v_date using errcode = 'P0001';
  end if;

  -- 2. Rekap kumulatif hari itu (bukan hanya sesi ini).
  select coalesce(sum(total), 0), count(*)::int
    into v_total_omzet, v_total_trx
    from transactions
   where status = 'confirmed'
     and (created_at at time zone 'Asia/Jakarta')::date = v_date;

  -- Transaksi QR yang belum lunas harus dibereskan sebelum toko dikunci.
  select coalesce(jsonb_agg(jsonb_build_object('transaction_id', t.id, 'total', t.total)), '[]'::jsonb)
    into v_warnings
    from transactions t
   where t.status = 'draft'
     and (t.created_at at time zone 'Asia/Jakarta')::date = v_date;

  -- 3. Sisa etalase -> perkedel.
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

      -- Fisik lebih banyak dari sistem itu biasa di warung; jangan gagalkan
      -- tutup toko, catat koreksi lalu sisa.
      if coalesce(v_saldo, 0) < v_qty then
        perform fn_move_stock(
          p_product_id := v_product.id, p_type := 'koreksi', p_qty := v_qty - coalesce(v_saldo, 0),
          p_actor := p_actor, p_to := 'etalase', p_closing_session_id := v_sess.id,
          p_reason := 'selisih saat tutup toko: fisik lebih banyak dari sistem'
        );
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

  -- 4. Produksi perkedel.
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

      perform fn_move_stock(
        p_product_id := v_product.id, p_type := 'produksi_perkedel', p_qty := v_qty,
        p_actor := p_actor, p_to := 'gudang', p_closing_session_id := v_sess.id,
        p_note := p_note
      );
    end loop;
  end if;

  -- 5. Kunci sesi.
  update closing_sessions
     set status = 'closed', closed_by = p_actor, closed_at = now(),
         total_omzet = v_total_omzet, total_transaksi = v_total_trx
   where id = v_sess.id
   returning * into v_sess;

  return jsonb_build_object('session', to_jsonb(v_sess), 'warnings', v_warnings);
end;
$$;

-- ---------------------------------------------------------------------------
-- RT-05: teks bebas dari pengguna dibatasi 500 karakter (stored-XSS surface
-- dipersempit; frontend tetap wajib meng-escape saat merender).
-- ---------------------------------------------------------------------------
alter table transactions
  add constraint transactions_note_len check (note is null or char_length(note) <= 500),
  add constraint transactions_cancel_reason_len check (cancel_reason is null or char_length(cancel_reason) <= 500);

alter table stock_movements
  add constraint stock_movements_note_len check (note is null or char_length(note) <= 500),
  add constraint stock_movements_reason_len check (reason is null or char_length(reason) <= 500);
