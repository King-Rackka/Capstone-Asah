-- FS-06: ledger bahan perkedel dan koreksi persediaan. Saldo awal melalui hitung fisik.
begin;
set local search_path = public;
select pg_advisory_xact_lock(71007, 1);
lock table stock_movements in share row exclusive mode;
create table perkedel_material_movements (
  id bigserial primary key,
  source text not null check (source in ('pemotongan', 'sisa_goreng')),
  kind text not null check (kind in ('alokasi', 'sisa', 'pakai', 'koreksi')),
  qty integer not null check (qty <> 0),
  stock_movement_id bigint references stock_movements(id),
  reason text,
  is_dummy boolean not null default false,
  created_by uuid not null references profiles(id),
  created_at timestamptz not null default now(),
  unique (stock_movement_id, source, kind),
  check (case kind
    when 'alokasi' then source = 'pemotongan' and qty > 0 and stock_movement_id is not null
    when 'sisa' then source = 'sisa_goreng' and qty > 0 and stock_movement_id is not null
    when 'pakai' then qty < 0 and stock_movement_id is not null
    when 'koreksi' then stock_movement_id is null and reason is not null
      and length(btrim(reason)) between 5 and 500
  end)
);

-- Compatibility view for stock.service.ts. The typed literal records migration time.
create view perkedel_material_balance as
select true as singleton, timestamptz 'now' as since,
  coalesce(sum(qty) filter (where source = 'pemotongan'), 0) as alokasi_perkedel,
  coalesce(sum(qty) filter (where source = 'sisa_goreng'), 0) as sisa_ke_perkedel
from perkedel_material_movements
where not is_dummy;
create table inventory_enhancement_refs (
  client_ref uuid primary key,
  actor uuid not null references profiles(id),
  operation text not null check (operation in ('correction','production','material_correction')),
  payload jsonb not null,
  result jsonb not null,
  created_at timestamptz not null default now()
);
alter table perkedel_material_movements enable row level security;
alter table inventory_enhancement_refs enable row level security;
revoke all on perkedel_material_balance, perkedel_material_movements, inventory_enhancement_refs
  from public, anon, authenticated, service_role;
revoke all on sequence perkedel_material_movements_id_seq from public, anon, authenticated, service_role;
grant select on perkedel_material_balance to service_role;
create function fn_credit_perkedel_material() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into perkedel_material_movements
    (source, kind, qty, stock_movement_id, is_dummy, created_by, created_at)
  values (
    case new.type when 'alokasi_perkedel' then 'pemotongan' else 'sisa_goreng' end,
    case new.type when 'alokasi_perkedel' then 'alokasi' else 'sisa' end,
    new.qty, new.id, new.is_dummy, new.created_by, new.created_at
  );
  return new;
end; $$;
create trigger credit_perkedel_material after insert on stock_movements
for each row when (new.type in ('alokasi_perkedel','sisa_ke_perkedel')) execute function fn_credit_perkedel_material();
revoke all on function fn_credit_perkedel_material() from public, anon, authenticated, service_role;

create function fn_inventory_correction_batch(p_actor uuid, p_items jsonb, p_reason text, p_client_ref uuid)
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  item jsonb; pid uuid; loc stock_location; expected integer; actual integer; current_qty integer;
  previous inventory_enhancement_refs; payload jsonb; result jsonb;
