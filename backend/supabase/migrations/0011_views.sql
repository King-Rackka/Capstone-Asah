-- 0011 — view untuk DS dan dasbor (docs/database-schema.md §8)
-- Semua waktu ditampilkan WIB. View analitik mengekspos is_dummy sebagai kolom
-- (bukan filter); pemfilteran default diatur backend lewat INCLUDE_DUMMY_DATA.
--
-- View dijalankan dengan hak PEMILIK (tanpa security_invoker), disengaja:
--   * security_invoker memaksa pembaca view punya SELECT pada tabel dasar,
--     padahal tabel dasar dikunci RLS tanpa policy (§9.1) — role ds_reader
--     (§9.1.1) jadi mustahil membaca apa pun.
--   * Dengan hak pemilik, ds_reader cukup diberi grant select pada view
--     (0013_ds_roles.sql) dan tetap tidak punya akses tabel dasar.
--   * anon/authenticated tidak diberi hak apa pun pada view (dicabut di 0013);
--     backend memakai service_role.

-- Penjualan harian. Hanya transaksi confirmed yang dihitung.
create or replace view v_daily_sales
as
select (t.created_at at time zone 'Asia/Jakarta')::date as tanggal,
       count(*)::int                                   as jumlah_transaksi,
       coalesce(sum(t.total), 0)::numeric(14,2)        as total_omzet,
       t.is_dummy
  from transactions t
 where t.status = 'confirmed'
 group by 1, t.is_dummy;

-- Penjualan per jam per produk. Baris anak paket bernilai 0 sehingga
-- omzet tidak terhitung dua kali, sementara qty per produk tetap benar.
create or replace view v_hourly_sales
as
select (t.created_at at time zone 'Asia/Jakarta')::date as tanggal,
       extract(hour from (t.created_at at time zone 'Asia/Jakarta'))::int as jam,
       ti.product_id,
       sum(ti.qty)::int                                 as qty,
       coalesce(sum(ti.subtotal), 0)::numeric(14,2)     as omzet,
       t.is_dummy
  from transactions t
  join transaction_items ti on ti.transaction_id = t.id
 where t.status = 'confirmed'
 group by 1, 2, ti.product_id, t.is_dummy;

-- Jam sibuk penggorengan. Sumber utama EDA DS-07.
create or replace view v_hourly_frying
as
select (m.created_at at time zone 'Asia/Jakarta')::date as tanggal,
       extract(hour from (m.created_at at time zone 'Asia/Jakarta'))::int as jam,
       m.product_id,
       sum(m.qty)::int                                  as qty_goreng,
       m.is_dummy
  from stock_movements m
 where m.type = 'goreng'
 group by 1, 2, m.product_id, m.is_dummy;

-- Tiga angka mentah perkedel, bukan satu rasio: dua sumber bahan adalah dua
-- fenomena bisnis berbeda (pemborosan bahan vs sisa produk matang).
create or replace view v_perkedel_ratio
as
select (m.created_at at time zone 'Asia/Jakarta')::date as tanggal,
       coalesce(sum(m.qty) filter (where m.type = 'alokasi_perkedel'), 0)::int   as qty_alokasi_potong,
       coalesce(sum(m.qty) filter (where m.type = 'sisa_ke_perkedel'), 0)::int   as qty_sisa_tutup,
       coalesce(sum(m.qty) filter (where m.type = 'produksi_perkedel'), 0)::int  as qty_produksi_perkedel,
       m.is_dummy
  from stock_movements m
 where m.type in ('alokasi_perkedel', 'sisa_ke_perkedel', 'produksi_perkedel')
 group by 1, m.is_dummy;

-- Stok terkini per produk per lokasi. Ambang dibaca dari stock_thresholds.
-- is_below_min hanya true bila ambang sudah ditetapkan (bukan null).
create or replace view v_stock_current
as
select sb.product_id,
       p.nama,
       p.kategori,
       sb.location,
       sb.qty,
       t.min_stock,
       (t.min_stock is not null and sb.qty <= t.min_stock) as is_below_min
  from stock_balances sb
  join products p on p.id = sb.product_id
  left join stock_thresholds t
         on t.product_id = sb.product_id and t.location = sb.location
 where p.is_active;

