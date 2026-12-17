// Impor hasil prediksi DS-08 (Desember 2026) ke tabel stock_forecasts di project demo.
// Jalankan dari root repo:
//   node backend/supabase/seed/seed_forecasts_desember.mjs            (dry-run, hanya membaca)
//   node backend/supabase/seed/seed_forecasts_desember.mjs --apply    (tulis)
//
// Butuh SUPABASE_URL dan SUPABASE_SERVICE_KEY (backend/.env atau environment).
// Berbeda dengan seed November, impor ini boleh diulang: stock_forecasts bukan ledger,
// dan baris ditulis dengan upsert pada PK (forecast_date, product_id, model_version).
// CSV dibuat dari data simulasi (tanpa kolom is_dummy), jadi hanya untuk project demo.

import { readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { createClient } from '@supabase/supabase-js';
import dotenv from 'dotenv';

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, '../../..');
dotenv.config({ path: path.join(repoRoot, 'backend/.env') });

const APPLY = process.argv.includes('--apply');
const CSV_NAME = 'stock_forecasts_202612_w1.csv';
const EXPECTED_COLUMNS = ['forecast_date', 'product_kode', 'predicted_qty', 'model_version'];
const BATCH = 500;

// Kode produk di CSV DS → nama produk di tabel products (sama dengan seed November).
const PRODUCT_CODE_NAMES = {
  'ayam-dada-atas': 'Dada Atas',
  'ayam-paha-atas': 'Paha Atas',
  'ayam-sayap': 'Sayap',
  'ayam-paha-bwh': 'Paha Bawah',
  'ayam-dada-bwh': 'Dada Bawah',
};

function fail(message) {
  console.error(`GAGAL: ${message}`);
  process.exit(1);
}

function parseCsv(text) {
  const lines = text.split(/\r?\n/).filter((line) => line.trim() !== '');
  if (lines.length === 0) fail('CSV kosong');
  const header = lines[0].split(',').map((h) => h.trim());
  if (header.join(',') !== EXPECTED_COLUMNS.join(',')) {
    fail(`kolom CSV harus ${EXPECTED_COLUMNS.join(',')}, ditemukan ${header.join(',')}`);
  }
  return lines.slice(1).map((line, index) => {
    const cells = line.split(',').map((c) => c.trim());
    if (cells.length !== header.length) fail(`baris ${index + 2}: jumlah kolom ${cells.length}, seharusnya ${header.length}`);
    return Object.fromEntries(header.map((h, i) => [h, cells[i]]));
  });
}

function validate(rows) {
  const seen = new Set();
  return rows.map((row, index) => {
    const line = index + 2;
    if (!/^\d{4}-\d{2}-\d{2}$/.test(row.forecast_date) || Number.isNaN(Date.parse(`${row.forecast_date}T00:00:00Z`))) {
      fail(`baris ${line}: forecast_date tidak valid (${row.forecast_date})`);
    }
    if (!PRODUCT_CODE_NAMES[row.product_kode]) fail(`baris ${line}: product_kode tidak dikenal (${row.product_kode})`);
    const qty = Number(row.predicted_qty);
    if (row.predicted_qty === '' || !Number.isFinite(qty) || qty < 0) fail(`baris ${line}: predicted_qty harus angka >= 0 (${row.predicted_qty})`);
    if (!row.model_version) fail(`baris ${line}: model_version kosong`);
    const key = `${row.forecast_date}#${row.product_kode}#${row.model_version}`;
    if (seen.has(key)) fail(`baris ${line}: duplikat ${key}`);
    seen.add(key);
    return { forecast_date: row.forecast_date, product_kode: row.product_kode, predicted_qty: qty, model_version: row.model_version };
  });
}

async function main() {
  const rows = validate(parseCsv(readFileSync(path.join(repoRoot, 'data-science/datasets', CSV_NAME), 'utf8')));
  const dates = [...new Set(rows.map((r) => r.forecast_date))].sort();
  const models = [...new Set(rows.map((r) => r.model_version))];
  console.log(`CSV ${CSV_NAME}: ${rows.length} baris, ${dates[0]} s.d. ${dates[dates.length - 1]} (${dates.length} hari), model ${models.join(', ')}`);

  const url = process.env.SUPABASE_URL;
  const key = process.env.SUPABASE_SERVICE_KEY;
  if (!url || !key) fail('SUPABASE_URL dan SUPABASE_SERVICE_KEY harus tersedia');
  console.log(`Project tujuan: ${new URL(url).host}`);
  const supabase = createClient(url, key, { auth: { persistSession: false } });

  const names = [...new Set(Object.values(PRODUCT_CODE_NAMES))];
  const { data: products, error: productError } = await supabase.from('products').select('id, nama').in('nama', names);
  if (productError) fail(`baca products: ${productError.message}`);
  const byName = new Map();
  for (const p of products ?? []) {
    if (byName.has(p.nama)) fail(`nama produk ganda di database: ${p.nama}`);
    byName.set(p.nama, p.id);
  }
  for (const name of names) if (!byName.has(name)) fail(`produk tidak ditemukan di database: ${name}`);

  const payload = rows.map((r) => ({
    forecast_date: r.forecast_date,
    product_id: byName.get(PRODUCT_CODE_NAMES[r.product_kode]),
    predicted_qty: r.predicted_qty,
    model_version: r.model_version,
  }));

  const countExisting = async () => {
    const { count, error } = await supabase
      .from('stock_forecasts')
      .select('forecast_date', { count: 'exact', head: true })
      .in('model_version', models)
      .gte('forecast_date', dates[0])
      .lte('forecast_date', dates[dates.length - 1]);
    if (error) fail(`baca stock_forecasts: ${error.message}`);
    return count ?? 0;
  };

  const before = await countExisting();
  console.log(`Baris ${models.join(', ')} di rentang itu yang sudah ada: ${before}`);
  const perProduct = Object.entries(PRODUCT_CODE_NAMES).map(([kode, nama]) => {
    const own = rows.filter((r) => r.product_kode === kode);
    const total = own.reduce((sum, r) => sum + r.predicted_qty, 0);
    return `  ${nama}: ${own.length} hari, total ${total.toFixed(0)} potong`;
  });
  console.log(perProduct.join('\n'));

  if (!APPLY) {
    console.log('\nDry-run selesai, tidak ada yang ditulis. Tambahkan --apply untuk menulis.');
    return;
  }

  for (let i = 0; i < payload.length; i += BATCH) {
    const { error } = await supabase
      .from('stock_forecasts')
      .upsert(payload.slice(i, i + BATCH), { onConflict: 'forecast_date,product_id,model_version' });
    if (error) fail(`tulis stock_forecasts: ${error.message}`);
  }

  const after = await countExisting();
  if (after < payload.length) fail(`setelah impor hanya ada ${after} baris, seharusnya minimal ${payload.length}`);
  console.log(`\nSelesai: ${after} baris ${models.join(', ')} tersimpan di stock_forecasts.`);
}

main().catch((error) => fail(error instanceof Error ? error.message : String(error)));
