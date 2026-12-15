import { AppError } from '../lib/errors.js';
import { supabaseAdmin } from '../lib/supabase.js';

export interface HourlyRow {
  product_id: string;
  qty: number;
  omzet: number;
}

export interface ItemTerlaris {
  product_id: string;
  nama: string | null;
  qty: number;
}

export interface HourlySalesRow { tanggal: string; jam: number; product_id: string; qty: number; omzet: number; is_dummy?: boolean }
export interface HourlyFryingRow { tanggal: string; jam: number; product_id: string; qty_goreng: number; is_dummy?: boolean }
export interface HourlySalesTotal { jam: number; qty: number; omzet: number }
export interface HourlyFryingTotal { jam: number; qty_goreng: number }

export function hasDummyRows(rows: readonly { is_dummy?: boolean }[]): boolean {
  return rows.some((row) => row.is_dummy === true);
}

export function aggregateHourlySales(rows: HourlySalesRow[], chickenProductIds: ReadonlySet<string>): HourlySalesTotal[] {
  const totals = new Map<number, HourlySalesTotal>();
  for (const row of rows) {
    if (!chickenProductIds.has(row.product_id)) continue;
    const jam = Number(row.jam);
    const current = totals.get(jam) ?? { jam, qty: 0, omzet: 0 };
    current.qty += Number(row.qty);
    current.omzet += Number(row.omzet);
    totals.set(jam, current);
  }
  return [...totals.values()].sort((a, b) => a.jam - b.jam);
}

export function aggregateHourlyFrying(rows: HourlyFryingRow[], chickenProductIds: ReadonlySet<string>): HourlyFryingTotal[] {
  const totals = new Map<number, HourlyFryingTotal>();
  for (const row of rows) {
    if (!chickenProductIds.has(row.product_id)) continue;
    const jam = Number(row.jam);
    const current = totals.get(jam) ?? { jam, qty_goreng: 0 };
    current.qty_goreng += Number(row.qty_goreng);
    totals.set(jam, current);
  }
  return [...totals.values()].sort((a, b) => a.jam - b.jam);
}

const REPORT_PAGE_SIZE = 1000;

export async function readAllPages<T>(buildQuery: (start: number, end: number) => PromiseLike<{ data: unknown[] | null; error: unknown }>): Promise<T[]> {
  const rows: T[] = [];
  for (let start = 0; ; start += REPORT_PAGE_SIZE) {
    const { data, error } = await buildQuery(start, start + REPORT_PAGE_SIZE - 1);
    if (error) throw error;
    const page = (data ?? []) as T[];
    rows.push(...page);
    if (page.length < REPORT_PAGE_SIZE) return rows;
  }
}

export function aggregateTopItems(
  hourlyRows: HourlyRow[],
  names: Map<string, string>,
  limit = 5,
): ItemTerlaris[] {
  const totals = new Map<string, number>();
  for (const row of hourlyRows) {
    totals.set(row.product_id, (totals.get(row.product_id) ?? 0) + Number(row.qty));
  }
  return [...totals.entries()]
    .sort((a, b) => b[1] - a[1])
    .slice(0, limit)
    .map(([productId, qty]) => ({ product_id: productId, nama: names.get(productId) ?? null, qty: qty }));
}

export function aggregateProductSales(
  rows: HourlyRow[],
  products: { id: string; nama: string }[],
): ItemTerlaris[] {
  const totals = new Map<string, number>();
  for (const row of rows) totals.set(row.product_id, (totals.get(row.product_id) ?? 0) + Number(row.qty));
  return products
    .map((product) => ({ product_id: product.id, nama: product.nama, qty: totals.get(product.id) ?? 0 }))
    .sort((a, b) => b.qty - a.qty || (a.nama ?? '').localeCompare(b.nama ?? '', 'id'));
}

function applyDummyFilter<T extends { eq: (field: string, value: unknown) => T }>(
  query: T,
  includeDummy: boolean,
): T {
  return includeDummy ? query : query.eq('is_dummy', false);
}

