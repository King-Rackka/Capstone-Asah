-- 0010 — fungsi Postgres (docs/database-schema.md §7)
-- Semua security definer, set search_path = public, dipanggil hanya backend.
-- Kesalahan memakai errcode P0001 dengan prefix kode error kontrak API.
--
-- Catatan penyimpangan dokumen (dicatat untuk koreksi PR dokumentasi):
--  * fn_open_store §7.6 mendeklarasikan (p_actor) tetapi langkah 4 mewajibkan
--    p_note untuk buka ulang. Di sini p_note ditambahkan sebagai parameter
--    opsional agar tidak memutus pemanggilan lama fn_open_store(p_actor).
--  * fn_close_store §7.6 mendeklarasikan returns closing_sessions tetapi
--    langkah 3 mewajibkan warnings[]. Di sini nilai balik berupa jsonb
--    { session, warnings } supaya peringatan selisih tidak hilang.
--  * fn_settle_payment mendapat parameter p_switch_to_cash (§7.2.5 langkah 3):
--    "ganti ke tunai" kini satu langkah atomik di dalam fungsi. Keputusan R1
--    hanya menentukan kebijakan backend siapa yang boleh memanggil (kasir,
--    owner, atau webhook provider), bukan mesin statusnya di database.

-- §7.0 Satu-satunya tempat aturan "dari lokasi mana produk ini dijual".
create or replace function fn_sales_location(p_kategori product_category)
returns stock_location
language sql
immutable
security definer
set search_path = public
as $$
  select case when p_kategori = 'potongan_ayam' then 'etalase'::stock_location
              else 'gudang'::stock_location end;
$$;

-- §7.1 Memindahkan stok + menulis satu baris ledger dalam satu langkah.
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

-- §7.2 Membuat transaksi + memotong stok secara atomik.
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
begin
  if p_client_ref is null then
    raise exception 'VALIDATION_ERROR: client_ref wajib diisi' using errcode = 'P0001';
  end if;

  -- 1. Idempotensi: request ulang mengembalikan transaksi lama.
  select * into v_existing from transactions where client_ref = p_client_ref;
  if found then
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

-- §7.2.2 Void transaksi salah input. Stok tidak kembali (Q3: menunggu rincian;
-- jangan tambah void_kembali dulu).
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

  -- Stok tidak dipulihkan: keputusan bisnis, bukan kelalaian.
  return v_tx;
end;
$$;

-- §7.2.3 Pembatalan pesanan ojol/COD. Kerugian ditanggung toko.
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
begin
  select * into v_tx from transactions where id = p_transaction_id for update;
  if not found then
    raise exception 'NOT_FOUND: transaksi tidak ditemukan' using errcode = 'P0001';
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

-- §7.2.4 Ketersediaan paket untuk tampilan kasir.
-- plpgsql, bukan language sql: view v_paket_availability baru dibuat di 0011,
-- dan hanya plpgsql yang menunda resolusi relasi sampai pemanggilan.
create or replace function fn_paket_availability(p_paket_id uuid default null)
returns table (paket_product_id uuid, available integer)
language plpgsql
stable
security definer
set search_path = public
as $$
begin
  return query
    select va.paket_product_id, va.available
      from v_paket_availability va
     where p_paket_id is null or va.paket_product_id = p_paket_id;
end;
$$;

