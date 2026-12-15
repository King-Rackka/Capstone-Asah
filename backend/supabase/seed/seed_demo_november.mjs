// Impor data demo November 2026 dari CSV DS ke Supabase demo.
// Jalankan dari root repo:
//   node backend/supabase/seed/seed_demo_november.mjs            (dry-run)
//   node backend/supabase/seed/seed_demo_november.mjs --apply    (tulis, hanya sekali)
//
// Butuh SUPABASE_URL dan SUPABASE_SERVICE_KEY (backend/.env atau environment).
// Script tidak memanggil fungsi saldo; saldo stok Desember tidak boleh berubah.
// Impor hanya sekali jalan. Untuk mengulang, reset project demo dari backup;
// ledger stock_movements bersifat append-only sehingga tidak bisa dihapus.

import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { createClient } from '@supabase/supabase-js';
import dotenv from 'dotenv';

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, '../../..');
dotenv.config({ path: path.join(repoRoot, 'backend/.env') });

const APPLY = process.argv.includes('--apply');
if (process.argv.includes('--force')) {
  fail('--force tidak didukung; impor hanya sekali jalan dan ledger stock_movements append-only. Untuk mengulang, reset project demo dari backup.');
}
const MARK = 'seed:202611';
const BATCH = 500;
const NOV_FROM = '2026-11-01';
const NOV_TO = '2026-11-30';

const SEED_EMAILS = {
  'kasir-seed': 'kasir-seed@madani.local',
  'staf_dapur-seed': 'staf_dapur-seed@madani.local',
  'owner-seed': 'owner-seed@madani.local',
};

// Kode produk di CSV DS; sebagian hanya muncul di movement, bukan transaksi.
const PRODUCT_CODE_NAMES = {
  'ayam-dada-atas': 'Dada Atas',
  'ayam-paha-atas': 'Paha Atas',
  'ayam-sayap': 'Sayap',
  'ayam-paha-bwh': 'Paha Bawah',
  'ayam-dada-bwh': 'Dada Bawah',
  'side-nasi': 'Nasi',
  'side-perkedel': 'Perkedel',
  'side-fries': 'French Fries',
  'side-nugget': 'Nugget',
  'side-sosis': 'Sosis',
  'saus-hotlava': 'Hot Lava',
  'saus-cheese': 'Cheese',
  'min-esteh': 'Es Teh',
  'min-esrasa': 'Es Rasa',
  'min-thaitea': 'Thai Tea',
  'min-lemontea': 'Lemon Tea',
  'eskrim-cup': 'Ice Cream',
  'kms-primacup': 'Prima Cup',
  'kms-primapet': 'Prima Pet',
  'kms-tblpet': 'TBL Pet',
  'kms-tblpack': 'TBL Pack',
  'kms-tblkaca': 'TBL Kaca',
  'kms-ftpet': 'FT Pet',
  'kms-ftpack': 'FT Pack',
  'kms-ftkaca': 'FT Kaca',
  'pkt-besar-dada': 'Paket Besar Dada Atas',
  'pkt-besar-paha': 'Paket Besar Paha Atas',
  'pkt-hemat-pahabwh': 'Paket Hemat Paha Bawah',
  'pkt-hemat-dadabwh': 'Paket Hemat Dada Bawah',
  'pkt-sayap': 'Paket Sayap',
};

function fail(message) {
  console.error(`GAGAL: ${message}`);
  process.exit(1);
}

