import { AppError } from '../lib/errors.js';
import { getEnv } from '../config/env.js';
import { supabaseAdmin } from '../lib/supabase.js';
import { wibToday } from '../utils/wib.js';

export interface StockSummaryItem {
  product_id: string;
  product_name: string;
  kategori: string;
  location: string | null;
  qty: number | null;
  unit: string;
  min_stock: number | null;
  is_below_min: boolean;
  track_stock: boolean;
}

export interface ProductRow {
  id: string;
  nama: string;
  kategori: string;
  unit: string;
  track_stock: boolean;
}

export interface StockRow {
  product_id: string;
  location: string;
  qty: number;
  min_stock: number | null;
  is_below_min: boolean;
}

// Spec kontrak AI-06: items memuat SEMUA produk aktif selain paket.
// track_stock=false dikirim dengan qty/location/min_stock null dan
// is_below_min false — chatbot membedakan "tidak dicatat" dari "belum terdaftar".
export function buildStockSummaryItems(products: ProductRow[], stock: StockRow[]): StockSummaryItem[] {
  const byProduct = new Map<string, StockRow[]>();
  for (const s of stock) {
    const list = byProduct.get(s.product_id) ?? [];
    list.push(s);
    byProduct.set(s.product_id, list);
  }

  const items: StockSummaryItem[] = [];
  for (const p of products) {
    // Kontrak: paket tidak pernah muncul di items (stoknya dari komponen).
    if (p.kategori === 'paket') continue;
    if (!p.track_stock) {
      items.push({
        product_id: p.id,
        product_name: p.nama,
        kategori: p.kategori,
        location: null,
        qty: null,
        unit: p.unit,
        min_stock: null,
        is_below_min: false,
        track_stock: false,
      });
      continue;
    }

    const rows = byProduct.get(p.id) ?? [];
    if (rows.length === 0) {
      // Produk berstok tanpa baris saldo: kirim satu baris nol di lokasi jualnya
      // agar chatbot tidak menganggap produk hilang.
      const fallbackLocation = p.kategori === 'potongan_ayam' ? 'etalase' : 'gudang';
      items.push({
        product_id: p.id,
        product_name: p.nama,
        kategori: p.kategori,
        location: fallbackLocation,
        qty: 0,
        unit: p.unit,
        min_stock: null,
        is_below_min: false,
        track_stock: true,
      });
      continue;
    }
    for (const s of rows) {
      items.push({
        product_id: p.id,
        product_name: p.nama,
        kategori: p.kategori,
        location: s.location,
        qty: s.qty,
        unit: p.unit,
        min_stock: s.min_stock,
        is_below_min: s.is_below_min,
        track_stock: true,
      });
    }
  }
  return items;
}

export function aggregateSalesSummary(rows: { total_omzet: string | number; jumlah_transaksi: number }[]): {
  total_omzet: number;
  jumlah_transaksi: number;
} {
  return rows.reduce<{ total_omzet: number; jumlah_transaksi: number }>(
    (acc, r) => ({
      total_omzet: acc.total_omzet + Number(r.total_omzet),
      jumlah_transaksi: acc.jumlah_transaksi + Number(r.jumlah_transaksi),
    }),
    { total_omzet: 0, jumlah_transaksi: 0 },
  );
}

export async function stockSummary() {
  const admin = supabaseAdmin();
  const { data: products, error: pErr } = await admin
    .from('products')
    .select('id, nama, kategori, unit, track_stock')
    .eq('is_active', true)
    .neq('kategori', 'paket');
  if (pErr) throw pErr;

  const { data: stock, error: sErr } = await admin
    .from('v_stock_current')
    .select('product_id, location, qty, min_stock, is_below_min');
  if (sErr) throw sErr;

  const { data: paket, error: pakErr } = await admin
    .from('v_paket_availability')
    .select('paket_product_id, paket_nama, available, komponen_penghambat');
  if (pakErr) throw pakErr;

  return {
    as_of: new Date().toISOString(),
    business_date: wibToday(),
    items: buildStockSummaryItems(
      (products ?? []) as ProductRow[],
      (stock ?? []) as StockRow[],
    ),
    paket_availability: paket ?? [],
  };
}

export async function salesSummary(date: string) {
  const includeDummy = getEnv().INCLUDE_DUMMY_DATA;
  let query = supabaseAdmin().from('v_daily_sales').select('*').eq('tanggal', date);
  if (!includeDummy) query = query.eq('is_dummy', false);
  const { data, error } = await query;
  if (error) throw error;

  const total = aggregateSalesSummary((data ?? []) as { total_omzet: string | number; jumlah_transaksi: number }[]);
  return {
    business_date: date,
    timezone: 'Asia/Jakarta',
    total_omzet: total.total_omzet,
    jumlah_transaksi: total.jumlah_transaksi,
  };
}