-- §7.2.5 Pelunasan QR (simulasi). Mesin status yang dijaga fungsi:
--   pending+draft --paid--> paid+confirmed                          (QR lunas)
--   pending+draft --failed--> failed+draft                          (QR gagal)
--   pending/failed+draft --p_switch_to_cash--> tunai+paid+confirmed (ganti tunai)
-- Jalur keluar lain dari failed+draft: fn_void_transaction. Kebijakan siapa
-- yang boleh memanggil (kasir/owner/webhook) ditetapkan backend sesuai R1.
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
begin
  select * into v_tx from transactions where id = p_transaction_id for update;
  if not found then
    raise exception 'NOT_FOUND: transaksi tidak ditemukan' using errcode = 'P0001';
  end if;

  -- Hanya transaksi QR yang menunggu keputusan yang bisa diselesaikan.
  if not (v_tx.payment_status = 'pending' and v_tx.status = 'draft')
     and not (v_tx.payment_status = 'failed' and v_tx.status = 'draft') then
    raise exception 'VALIDATION_ERROR: hanya transaksi QR pending atau failed berstatus draft yang bisa diselesaikan' using errcode = 'P0001';
  end if;

  if p_switch_to_cash then
    -- Ganti ke tunai: uang tunai benar-benar diterima, satu langkah atomik.
    -- Boleh dari pending (kasir langsung memilih tunai saat QR gagal) maupun
    -- dari failed (keputusan menyusul).
    update transactions
       set payment_method = 'tunai', payment_status = 'paid',
           paid_at = now(), status = 'confirmed'
     where id = p_transaction_id
     returning * into v_tx;
    return v_tx;
  end if;

  if v_tx.payment_status = 'failed' then
    -- Sudah ditandai gagal: satu-satunya jalur di sini adalah ganti tunai;
    -- sisanya lewat fn_void_transaction.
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
    -- Ditandai gagal: status tetap draft, kasir wajib memilih jalan keluar
    -- (ganti tunai atau void) sebelum toko bisa ditutup.
    update transactions
       set payment_status = 'failed'
     where id = p_transaction_id
     returning * into v_tx;
  end if;

  return v_tx;
end;
$$;

-- §7.3 Koreksi stok beralasan. Hanya owner.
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

-- §7.4 Buka sesi opname: salin saldo saat ini ke opname_items.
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
  select role into v_role from profiles where id = p_actor;
  if not found or v_role <> 'owner' then
    raise exception 'FORBIDDEN: hanya owner yang boleh membuka opname' using errcode = 'P0001';
  end if;

  if exists (select 1 from opname_sessions where status = 'draft') then
    raise exception 'OPNAME_ALREADY_OPEN: masih ada sesi opname draft' using errcode = 'P0001';
  end if;

  -- system_qty adalah foto saldo; penjualan/penggorengan selama menghitung
  -- membuat selisih palsu, jadi opname hanya di luar jam layanan.
  if exists (select 1 from closing_sessions where status = 'open') then
    raise exception 'STORE_OPEN: opname hanya boleh dibuka di luar jam layanan' using errcode = 'P0001';
  end if;

  insert into opname_sessions (opened_by) values (p_actor) returning id into v_session_id;

  -- §7.4: salin SEMUA baris stock_balances, termasuk produk nonaktif dan
  -- saldo nol — produk yang masih ada fisiknya tetap harus diaudit.
  insert into opname_items (session_id, product_id, location, system_qty)
  select v_session_id, sb.product_id, sb.location, sb.qty
    from stock_balances sb;

  return v_session_id;
end;
$$;

-- §7.4 Kunci sesi dan tulis koreksi untuk tiap selisih.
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
  select role into v_role from profiles where id = p_actor;
  if not found or v_role <> 'owner' then
    raise exception 'FORBIDDEN: hanya owner yang boleh mengunci opname' using errcode = 'P0001';
  end if;

  if not exists (select 1 from opname_sessions where id = p_session_id and status = 'draft') then
    raise exception 'OPNAME_LOCKED: sesi opname tidak ditemukan atau sudah terkunci' using errcode = 'P0001';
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

-- §7.5 Catat bahan perkedel yang dipisah saat pemotongan (tidak mengubah saldo).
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
begin
  if p_qty is null or p_qty <= 0 then
    raise exception 'VALIDATION_ERROR: qty harus bilangan bulat > 0' using errcode = 'P0001';
  end if;

  insert into stock_movements (product_id, type, qty, created_by, note)
  values (p_product_id, 'alokasi_perkedel', p_qty, p_actor, p_note)
  returning * into v_row;

  return v_row;
end;
$$;

-- §7.6 Buka toko (buka pertama maupun buka ulang).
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
begin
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

-- §7.6 Tutup toko: sisa etalase -> perkedel, kunci penjualan hari itu.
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
begin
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
