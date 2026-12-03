BEGIN;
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


COMMIT;