function parseCsv(text) {
  const rows = [];
  let row = [];
  let field = '';
  let quoted = false;

  for (let i = 0; i < text.length; i += 1) {
    const c = text[i];
    if (quoted) {
      if (c === '"') {
        if (text[i + 1] === '"') {
          field += '"';
          i += 1;
        } else {
          quoted = false;
        }
      } else {
        field += c;
      }
    } else if (c === '"') {
      quoted = true;
    } else if (c === ',') {
      row.push(field);
      field = '';
    } else if (c === '\n') {
      row.push(field);
      rows.push(row);
      row = [];
      field = '';
    } else if (c !== '\r') {
      field += c;
    }
  }
  if (field.length > 0 || row.length > 0) {
    row.push(field);
    rows.push(row);
  }

  const [header, ...data] = rows;
  if (!header) fail('CSV kosong');
  return data
    .filter((r) => r.length > 1)
    .map((r) => Object.fromEntries(header.map((h, i) => [h.trim(), (r[i] ?? '').trim()])));
}

function loadCsv(name) {
  const file = path.join(repoRoot, 'data-science/datasets', name);
  return parseCsv(readFileSync(file, 'utf8'));
}

function toIso(waktu) {
  const normalized = waktu.replace(' ', 'T').replace(/([+-]\d{2})$/, '$1:00');
  const date = new Date(normalized);
  if (Number.isNaN(date.getTime())) fail(`Waktu tidak valid: ${waktu}`);
  return date.toISOString();
}

const UUID_NAMESPACE = '6ba7b8109dad11d180b400c04fd430c8';

