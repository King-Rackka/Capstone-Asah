-- Draft FS-06: review FS + DS before applying. Opening material balance is zero;
-- historical allocations cannot establish unused material. Apply only after physical reconciliation.
begin;
set local search_path = public;
select pg_advisory_xact_lock(71007, 1);
lock table stock_movements in share row exclusive mode;
create table perkedel_material_balance (
  singleton boolean primary key default true check (singleton),
  alokasi_perkedel integer not null default 0 check (alokasi_perkedel >= 0),
  sisa_ke_perkedel integer not null default 0 check (sisa_ke_perkedel >= 0),
  since timestamptz not null default now()
);
insert into perkedel_material_balance default values;
create table inventory_enhancement_refs (
  client_ref uuid primary key,
  actor uuid not null references profiles(id),
  operation text not null check (operation in ('correction','production')),
  payload jsonb not null,
  result jsonb not null,
  created_at timestamptz not null default now()
);
alter table perkedel_material_balance enable row level security;
alter table inventory_enhancement_refs enable row level security;
revoke all on perkedel_material_balance, inventory_enhancement_refs from public, anon, authenticated;
grant select on perkedel_material_balance to service_role;
create function fn_credit_perkedel_material() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if new.type = 'alokasi_perkedel' then
    update perkedel_material_balance set alokasi_perkedel = alokasi_perkedel + new.qty where singleton;
  elsif new.type = 'sisa_ke_perkedel' then
    update perkedel_material_balance set sisa_ke_perkedel = sisa_ke_perkedel + new.qty where singleton;
  end if;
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
  previous inventory_enhancement_refs; payload jsonb; result jsonb; material perkedel_material_balance; item jsonb; pid uuid; output_qty integer;
begin
  perform fn_assert_active(p_actor);
  if not exists(select 1 from profiles where id=p_actor and role in ('owner','staf_dapur')) then
    raise exception 'FORBIDDEN: produksi hanya owner atau staf dapur' using errcode='P0001';
  end if;
  perform pg_advisory_xact_lock(71007,1);
  if p_client_ref is null or p_used_cut is null or p_used_left is null or p_used_cut<0 or p_used_left<0
    or p_used_cut::bigint+p_used_left=0 or jsonb_typeof(p_items) is distinct from 'array' or length(coalesce(p_note,''))>500 then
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
  select * into material from perkedel_material_balance where singleton for update;
  if not found or material.alokasi_perkedel<p_used_cut or material.sisa_ke_perkedel<p_used_left then
    raise exception 'STOCK_INSUFFICIENT: saldo bahan perkedel tidak cukup' using errcode='P0001';
  end if;
  item := p_items->0; pid := (item->>'product_id')::uuid; output_qty := (item->>'qty')::integer;
  if output_qty is null or output_qty not between 1 and 999 or not exists(select 1 from products where id=pid and kategori='perkedel' and is_active and track_stock) then
    raise exception 'VALIDATION_ERROR: produk atau hasil produksi tidak valid' using errcode='P0001';
  end if;
  perform fn_move_stock(p_product_id=>pid,p_type=>'produksi_perkedel',p_qty=>output_qty,p_actor=>p_actor,p_to=>'gudang',p_note=>p_note);
  update perkedel_material_balance set alokasi_perkedel=alokasi_perkedel-p_used_cut,sisa_ke_perkedel=sisa_ke_perkedel-p_used_left where singleton;
  result := jsonb_build_object('diproduksi',1,'used_cut',p_used_cut,'used_left',p_used_left);
  insert into inventory_enhancement_refs(client_ref,actor,operation,payload,result) values(p_client_ref,p_actor,'production',payload,result);
  return result;
end; $$;
revoke all on function fn_inventory_correction_batch(uuid,jsonb,text,uuid), fn_inventory_perkedel_production(uuid,jsonb,text,uuid,integer,integer) from public, anon, authenticated;
grant execute on function fn_inventory_correction_batch(uuid,jsonb,text,uuid), fn_inventory_perkedel_production(uuid,jsonb,text,uuid,integer,integer) to service_role;
-- Old production RPC cannot bypass material accounting through backend.
revoke execute on function fn_perkedel_production_batch(uuid,jsonb,text,uuid) from public, anon, authenticated, service_role;
commit;