export async function dailyReport(date: string, includeDummy: boolean) {
  const admin = supabaseAdmin();

  let salesQuery = admin.from('v_daily_sales').select('*').eq('tanggal', date);
  salesQuery = applyDummyFilter(salesQuery, includeDummy);
  const { data: sales, error: salesErr } = await salesQuery;
  if (salesErr) throw salesErr;

  let hourlyQuery = admin.from('v_hourly_sales').select('product_id, qty, omzet').eq('tanggal', date);
  hourlyQuery = applyDummyFilter(hourlyQuery, includeDummy);
  const { data: hourly, error: hourlyErr } = await hourlyQuery;
  if (hourlyErr) throw hourlyErr;

  let lossesQuery = admin.from('v_daily_losses').select('*').eq('tanggal', date);
  lossesQuery = applyDummyFilter(lossesQuery, includeDummy);
  const { data: losses, error: lossesErr } = await lossesQuery;
  if (lossesErr) throw lossesErr;
  const salesRows = (sales ?? []) as { is_dummy?: boolean }[];
  const lossRows = (losses ?? []) as { is_dummy?: boolean }[];

  const rows = (hourly ?? []) as HourlyRow[];
  const productIds = [...new Set(rows.map((r) => r.product_id))];
  const names = new Map<string, string>();
  if (productIds.length > 0) {
    const { data: products, error: prodErr } = await admin
      .from('products')
      .select('id, nama')
      .in('id', productIds);
    if (prodErr) throw prodErr;
    for (const p of products ?? []) names.set((p as { id: string }).id, (p as { nama: string }).nama);
  }

  return {
    tanggal: date,
    penjualan: sales ?? [],
    item_terlaris: aggregateTopItems(rows, names),
    kerugian: losses ?? [],
    data_contoh: hasDummyRows([...salesRows, ...lossRows]),
  };
}

export async function hourlyReport(from: string, to: string, includeDummy: boolean) {
  const admin = supabaseAdmin();
  const sales = await readAllPages<HourlySalesRow>((start, end) => {
    let query = admin
      .from('v_hourly_sales')
      .select('tanggal, jam, product_id, qty, omzet, is_dummy')
      .gte('tanggal', from)
      .lte('tanggal', to)
      .order('tanggal')
      .order('jam')
      .order('product_id')
      .order('is_dummy');
    query = applyDummyFilter(query, includeDummy);
    return query.range(start, end);
  });
  const frying = await readAllPages<HourlyFryingRow>((start, end) => {
    let query = admin
      .from('v_hourly_frying')
      .select('tanggal, jam, product_id, qty_goreng, is_dummy')
      .gte('tanggal', from)
      .lte('tanggal', to)
      .order('tanggal')
      .order('jam')
      .order('product_id')
      .order('is_dummy');
    query = applyDummyFilter(query, includeDummy);
    return query.range(start, end);
  });

  const { data: products, error: productError } = await admin.from('products').select('id, nama, kategori, is_active');
  if (productError) throw productError;
  const productRows = (products ?? []) as { id: string; nama: string; kategori: string; is_active: boolean }[];
  const chickenProductIds = new Set(productRows.filter((product) => product.kategori === 'potongan_ayam').map((product) => product.id));

  return {
    dari: from,
    sampai: to,
    penjualan_per_jam: aggregateHourlySales(sales, chickenProductIds),
    penggorengan_per_jam: aggregateHourlyFrying(frying, chickenProductIds),
    peringkat_produk: aggregateProductSales(sales, productRows.filter((product) => product.is_active)),
    data_contoh: hasDummyRows([...sales, ...frying]),
  };
}

export async function lossesReport(from: string, to: string, includeDummy: boolean) {
  let query = supabaseAdmin()
    .from('v_daily_losses')
    .select('*')
    .gte('tanggal', from)
    .lte('tanggal', to);
  query = applyDummyFilter(query, includeDummy);
  const { data, error } = await query;
  if (error) throw error;
  return { dari: from, sampai: to, kerugian: data ?? [] };
}

export async function cancellationsReport(from: string, to: string, includeDummy: boolean) {
  let query = supabaseAdmin()
    .from('v_cancelled_transactions')
    .select('*')
    .gte('tanggal', from)
    .lte('tanggal', to)
    .order('cancelled_at', { ascending: false });
  query = applyDummyFilter(query, includeDummy);
  const { data, error } = await query;
  if (error) throw error;
  return {
    dari: from,
    sampai: to,
    pembatalan: data ?? [],
    data_contoh: hasDummyRows((data ?? []) as { is_dummy?: boolean }[]),
  };
}

export function parseIncludeDummy(raw: unknown, envDefault: boolean): boolean {
  if (raw === undefined || raw === null) return envDefault;
  if (raw === 'true') return true;
  if (raw === 'false') return false;
  throw new AppError('VALIDATION_ERROR', 'include_dummy harus true atau false');
}
