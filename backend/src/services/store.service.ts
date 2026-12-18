import { supabaseAdmin } from '../lib/supabase.js';
import { wibToday } from '../utils/wib.js';

export async function openStore(actorId: string, note: string | null) {
  const { data, error } = await supabaseAdmin()
    .rpc('fn_open_store', { p_actor: actorId, p_note: note });
  if (error) {
  console.error('[ERROR TUTUP TOKO]', {
    code: error.code,
    message: error.message,
    details: error.details,
    hint: error.hint,
  });

  throw error;
}
  return { session_id: data as string };
}

export async function closeStore(
  actorId: string,
  sisaEtalase: { product_id: string; qty_sisa: number }[],
  hasilPerkedel: { product_id: string; qty_hasil: number }[],
  note: string | null,
) {
  const { data, error } = await supabaseAdmin()
    .rpc('fn_close_store', {
      p_actor: actorId,
      p_sisa_etalase: sisaEtalase,
      p_hasil_perkedel: hasilPerkedel,
      p_note: note,
    });

  if (error) {
    console.error('[fn_close_store]', {
      code: error.code,
      message: error.message,
      details: error.details,
      hint: error.hint,
    });

    throw error;
  }

  return data as {
    session: Record<string, unknown>;
    warnings: unknown[];
  };
}

export interface ClosingItem {
  product_id: string;
  nama: string;
  qty: number;
  is_active: boolean;
}

export async function closingItems(): Promise<ClosingItem[]> {
  const { data, error } = await supabaseAdmin()
    .from('stock_balances')
    .select('product_id, qty, products(nama, kategori, track_stock, is_active)')
    .eq('location', 'etalase')
    .gt('qty', 0);
  if (error) throw error;

  type Row = {
    product_id: string;
    qty: number;
    products: { nama: string; kategori: string; track_stock: boolean; is_active: boolean }
      | { nama: string; kategori: string; track_stock: boolean; is_active: boolean }[]
      | null;
  };
  const rows = (data ?? []) as Row[];
  return rows
    .flatMap((row) => {
      const product = Array.isArray(row.products) ? row.products[0] : row.products;
      if (!product || product.kategori !== 'potongan_ayam' || !product.track_stock) return [];
      return [{
        product_id: row.product_id,
        nama: product.nama,
        qty: Number(row.qty),
        is_active: product.is_active,
      }];
    })
    .sort((a, b) => a.nama.localeCompare(b.nama, 'id') || a.product_id.localeCompare(b.product_id));
}

export async function currentSession() {
  const date = wibToday();
  const fields = 'id, business_date, session_no, status, opened_at, closed_at, total_omzet, total_transaksi, note';
  const active = await supabaseAdmin().from('closing_sessions').select(fields)
    .eq('status', 'open').order('business_date').order('session_no').limit(1).maybeSingle();
  if (active.error) throw active.error;
  if (active.data) return { business_date: date, sesi: active.data, sesi_tertunda: active.data.business_date !== date };
  const { data, error } = await supabaseAdmin().from('closing_sessions').select(fields)
    .eq('business_date', date).order('session_no', { ascending: false }).limit(1).maybeSingle();
  if (error) {
  console.error('[ERROR TUTUP TOKO]', {
    code: error.code,
    message: error.message,
    details: error.details,
    hint: error.hint,
  });

  throw error;
}
  return { business_date: date, sesi: data, sesi_tertunda: false };
}
