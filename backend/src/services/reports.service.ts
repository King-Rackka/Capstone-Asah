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
  };
}

export async function hourlyReport(from: string, to: string, includeDummy: boolean) {
  let salesQuery = supabaseAdmin()
    .from('v_hourly_sales')
    .select('*')
    .gte('tanggal', from)
    .lte('tanggal', to);
  salesQuery = applyDummyFilter(salesQuery, includeDummy);
  const { data: sales, error: salesErr } = await salesQuery;
  if (salesErr) throw salesErr;

  let fryingQuery = supabaseAdmin()
    .from('v_hourly_frying')
    .select('*')
    .gte('tanggal', from)
    .lte('tanggal', to);
  fryingQuery = applyDummyFilter(fryingQuery, includeDummy);
  const { data: frying, error: fryingErr } = await fryingQuery;
  if (fryingErr) throw fryingErr;

  return { dari: from, sampai: to, penjualan_per_jam: sales ?? [], penggorengan_per_jam: frying ?? [] };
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
  return { dari: from, sampai: to, pembatalan: data ?? [] };
}

export function parseIncludeDummy(raw: unknown, envDefault: boolean): boolean {
  if (raw === undefined || raw === null) return envDefault;
  if (raw === 'true') return true;
  if (raw === 'false') return false;
  throw new AppError('VALIDATION_ERROR', 'include_dummy harus true atau false');
}