-- Ketersediaan paket diturunkan dari stok komponennya (§5.8).
-- Komponen nonaktif => paket tidak tersedia (0), bukan diabaikan.
create or replace view v_paket_availability
as
select b.paket_product_id,
       p.nama as paket_nama,
       case when bool_and(pp.is_active)
            then (min(floor(coalesce(sb.qty, 0)::numeric / b.qty))
                    filter (where pp.track_stock))::int
            else 0
       end as available,
       (array_agg(pp.nama
                  order by case when pp.is_active
                                then floor(coalesce(sb.qty, 0)::numeric / b.qty)
                                else -1 end,
                           pp.nama)
        filter (where pp.track_stock or not pp.is_active))[1] as komponen_penghambat
  from paket_items b
  join products p  on p.id = b.paket_product_id
  join products pp on pp.id = b.component_product_id
  left join stock_balances sb
         on sb.product_id = b.component_product_id
        and sb.location = fn_sales_location(pp.kategori)
 where p.is_active
 group by b.paket_product_id, p.nama;

-- Kerugian per tanggal dan kode alasan, dipisah penanggungnya.
create or replace view v_daily_losses
as
select (t.created_at at time zone 'Asia/Jakarta')::date as tanggal,
       t.cancel_reason_code::text                      as reason_code,
       count(*)::int                                   as jumlah_void,
       coalesce(sum(t.loss_amount), 0)::numeric(14,2)  as total_kerugian,
       coalesce(sum(t.loss_amount) filter (where t.loss_bearer = 'kasir'), 0)::numeric(14,2) as kerugian_kasir,
       coalesce(sum(t.loss_amount) filter (where t.loss_bearer = 'toko'), 0)::numeric(14,2)  as kerugian_toko,
       t.is_dummy
  from transactions t
 where t.status = 'cancelled'
 group by 1, t.cancel_reason_code, t.is_dummy;

-- Buku kas pembatalan: baris transaksi tidak pernah dihapus/ditimpa.
create or replace view v_cancelled_transactions
as
select (t.created_at at time zone 'Asia/Jakarta')::date as tanggal,
       t.id            as transaction_id,
       k.nama          as kasir,
       t.total,
       t.cancel_reason_code as reason_code,
       t.cancel_reason,
       t.loss_bearer,
       t.loss_settled_at,
       c.nama          as cancelled_by,
       t.cancelled_at,
       t.channel,
       t.payment_status,
       t.is_dummy
  from transactions t
  join profiles k on k.id = t.kasir_id
  left join profiles c on c.id = t.cancelled_by
 where t.status = 'cancelled';

-- Rekonsiliasi saldo vs ledger. Memakai whitelist tipe yang mengubah saldo:
-- alokasi_perkedel hanya dicatat, jadi tidak boleh terlihat sebagai selisih.
-- Baris dengan selisih <> 0 adalah bug, bukan data normal.
create or replace view v_stock_reconciliation
as
with moved as (
  select m.product_id,
         loc.location,
         sum(case when m.to_location   = loc.location then m.qty else 0 end)
       - sum(case when m.from_location = loc.location then m.qty else 0 end) as total_movement
    from stock_movements m
    cross join lateral (
      select unnest(array_remove(array[m.from_location, m.to_location], null)) as location
    ) loc
   where m.type in ('masuk', 'goreng', 'jual', 'sisa_ke_perkedel', 'produksi_perkedel', 'koreksi')
   group by m.product_id, loc.location
),
keys as (
  select product_id, location from stock_balances
  union
  select product_id, location from moved
)
select k.product_id,
       k.location,
       coalesce(sb.qty, 0)::int              as saldo,
       coalesce(mv.total_movement, 0)::int   as total_movement,
       (coalesce(sb.qty, 0) - coalesce(mv.total_movement, 0))::int as selisih
  from keys k
  left join stock_balances sb on sb.product_id = k.product_id and sb.location = k.location
  left join moved mv          on mv.product_id = k.product_id and mv.location = k.location;
