import { AppError } from '../lib/errors.js';
import { supabaseAdmin } from '../lib/supabase.js';
import { wibRange, wibToday } from '../utils/wib.js';

export interface StockInItem {
  product_id: string;
  qty: number;
  alokasi_perkedel?: number;
  total_potong?: number;
}

// Satu RPC = satu transaksi database; kegagalan membatalkan seluruh batch.
// client_ref membuat batch idempoten: retry dengan ref sama tidak menggandakan stok.
export async function stockIn(
  actorId: string,
  items: StockInItem[],
  note: string | null,
  clientRef: string,
): Promise<{ diisi: unknown[]; deduplicated?: boolean }> {
  const { data, error } = await supabaseAdmin().rpc('fn_stock_in_batch', {
    p_actor: actorId,
    p_items: items,
    p_note: note,
    p_client_ref: clientRef,
  });
  if (error) throw error;
  return data as { diisi: unknown[]; deduplicated?: boolean };
}

// Satu RPC = satu transaksi database; kegagalan membatalkan seluruh batch.
export async function fry(
  actorId: string,
  items: { product_id: string; qty: number }[],
  note: string | null,
  clientRef: string,
): Promise<{ digoreng: number; deduplicated?: boolean }> {
  const { data, error } = await supabaseAdmin().rpc('fn_fry_batch', {
    p_actor: actorId,
    p_items: items,
    p_note: note,
    p_client_ref: clientRef,
  });
  if (error) throw error;
  return data as { digoreng: number; deduplicated?: boolean };
}

// Satu RPC = satu transaksi database; kegagalan membatalkan seluruh batch.
export async function perkedelProduction(
  actorId: string,
  items: { product_id: string; qty: number }[],
  note: string | null,
  clientRef: string,
  usedCut: number,
  usedLeft: number,
): Promise<{ diproduksi: number; deduplicated?: boolean }> {
  const { data, error } = await supabaseAdmin().rpc('fn_inventory_perkedel_production', {
    p_actor: actorId,
    p_items: items,
    p_note: note,
    p_client_ref: clientRef,
    p_used_cut: usedCut,
    p_used_left: usedLeft,
  });
  if (error) throw error;
  return data as { diproduksi: number; deduplicated?: boolean };
}

export async function stockByLocation(location?: string) {
  let query = supabaseAdmin()
    .from('v_stock_current')
    .select('product_id, nama, kategori, location, qty, min_stock, is_below_min')
    .order('nama');
  if (location) query = query.eq('location', location);
  const { data, error } = await query;
  if (error) throw error;
  return data ?? [];
}

// FS-13: ambang wajib sah per kategori — potongan ayam di freezer/etalase,
// kategori lain hanya gudang.
export async function setThresholds(
  items: { product_id: string; location: string; min_stock: number | null }[],
): Promise<{ diatur: number }> {
  const admin = supabaseAdmin();
  for (const item of items) {
    const { data: product, error } = await admin
      .from('products')
      .select('nama, kategori, track_stock')
      .eq('id', item.product_id)
      .maybeSingle();
    if (error) throw error;
    if (!product) throw new AppError('VALIDATION_ERROR', `Produk ${item.product_id} tidak ditemukan`);

    const p = product as unknown as { nama: string; kategori: string; track_stock: boolean };
    if (!p.track_stock) {
      throw new AppError('VALIDATION_ERROR', `${p.nama} tidak mencatat stok sehingga tidak punya ambang`);
    }
    const sah = p.kategori === 'potongan_ayam'
      ? item.location === 'freezer' || item.location === 'etalase'
      : item.location === 'gudang';
    if (!sah) {
      throw new AppError('VALIDATION_ERROR', `Lokasi ${item.location} tidak sah untuk kategori ${p.kategori}`);
    }
  }

  const now = new Date().toISOString();
  const { error } = await admin
    .from('stock_thresholds')
    .upsert(items.map((i) => ({ product_id: i.product_id, location: i.location, min_stock: i.min_stock, updated_at: now })));
  if (error) throw error;
  return { diatur: items.length };
}

export async function corrections(
  actorId: string,
  body: { product_id: string; location: string; qty: number; direction: 'tambah' | 'kurang'; reason: string; opname_session_id?: string },
) {
  const { data, error } = await supabaseAdmin()
    .rpc('fn_correct_stock', {
      p_product_id: body.product_id,
      p_location: body.location,
      p_qty: body.qty,
      p_direction: body.direction,
      p_reason: body.reason,
      p_actor: actorId,
      p_session_id: body.opname_session_id ?? null,
    });
  if (error) throw error;
  return data;
}

export async function movements(from: string, to: string, type?: string) {
  const start = wibRange(from).startUtc;
  const end = wibRange(to).endUtc;
  if (from > to) {
    throw new AppError('VALIDATION_ERROR', 'from tidak boleh setelah to');
  }

  let query = supabaseAdmin()
    .from('stock_movements')
    .select('id, product_id, products(nama), type, from_location, to_location, qty, reason, note, created_by, created_at')
    .gte('created_at', start)
    .lte('created_at', end)
    .order('id', { ascending: false })
    .limit(200);
  if (type) query = query.eq('type', type);

  const { data, error } = await query;
  if (error) throw error;
  const rows = data ?? [];
  const ids = [...new Set(rows.map(row => row.created_by).filter(Boolean))];
  const names = new Map<string, string>();
  if (ids.length) {
    const { data: profiles, error: profileError } = await supabaseAdmin()
      .from('profiles').select('id, nama').in('id', ids);
    if (profileError) throw profileError;
    for (const profile of profiles ?? []) names.set(profile.id, profile.nama);
  }
  return { dari: from, sampai: to, mutasi: rows.map(row => ({
    ...row, petugas_nama: names.get(row.created_by) ?? null,
  })) };

}

export async function productionAllocations() {
  const date = wibToday();
  const { startUtc, endUtc } = wibRange(date);

  const totals = {
    alokasi_perkedel: 0,
    sisa_ke_perkedel: 0,
  };

  const admin = supabaseAdmin();
  const pageSize = 500;

  for (let offset = 0; ; offset += pageSize) {
    const { data, error } = await admin
      .from('stock_movements')
      .select('id, type, qty')
      .in('type', [
        'alokasi_perkedel',
        'sisa_ke_perkedel',
      ])
      .gte('created_at', startUtc)
      .lte('created_at', endUtc)
      .order('id')
      .range(offset, offset + pageSize - 1);

    if (error) throw error;

    for (const row of data ?? []) {
      if (row.type === 'alokasi_perkedel') {
        totals.alokasi_perkedel += Number(row.qty);
      } else if (row.type === 'sisa_ke_perkedel') {
        totals.sisa_ke_perkedel += Number(row.qty);
      }
    }

    if (!data || data.length < pageSize) {
      break;
    }
  }

  return {
    date,
    ...totals,
  };
}

export async function correctionBatch(actorId: string, body: {
  client_ref: string;
  reason: string;
  items: { product_id: string; location: string; expected_qty: number; actual_qty: number }[];
}) {
  const { data, error } = await supabaseAdmin().rpc('fn_inventory_correction_batch', {
    p_actor: actorId, p_items: body.items, p_reason: body.reason, p_client_ref: body.client_ref,
  });
  if (error) throw error;
  return data;
}

export async function productionBalance() {
  const { data, error } = await supabaseAdmin().from('perkedel_material_balance')
    .select('alokasi_perkedel, sisa_ke_perkedel, since').eq('singleton', true).single();
  if (error) throw error;
  return data;
}