function uuidv5(name) {
  const hash = createHash('sha1')
    .update(Buffer.from(UUID_NAMESPACE, 'hex'))
    .update(name, 'utf8')
    .digest();
  hash[6] = (hash[6] & 0x0f) | 0x50;
  hash[8] = (hash[8] & 0x3f) | 0x80;
  const hex = hash.toString('hex', 0, 16);
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

function chunk(items, size) {
  const out = [];
  for (let i = 0; i < items.length; i += size) out.push(items.slice(i, i + size));
  return out;
}

async function insertAll(supabase, table, rows) {
  for (const batch of chunk(rows, BATCH)) {
    const { error } = await supabase.from(table).insert(batch);
    if (error) fail(`insert ${table} (${batch.length} baris): ${error.message}`);
  }
}

async function listSeedProfiles(supabase) {
  const byEmail = new Map();
  for (let page = 1; ; page += 1) {
    const { data, error } = await supabase.auth.admin.listUsers({ page, perPage: 200 });
    if (error) fail(`list users: ${error.message}`);
    for (const user of data.users) byEmail.set(user.email, user.id);
    if (data.users.length < 200) break;
  }

  const ids = {};
  for (const [key, email] of Object.entries(SEED_EMAILS)) {
    const id = byEmail.get(email);
    if (!id) fail(`akun seed ${email} belum ada; jalankan seed_users.mjs dulu`);
    ids[key] = id;
  }

  const { data: profiles, error: profileError } = await supabase
    .from('profiles')
    .select('id, role, is_active')
    .in('id', Object.values(ids));
  if (profileError) fail(`baca profiles: ${profileError.message}`);
  const profileMap = new Map((profiles ?? []).map((p) => [p.id, p]));
  for (const [key, id] of Object.entries(ids)) {
    const profile = profileMap.get(id);
    if (!profile || !profile.is_active) fail(`profil seed ${key} tidak aktif/tidak ada`);
  }
  return ids;
}

async function snapshotBalances(supabase) {
  const { data, error } = await supabase
    .from('stock_balances')
    .select('product_id, location, qty')
    .order('product_id')
    .order('location');
  if (error) fail(`snapshot saldo: ${error.message}`);
  return JSON.stringify(data ?? []);
}

async function countRows(supabase, table, apply) {
  let query = supabase.from(table).select('*', { count: 'exact', head: true });
  if (apply) query = apply(query);
  const { count, error } = await query;
  if (error) fail(`hitung ${table}: ${error.message}`);
  return count ?? 0;
}

async function sumTransactionTotals(supabase) {
  let total = 0;
  let from = 0;
  for (;;) {
    const { data, error } = await supabase
      .from('transactions')
      .select('total')
      .eq('is_dummy', true)
      .eq('note', MARK)
      .order('created_at')
      .range(from, from + 999);
    if (error) fail(`jumlah omzet: ${error.message}`);
    for (const row of data ?? []) total += Number(row.total);
    if (!data || data.length < 1000) break;
    from += 1000;
  }
  return total;
}

async function main() {
  const transactionsCsv = loadCsv('transactions_202611_month.csv');
  const movementsCsv = loadCsv('stock_movements_202611_month.csv');
  if (!transactionsCsv.length || !movementsCsv.length) fail('CSV transaksi/movement kosong');

  const transactions = new Map();
  const productNames = new Set(Object.values(PRODUCT_CODE_NAMES));
  const productCodeToName = new Map(Object.entries(PRODUCT_CODE_NAMES));
  const itemCodes = new Set();

  for (const row of transactionsCsv) {
    if (!row.transaction_kode || !row.item_kode || !row.product_kode || !row.produk) {
      fail(`baris transaksi tidak lengkap: ${JSON.stringify(row)}`);
    }
    if (itemCodes.has(row.item_kode)) fail(`item_kode duplikat: ${row.item_kode}`);
    itemCodes.add(row.item_kode);
    productNames.add(row.produk);
    productCodeToName.set(row.product_kode, row.produk);

    let trx = transactions.get(row.transaction_kode);
    if (!trx) {
      trx = {
        code: row.transaction_kode,
        waktu: row.waktu,
        businessDate: row.waktu.slice(0, 10),
        channel: row.channel,
        paymentMethod: row.payment_method,
        status: row.status,
        total: 0,
      };
      transactions.set(row.transaction_kode, trx);
    } else if (
      trx.channel !== row.channel ||
      trx.paymentMethod !== row.payment_method ||
      trx.status !== row.status
    ) {
      fail(`header transaksi tidak konsisten: ${row.transaction_kode}`);
    }
    if (trx.status !== 'confirmed') fail(`status transaksi tidak didukung: ${trx.status}`);
    trx.total += Number(row.subtotal);
  }

  for (const row of movementsCsv) {
    const name = productCodeToName.get(row.product_kode);
    if (!name) fail(`product_kode movement tidak dikenal: ${row.product_kode}`);
    if (row.transaction_kode && !transactions.has(row.transaction_kode)) {
      fail(`movement menunjuk transaksi tidak ada: ${row.transaction_kode}`);
    }
  }

  const url = process.env.SUPABASE_URL;
  const key = process.env.SUPABASE_SERVICE_KEY;
  if (!url || !key) fail('SUPABASE_URL dan SUPABASE_SERVICE_KEY harus tersedia');
  const supabase = createClient(url, key, { auth: { persistSession: false, autoRefreshToken: false } });

  const seedIds = await listSeedProfiles(supabase);

  const { data: products, error: productError } = await supabase
    .from('products')
    .select('id, nama, kategori')
    .in('nama', [...productNames]);
  if (productError) fail(`baca products: ${productError.message}`);
  const productByName = new Map((products ?? []).map((p) => [p.nama, p]));
  for (const name of productNames) {
    if (!productByName.has(name)) fail(`produk tidak ditemukan di database: ${name}`);
  }

  const closingKeys = new Set();
  for (const row of movementsCsv) {
    if (row.closing_session_date) {
      closingKeys.add(`${row.closing_session_date}#${row.closing_session_no || '1'}`);
    }
  }

  const dateTotals = new Map();
  for (const trx of transactions.values()) {
    const current = dateTotals.get(trx.businessDate) ?? { total: 0, count: 0 };
    current.total += trx.total;
    current.count += 1;
    dateTotals.set(trx.businessDate, current);
  }

  const closingRows = [...closingKeys].sort().map((key) => {
    const [businessDate, sessionNo] = key.split('#');
    const totals = dateTotals.get(businessDate) ?? { total: 0, count: 0 };
    return {
      id: uuidv5(`closing:${key}`),
      business_date: businessDate,
      session_no: Number(sessionNo),
      status: 'closed',
      opened_by: seedIds['kasir-seed'],
      opened_at: toIso(`${businessDate} 07:00:00+07`),
      closed_by: seedIds['kasir-seed'],
      closed_at: toIso(`${businessDate} 20:30:00+07`),
      total_omzet: totals.total,
      total_transaksi: totals.count,
      note: MARK,
    };
  });

  const txRows = [...transactions.values()].map((trx) => ({
    id: uuidv5(`trx:${trx.code}`),
    client_ref: uuidv5(`trx:${trx.code}`),
    kasir_id: seedIds['kasir-seed'],
    channel: trx.channel,
    payment_method: trx.paymentMethod,
    payment_status: 'paid',
    paid_at: toIso(trx.waktu),
    status: 'confirmed',
    total: trx.total,
    total_verified: true,
    loss_amount: 0,
    is_dummy: true,
    note: MARK,
    created_at: toIso(trx.waktu),
  }));

  const itemRows = transactionsCsv.map((row) => {
    if (row.parent_item_kode && !itemCodes.has(row.parent_item_kode)) {
      fail(`parent item tidak ditemukan: ${row.parent_item_kode}`);
    }
    return {
      id: uuidv5(`item:${row.item_kode}`),
      transaction_id: uuidv5(`trx:${row.transaction_kode}`),
      product_id: productByName.get(row.produk).id,
      qty: Number(row.qty),
      unit_price: Number(row.harga_satuan),
      subtotal: Number(row.subtotal),
      parent_item_id: row.parent_item_kode ? uuidv5(`item:${row.parent_item_kode}`) : null,
      is_from_paket: Boolean(row.parent_item_kode),
    };
  });

  for (const item of itemRows) {
    if (item.subtotal !== item.qty * item.unit_price) {
      fail(`subtotal tidak cocok: ${item.id}`);
    }
  }

  const items = itemRows.sort(
    (a, b) => Number(a.parent_item_id !== null) - Number(b.parent_item_id !== null),
  );

  const movementRows = movementsCsv.map((row) => ({
    product_id: productByName.get(productCodeToName.get(row.product_kode)).id,
    type: row.type,
    from_location: row.from_location || null,
    to_location: row.to_location || null,
    qty: Number(row.qty),
    transaction_id: row.transaction_kode ? uuidv5(`trx:${row.transaction_kode}`) : null,
    closing_session_id: row.closing_session_date
      ? uuidv5(`closing:${row.closing_session_date}#${row.closing_session_no || '1'}`)
      : null,
    reason: row.reason || null,
    note: `${MARK}:${row.movement_kode}${row.note ? ` | ${row.note}` : ''}`,
    is_dummy: true,
    created_by: seedIds[row.created_by],
    created_at: toIso(row.waktu),
  }));

  for (const row of movementRows) {
    if (!row.created_by) fail(`created_by tidak dikenal: ${row.type}`);
    if (row.type === 'masuk' && (row.from_location || !['freezer', 'gudang'].includes(row.to_location) || row.transaction_id)) {
      fail('movement masuk tidak sesuai bentuk');
    }
    if (row.type === 'goreng' && (row.from_location !== 'freezer' || row.to_location !== 'etalase' || row.transaction_id)) {
      fail('movement goreng tidak sesuai bentuk');
    }
    if (row.type === 'jual' && (!row.transaction_id || !['etalase', 'gudang'].includes(row.from_location) || row.to_location)) {
      fail('movement jual tidak sesuai bentuk');
    }
    if (row.type === 'sisa_ke_perkedel' && (!row.closing_session_id || row.from_location !== 'etalase' || row.transaction_id)) {
      fail('movement sisa_ke_perkedel tidak sesuai bentuk');
    }
    if (row.type === 'produksi_perkedel' && (row.from_location || row.to_location !== 'gudang' || row.transaction_id)) {
      fail('movement produksi_perkedel tidak sesuai bentuk');
    }
    if (row.type === 'koreksi' && (Number(Boolean(row.from_location)) + Number(Boolean(row.to_location)) !== 1 || !row.reason || row.transaction_id)) {
      fail('movement koreksi tidak sesuai bentuk');
    }
    if (row.type === 'alokasi_perkedel' && (row.from_location || row.to_location || row.transaction_id)) {
      fail('movement alokasi_perkedel tidak sesuai bentuk');
    }
  }

  const existing = {
    transactions: await countRows(supabase, 'transactions', (q) => q.eq('is_dummy', true).eq('note', MARK)),
    movements: await countRows(supabase, 'stock_movements', (q) => q.like('note', `${MARK}:%`)),
    closings: await countRows(supabase, 'closing_sessions', (q) => q.eq('note', MARK)),
  };

  console.log(`Transaksi : ${transactions.size}`);
  console.log(`Item      : ${items.length}`);
  console.log(`Movement  : ${movementRows.length}`);
  console.log(`Closing   : ${closingRows.length}`);
  console.log(`Omzet CSV : ${[...transactions.values()].reduce((s, t) => s + t.total, 0)}`);
  console.log(`Seed lama : ${JSON.stringify(existing)}`);
  console.log(`Mode      : ${APPLY ? 'APPLY' : 'DRY-RUN'}`);

  if (!APPLY) {
    console.log('Dry-run selesai. Tidak ada data ditulis.');
    return;
  }

  if (existing.transactions || existing.movements || existing.closings) {
    fail('seed November sudah ada; impor ini hanya sekali jalan. Untuk mengulang, reset project demo dari backup, lalu jalankan --apply. Ledger stock_movements tidak bisa dihapus karena append-only.');
  }

  const balancesBefore = await snapshotBalances(supabase);

  await insertAll(supabase, 'closing_sessions', closingRows);
  await insertAll(supabase, 'transactions', txRows);
  await insertAll(supabase, 'transaction_items', items);
  await insertAll(supabase, 'stock_movements', movementRows);

  const balancesAfter = await snapshotBalances(supabase);
  if (balancesBefore !== balancesAfter) {
    console.error('PERINGATAN: saldo stok berubah setelah impor. Periksa stock_balances.');
    process.exitCode = 1;
  }

  const dbTransactions = await countRows(supabase, 'transactions', (q) => q.eq('is_dummy', true).eq('note', MARK));
  const dbMovements = await countRows(supabase, 'stock_movements', (q) => q.like('note', `${MARK}:%`));
  const dbClosings = await countRows(supabase, 'closing_sessions', (q) => q.eq('note', MARK));
  const dbTotal = await sumTransactionTotals(supabase);

  console.log(`DB transaksi: ${dbTransactions} / ${transactions.size}`);
  console.log(`DB movement : ${dbMovements} / ${movementRows.length}`);
  console.log(`DB closing  : ${dbClosings} / ${closingRows.length}`);
  console.log(`DB omzet    : ${dbTotal}`);

  for (const [view, column] of [['v_hourly_sales', 'tanggal'], ['v_hourly_frying', 'tanggal']]) {
    const { count, error } = await supabase
      .from(view)
      .select('*', { count: 'exact', head: true })
      .eq('is_dummy', true)
      .gte(column, NOV_FROM)
      .lte(column, NOV_TO);
    if (error) fail(`hitung ${view}: ${error.message}`);
    console.log(`${view} November: ${count} baris${count > 1000 ? ' (>1000, perlu pagination/agregasi)' : ''}`);
  }

  if (
    dbTransactions !== transactions.size ||
    dbMovements !== movementRows.length ||
    dbClosings !== closingRows.length ||
    dbTotal !== [...transactions.values()].reduce((s, t) => s + t.total, 0)
  ) {
    fail('verifikasi jumlah/omzet tidak cocok');
  }
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
