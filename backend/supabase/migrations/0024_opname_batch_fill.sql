-- FS-09: simpan item stock opname dalam satu statement dan satu transaksi.
-- Menggantikan update satu per satu di backend yang dapat melewati timeout API.

begin;

create or replace function fn_fill_opname_batch(
  p_session_id uuid,
  p_actor uuid,
  p_items jsonb
)
returns integer
language plpgsql
security definer
set search_path = public
as $$
declare
  v_role user_role;
  v_status opname_status;
  v_count integer;
begin
  perform fn_assert_active(p_actor);
  perform pg_advisory_xact_lock(71007, 1);

  select role into v_role from profiles where id = p_actor;
  if not found or v_role <> 'owner' then
    raise exception 'FORBIDDEN: hanya owner yang boleh mengisi opname' using errcode = 'P0001';
  end if;

  select status into v_status
    from opname_sessions
   where id = p_session_id
   for update;
  if not found then
    raise exception 'NOT_FOUND: sesi opname tidak ditemukan' using errcode = 'P0001';
  end if;
  if v_status <> 'draft' then
    raise exception 'OPNAME_LOCKED: sesi opname sudah terkunci dan tidak bisa diubah' using errcode = 'P0001';
  end if;

  if p_items is null or jsonb_typeof(p_items) is distinct from 'array' then
    raise exception 'VALIDATION_ERROR: items wajib berupa array' using errcode = 'P0001';
  end if;
  if jsonb_array_length(p_items) = 0 then
    raise exception 'VALIDATION_ERROR: items wajib berupa array yang tidak kosong' using errcode = 'P0001';
  end if;

  if exists (
    select 1
      from jsonb_array_elements(p_items) as x(item)
     where coalesce(x.item->>'product_id', '') !~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
        or coalesce(x.item->>'location', '') not in ('freezer', 'etalase', 'gudang')
        or coalesce(x.item->>'physical_qty', '') !~ '^[0-9]{1,4}$'
  ) then
    raise exception 'VALIDATION_ERROR: data jumlah fisik tidak valid' using errcode = 'P0001';
  end if;

  if exists (
    select 1
      from jsonb_array_elements(p_items) as x(item)
     group by x.item->>'product_id', x.item->>'location'
    having count(*) > 1
  ) then
    raise exception 'VALIDATION_ERROR: produk dan lokasi tidak boleh berulang' using errcode = 'P0001';
  end if;

  update opname_items as oi
     set physical_qty = input.physical_qty,
         checked_at = now()
    from jsonb_to_recordset(p_items) as input(
      product_id uuid,
      location stock_location,
      physical_qty integer
    )
   where oi.session_id = p_session_id
     and oi.product_id = input.product_id
     and oi.location = input.location;

  get diagnostics v_count = row_count;
  if v_count <> jsonb_array_length(p_items) then
    raise exception 'NOT_FOUND: satu atau lebih produk/lokasi tidak ada di sesi opname' using errcode = 'P0001';
  end if;

  return v_count;
end;
$$;

revoke all on function fn_fill_opname_batch(uuid, uuid, jsonb) from public, anon, authenticated;
grant execute on function fn_fill_opname_batch(uuid, uuid, jsonb) to service_role;

commit;
