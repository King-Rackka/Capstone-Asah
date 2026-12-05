-- FS-07 hardening: (1) void/cancel-ojol hari lampau diblokir; (2) idempotensi batch stok; (3) duplikat ditolak di fry/produksi.
BEGIN;
SET LOCAL search_path = public;

-- ===================== 1. Tabel idempotensi batch =====================
create table if not exists stock_batch_refs (
  client_ref uuid primary key,
  batch_type text not null check (batch_type in ('masuk', 'goreng', 'produksi_perkedel')),
  actor uuid not null references profiles(id),
  result jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

alter table stock_batch_refs enable row level security;

revoke all on table stock_batch_refs from public, anon, authenticated;
grant select, insert, update on table stock_batch_refs to service_role;

-- ===================== 2. fn_stock_in_batch (+p_client_ref) =====================
drop function if exists public.fn_stock_in_batch(uuid, jsonb, text);

create or replace function public.fn_stock_in_batch(p_actor uuid, p_items jsonb, p_note text default null, p_client_ref uuid default null)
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
  v_existing jsonb;
  v_new uuid;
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

  -- Idempotensi: batch_ref sama diproses tepat satu kali.
  if p_client_ref is not null then
    insert into stock_batch_refs (client_ref, batch_type, actor)
    values (p_client_ref, 'masuk', p_actor)
    on conflict (client_ref) do nothing
    returning client_ref into v_new;
    if v_new is null then
      select result into v_existing from stock_batch_refs where client_ref = p_client_ref;
      return coalesce(v_existing, '{}'::jsonb) || jsonb_build_object('deduplicated', true);
    end if;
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

  if p_client_ref is not null then
    update stock_batch_refs set result = jsonb_build_object('diisi', v_hasil) where client_ref = p_client_ref;
  end if;
  return jsonb_build_object('diisi', v_hasil);
end;
$$;

-- ===================== 3. fn_fry_batch (+p_client_ref, duplikat ditolak) =====================
drop function if exists public.fn_fry_batch(uuid, jsonb, text);

create or replace function public.fn_fry_batch(p_actor uuid, p_items jsonb, p_note text default null, p_client_ref uuid default null)
returns jsonb
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_item jsonb;
  v_pid uuid;
  v_qty integer;
  v_existing jsonb;
  v_new uuid;
begin
  if p_items is null or jsonb_typeof(p_items) is distinct from 'array' then
    raise exception 'VALIDATION_ERROR: items wajib array' using errcode = 'P0001';
  end if;
  if jsonb_array_length(p_items) = 0 then
    raise exception 'VALIDATION_ERROR: items tidak boleh kosong' using errcode = 'P0001';
  end if;
  if exists (select 1 from jsonb_array_elements(p_items) as x(item)
      group by (item->>'product_id')::uuid having count(*) > 1) then
    raise exception 'VALIDATION_ERROR: Ada produk yang duplikat dalam daftar penggorengan' using errcode = 'P0001';
  end if;

  if p_client_ref is not null then
    insert into stock_batch_refs (client_ref, batch_type, actor)
    values (p_client_ref, 'goreng', p_actor)
    on conflict (client_ref) do nothing
    returning client_ref into v_new;
    if v_new is null then
      select result into v_existing from stock_batch_refs where client_ref = p_client_ref;
      return coalesce(v_existing, '{}'::jsonb) || jsonb_build_object('deduplicated', true);
    end if;
  end if;

  for v_item in select value from jsonb_array_elements(p_items) loop
    v_pid := (v_item->>'product_id')::uuid;
    v_qty := (v_item->>'qty')::integer;
    if v_qty is null or v_qty not between 1 and 999 then
      raise exception 'VALIDATION_ERROR: qty harus 1 sampai 999' using errcode = 'P0001';
    end if;
    perform fn_move_stock(p_product_id => v_pid, p_type => 'goreng', p_qty => v_qty, p_actor => p_actor, p_from => 'freezer', p_to => 'etalase', p_note => p_note);
  end loop;

  if p_client_ref is not null then
    update stock_batch_refs set result = jsonb_build_object('digoreng', jsonb_array_length(p_items)) where client_ref = p_client_ref;
  end if;
  return jsonb_build_object('digoreng', jsonb_array_length(p_items));
end;
$$;

-- ===================== 4. fn_perkedel_production_batch (+p_client_ref, duplikat ditolak) =====================
drop function if exists public.fn_perkedel_production_batch(uuid, jsonb, text);

create or replace function public.fn_perkedel_production_batch(p_actor uuid, p_items jsonb, p_note text default null, p_client_ref uuid default null)
returns jsonb
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_item jsonb;
  v_pid uuid;
  v_qty integer;
  v_existing jsonb;
  v_new uuid;
begin
  if p_items is null or jsonb_typeof(p_items) is distinct from 'array' then
    raise exception 'VALIDATION_ERROR: items wajib array' using errcode = 'P0001';
  end if;
  if jsonb_array_length(p_items) = 0 then
    raise exception 'VALIDATION_ERROR: items tidak boleh kosong' using errcode = 'P0001';
  end if;
  if exists (select 1 from jsonb_array_elements(p_items) as x(item)
      group by (item->>'product_id')::uuid having count(*) > 1) then
    raise exception 'VALIDATION_ERROR: Ada produk yang duplikat dalam daftar produksi perkedel' using errcode = 'P0001';
  end if;

  if p_client_ref is not null then
    insert into stock_batch_refs (client_ref, batch_type, actor)
    values (p_client_ref, 'produksi_perkedel', p_actor)
    on conflict (client_ref) do nothing
    returning client_ref into v_new;
    if v_new is null then
      select result into v_existing from stock_batch_refs where client_ref = p_client_ref;
      return coalesce(v_existing, '{}'::jsonb) || jsonb_build_object('deduplicated', true);
    end if;
  end if;

  for v_item in select value from jsonb_array_elements(p_items) loop
    v_pid := (v_item->>'product_id')::uuid;
    v_qty := (v_item->>'qty')::integer;
    if v_qty is null or v_qty not between 1 and 999 then
      raise exception 'VALIDATION_ERROR: qty harus 1 sampai 999' using errcode = 'P0001';
    end if;
    perform fn_move_stock(p_product_id => v_pid, p_type => 'produksi_perkedel', p_qty => v_qty, p_actor => p_actor, p_to => 'gudang', p_note => p_note);
  end loop;

  if p_client_ref is not null then
    update stock_batch_refs set result = jsonb_build_object('diproduksi', jsonb_array_length(p_items)) where client_ref = p_client_ref;
  end if;
  return jsonb_build_object('diproduksi', jsonb_array_length(p_items));
end;
$$;

-- ===================== 5. fn_void_transaction: guard hari lampau =====================
CREATE OR REPLACE FUNCTION public.fn_void_transaction(
    p_transaction_id uuid,
    p_actor uuid,
    p_reason_code cancel_reason_code,
    p_reason text
)
RETURNS transactions
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_tx transactions;
    v_role user_role;
    v_bearer loss_bearer;
BEGIN
    PERFORM fn_assert_active(p_actor);

    SELECT role INTO v_role
    FROM profiles
    WHERE id = p_actor;

    IF v_role IS NULL OR v_role NOT IN ('kasir', 'owner') THEN
        RAISE EXCEPTION
            'FORBIDDEN: hanya kasir atau owner yang bisa membatalkan transaksi'
            USING ERRCODE = 'P0001';
    END IF;

    SELECT * INTO v_tx
    FROM transactions
    WHERE id = p_transaction_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'NOT_FOUND: transaksi tidak ditemukan'
            USING ERRCODE = 'P0001';
    END IF;

    -- Guard hari lampau: void hanya untuk transaksi pada sesi yang masih open
    -- (relasi sesi-transaksi adalah per tanggal bisnis WIB, sama dengan fn_close_store).
    IF NOT EXISTS (
        SELECT 1 FROM closing_sessions s
        WHERE s.status = 'open'
          AND s.business_date = (v_tx.created_at AT TIME ZONE 'Asia/Jakarta')::date
    ) THEN
        RAISE EXCEPTION
            'STORE_CLOSED: sesi tanggal transaksi sudah ditutup - pembatalan hanya melalui laporan owner'
            USING ERRCODE = 'P0001';
    END IF;

    IF v_tx.status NOT IN ('confirmed', 'draft') THEN
        RAISE EXCEPTION
            'VALIDATION_ERROR: transaksi sudah dibatalkan'
            USING ERRCODE = 'P0001';
    END IF;

    IF p_reason_code IS NULL
        OR p_reason IS NULL
        OR char_length(btrim(p_reason)) < 5 THEN

        RAISE EXCEPTION
            'VALIDATION_ERROR: kode alasan dan alasan minimal 5 karakter wajib diisi'
            USING ERRCODE = 'P0001';
    END IF;

    IF v_role = 'kasir'
        AND p_reason_code <> 'salah_input' THEN

        RAISE EXCEPTION
            'FORBIDDEN: kasir hanya boleh membatalkan dengan alasan salah_input'
            USING ERRCODE = 'P0001';
    END IF;

    IF v_role = 'kasir'
        AND v_tx.kasir_id IS DISTINCT FROM p_actor THEN

        RAISE EXCEPTION
            'FORBIDDEN: kasir hanya bisa membatalkan transaksi miliknya sendiri'
            USING ERRCODE = 'P0001';
    END IF;

    v_bearer := CASE
        WHEN p_reason_code = 'salah_input'
            THEN 'kasir'::loss_bearer
        ELSE 'toko'::loss_bearer
    END;

    UPDATE transactions
    SET
        status = 'cancelled',
        cancel_reason_code = p_reason_code,
        cancel_reason = p_reason,
        cancelled_by = p_actor,
        cancelled_at = now(),
        loss_amount = total,
        loss_bearer = v_bearer,
        payment_status = CASE
            WHEN payment_status = 'pending'
                THEN 'failed'::payment_status
            ELSE payment_status
        END
    WHERE id = p_transaction_id
    RETURNING * INTO v_tx;

    RETURN v_tx;
END;
$$;

-- ===================== 6. fn_cancel_ojol_order: guard hari lampau =====================
CREATE OR REPLACE FUNCTION public.fn_cancel_ojol_order(
    p_transaction_id uuid,
    p_actor uuid,
    p_reason text,
    p_platform text DEFAULT NULL::text
)
RETURNS transactions
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_tx transactions;
    v_role user_role;
BEGIN
    PERFORM fn_assert_active(p_actor);

    SELECT * INTO v_tx
    FROM transactions
    WHERE id = p_transaction_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'NOT_FOUND: transaksi tidak ditemukan'
            USING ERRCODE = 'P0001';
    END IF;

    SELECT role INTO v_role FROM profiles WHERE id = p_actor;
    IF v_role IS NULL OR v_role NOT IN ('kasir', 'owner') THEN
        RAISE EXCEPTION
            'FORBIDDEN: hanya kasir atau owner yang bisa membatalkan pesanan ojol'
            USING ERRCODE = 'P0001';
    END IF;

    IF v_tx.channel <> 'ojol' THEN
        RAISE EXCEPTION
            'VALIDATION_ERROR: pembatalan ojol hanya untuk transaksi channel ojol'
            USING ERRCODE = 'P0001';
    END IF;

    -- Guard hari lampau (paritas dengan void).
    IF NOT EXISTS (
        SELECT 1 FROM closing_sessions s
        WHERE s.status = 'open'
          AND s.business_date = (v_tx.created_at AT TIME ZONE 'Asia/Jakarta')::date
    ) THEN
        RAISE EXCEPTION
            'STORE_CLOSED: sesi tanggal transaksi sudah ditutup - pembatalan hanya melalui laporan owner'
            USING ERRCODE = 'P0001';
    END IF;

    IF v_tx.status NOT IN ('confirmed', 'draft') THEN
        RAISE EXCEPTION
            'VALIDATION_ERROR: transaksi sudah dibatalkan'
            USING ERRCODE = 'P0001';
    END IF;
    IF p_reason IS NULL OR char_length(btrim(p_reason)) < 5 THEN
        RAISE EXCEPTION
            'VALIDATION_ERROR: alasan minimal 5 karakter wajib diisi'
            USING ERRCODE = 'P0001';
    END IF;

    UPDATE transactions
    SET
        status = 'cancelled',
        cancel_reason_code = 'ojol_batal',
        cancel_reason = p_reason,
        cancelled_by = p_actor,
        cancelled_at = now(),
        loss_amount = total,
        loss_bearer = 'toko',
        payment_status = CASE
            WHEN payment_status = 'pending'
                THEN 'failed'::payment_status
            ELSE payment_status
        END,
        note = CASE
            WHEN p_platform IS NULL THEN note
            ELSE coalesce(note || ' | ', '') || 'ojol batal - ' || p_platform
        END
    WHERE id = p_transaction_id
    RETURNING * INTO v_tx;

    RETURN v_tx;
END;
$$;

-- ===================== 7. ACL ulang (signature batch berubah) =====================
DO $$
DECLARE
  r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure AS signature
    FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public' AND p.proname IN ('fn_stock_in_batch', 'fn_fry_batch', 'fn_perkedel_production_batch')
  LOOP
    EXECUTE format('REVOKE ALL ON FUNCTION %s FROM PUBLIC, anon, authenticated', r.signature);
    EXECUTE format('GRANT EXECUTE ON FUNCTION %s TO service_role', r.signature);
  END LOOP;
END;
$$;

COMMIT;