begin
  perform fn_assert_active(p_actor);
  if not exists(select 1 from profiles where id=p_actor and role='owner') then
    raise exception 'FORBIDDEN: hanya owner boleh koreksi' using errcode='P0001';
  end if;
  perform pg_advisory_xact_lock(71007,1);
  if p_client_ref is null or p_reason is null or char_length(btrim(p_reason)) not between 5 and 500
    or jsonb_typeof(p_items) is distinct from 'array' then
    raise exception 'VALIDATION_ERROR: koreksi tidak valid' using errcode='P0001';
  end if;
  if jsonb_array_length(p_items) not between 1 and 200 then
    raise exception 'VALIDATION_ERROR: jumlah baris koreksi tidak valid' using errcode='P0001';
  end if;
  payload := jsonb_build_object('items',p_items,'reason',p_reason);
  select * into previous from inventory_enhancement_refs where client_ref=p_client_ref;
  if found then
    if previous.actor <> p_actor or previous.operation <> 'correction' or previous.payload <> payload then
      raise exception 'VALIDATION_ERROR: client_ref sudah digunakan untuk permintaan lain' using errcode='P0001';
    end if;
    return previous.result || jsonb_build_object('deduplicated',true);
  end if;
  if exists(select 1 from jsonb_array_elements(p_items) x group by (x->>'product_id')::uuid, x->>'location' having count(*)>1) then
    raise exception 'VALIDATION_ERROR: baris koreksi duplikat' using errcode='P0001';
  end if;
  for item in select value from jsonb_array_elements(p_items) order by value->>'product_id',value->>'location' loop
    pid := (item->>'product_id')::uuid; loc := (item->>'location')::stock_location;
    expected := (item->>'expected_qty')::integer; actual := (item->>'actual_qty')::integer;
    if expected is null or actual is null or expected<0 or actual<0 or abs(actual::bigint-expected) not between 1 and 999 then
      raise exception 'VALIDATION_ERROR: jumlah koreksi tidak valid' using errcode='P0001';
    end if;
    select b.qty into current_qty from stock_balances b join products p on p.id=b.product_id
      where b.product_id=pid and b.location=loc and p.is_active and p.track_stock for update of b;
    if not found or current_qty<>expected then
      raise exception 'STOCK_INSUFFICIENT: stok berubah, muat ulang sebelum koreksi' using errcode='P0001';
    end if;
    perform fn_correct_stock(pid,loc,abs(actual-expected),case when actual>expected then 'tambah' else 'kurang' end,p_reason,p_actor,null);
  end loop;
  result := jsonb_build_object('dikoreksi',jsonb_array_length(p_items));
  insert into inventory_enhancement_refs(client_ref,actor,operation,payload,result) values(p_client_ref,p_actor,'correction',payload,result);
  return result;
end; $$;

create function fn_inventory_perkedel_production(p_actor uuid,p_items jsonb,p_note text,p_client_ref uuid,p_used_cut integer,p_used_left integer)
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  previous inventory_enhancement_refs; payload jsonb; result jsonb; material perkedel_material_balance; movement stock_movements; item jsonb; pid uuid; output_qty integer;
begin
  perform fn_assert_active(p_actor);
  if not exists(select 1 from profiles where id=p_actor and role in ('owner','staf_dapur')) then
    raise exception 'FORBIDDEN: produksi hanya owner atau staf dapur' using errcode='P0001';
  end if;
  perform pg_advisory_xact_lock(71007,1);
  if p_client_ref is null or p_used_cut is null or p_used_left is null or p_used_cut<0 or p_used_left<0
    or (p_used_cut::bigint+p_used_left) not between 1 and 999 or jsonb_typeof(p_items) is distinct from 'array' or length(coalesce(p_note,''))>500 then
    raise exception 'VALIDATION_ERROR: bahan produksi tidak valid' using errcode='P0001';
  end if;
  if jsonb_array_length(p_items)<>1 then raise exception 'VALIDATION_ERROR: satu produk perkedel per produksi' using errcode='P0001'; end if;
  payload := jsonb_build_object('items',p_items,'note',p_note,'used_cut',p_used_cut,'used_left',p_used_left);
  select * into previous from inventory_enhancement_refs where client_ref=p_client_ref;
  if found then
    if previous.actor<>p_actor or previous.operation<>'production' or previous.payload<>payload then
      raise exception 'VALIDATION_ERROR: client_ref sudah digunakan untuk permintaan lain' using errcode='P0001';
    end if;
    return previous.result || jsonb_build_object('deduplicated',true);
  end if;
  select * into material from perkedel_material_balance where singleton;
  if not found or material.alokasi_perkedel<p_used_cut or material.sisa_ke_perkedel<p_used_left then
    raise exception 'STOCK_INSUFFICIENT: saldo bahan perkedel tidak cukup' using errcode='P0001';
  end if;
  item := p_items->0; pid := (item->>'product_id')::uuid; output_qty := (item->>'qty')::integer;
  if output_qty is null or output_qty not between 1 and 999 or not exists(select 1 from products where id=pid and kategori='perkedel' and is_active and track_stock) then
    raise exception 'VALIDATION_ERROR: produk atau hasil produksi tidak valid' using errcode='P0001';
  end if;
  select * into strict movement from fn_move_stock(p_product_id=>pid,p_type=>'produksi_perkedel',p_qty=>output_qty,p_actor=>p_actor,p_to=>'gudang',p_note=>p_note);
  insert into perkedel_material_movements
    (source, kind, qty, stock_movement_id, is_dummy, created_by)
  select source, 'pakai', -used_qty, movement.id, movement.is_dummy, p_actor
  from (values ('pemotongan', p_used_cut), ('sisa_goreng', p_used_left)) as used(source, used_qty)
  where used_qty > 0;
  result := jsonb_build_object('diproduksi',1,'used_cut',p_used_cut,'used_left',p_used_left);
  insert into inventory_enhancement_refs(client_ref,actor,operation,payload,result) values(p_client_ref,p_actor,'production',payload,result);
  return result;
end; $$;
revoke all on function fn_inventory_correction_batch(uuid,jsonb,text,uuid), fn_inventory_perkedel_production(uuid,jsonb,text,uuid,integer,integer) from public, anon, authenticated;
grant execute on function fn_inventory_correction_batch(uuid,jsonb,text,uuid), fn_inventory_perkedel_production(uuid,jsonb,text,uuid,integer,integer) to service_role;
-- Old production RPC cannot bypass material accounting through backend.
revoke execute on function fn_perkedel_production_batch(uuid,jsonb,text,uuid) from public, anon, authenticated, service_role;
-- Owner records an opening balance or a signed adjustment after physical counting.
create function fn_correct_perkedel_material(
  p_actor uuid, p_source text, p_qty integer, p_reason text, p_client_ref uuid
) returns jsonb language plpgsql security definer set search_path = public as $$
declare
  previous inventory_enhancement_refs;
  payload jsonb;
  result jsonb;
  balance_qty bigint;
  entry_id bigint;
begin
  perform fn_assert_active(p_actor);
  if not exists(select 1 from profiles where id = p_actor and role = 'owner') then
    raise exception 'FORBIDDEN: hanya owner boleh koreksi bahan';
  end if;
  if p_client_ref is null or p_source is null or p_source not in ('pemotongan','sisa_goreng')
    or p_qty is null or p_qty = 0 or p_reason is null or length(btrim(p_reason)) not between 5 and 500 then
    raise exception 'VALIDATION_ERROR: sumber, jumlah koreksi, alasan, atau client_ref tidak valid';
  end if;
  perform pg_advisory_xact_lock(71007, 1);
  payload := jsonb_build_object('source', p_source, 'qty', p_qty, 'reason', btrim(p_reason));
  select * into previous from inventory_enhancement_refs where client_ref = p_client_ref;
  if found then
    if previous.actor <> p_actor or previous.operation <> 'material_correction' or previous.payload <> payload then
      raise exception 'VALIDATION_ERROR: client_ref sudah digunakan untuk permintaan lain';
    end if;
    return previous.result || jsonb_build_object('deduplicated', true);
  end if;
  select case p_source when 'pemotongan' then alokasi_perkedel else sisa_ke_perkedel end
    into balance_qty from perkedel_material_balance;
  if balance_qty + p_qty < 0 then
    raise exception 'STOCK_INSUFFICIENT: saldo bahan perkedel tidak cukup';
  end if;
  insert into perkedel_material_movements(source, kind, qty, reason, created_by)
    values (p_source, 'koreksi', p_qty, btrim(p_reason), p_actor) returning id into entry_id;
  result := jsonb_build_object('movement_id', entry_id, 'source', p_source, 'qty', p_qty);
  insert into inventory_enhancement_refs(client_ref, actor, operation, payload, result)
    values (p_client_ref, p_actor, 'material_correction', payload, result);
  return result;
end; $$;
revoke all on function fn_correct_perkedel_material(uuid,text,integer,text,uuid) from public, anon, authenticated;
grant execute on function fn_correct_perkedel_material(uuid,text,integer,text,uuid) to service_role;
commit;
