import { AppError } from '../lib/errors.js';
import { supabaseAdmin } from '../lib/supabase.js';
import { wibRange } from '../utils/wib.js';

export interface StockInItem {
  product_id: string;
  qty: number;
  alokasi_perkedel?: number;
  total_potong?: number;
}

// Invariant §5.4.1: masuk (layak jual) + alokasi perkedel = total potong.
// Total potong wajib dikirim bila ada alokasi perkedel.
export async function stockIn(
  actorId: string,
  items: StockInItem[],
  note: string | null,
): Promise<{ diisi: unknown[] }> {
  const admin = supabaseAdmin();
  const hasil: unknown[] = [];

  // F-08: produk duplikat dalam satu submit ditolak (restock dobel).
  const ids = new Set(items.map((i) => i.product_id));
  if (ids.size !== items.length) {
    throw new AppError('VALIDATION_ERROR', 'Ada produk yang duplikat dalam daftar stok masuk');
  }

  for (const item of items) {
    const { data: product, error } = await admin
      .from('products')
      .select('id, nama, kategori, track_stock')
      .eq('id', item.product_id)
      .maybeSingle();
    if (error) throw error;
    if (!product) throw new AppError('VALIDATION_ERROR', `Produk ${item.product_id} tidak ditemukan`);

    const p = product as unknown as { nama: string; kategori: string; track_stock: boolean };
    if (!p.track_stock) {
      throw new AppError('VALIDATION_ERROR', `${p.nama} tidak mencatat stok`);
    }

    const alokasi = item.alokasi_perkedel ?? 0;
    if (alokasi > 0) {
      if (p.kategori !== 'potongan_ayam') {
        throw new AppError('VALIDATION_ERROR', `Alokasi perkedel hanya untuk produk potongan ayam`);
      }
      if (item.total_potong === undefined) {
        throw new AppError('VALIDATION_ERROR', `${p.nama}: total_potong wajib diisi bila ada alokasi perkedel`);
      }
      if (item.qty + alokasi !== item.total_potong) {
        throw new AppError(
          'VALIDATION_ERROR',
          `${p.nama}: masuk (${item.qty}) + alokasi perkedel (${alokasi}) harus sama dengan total potong (${item.total_potong})`,
        );
      }
    }

    const location = p.kategori === 'potongan_ayam' ? 'freezer' : 'gudang';
    const { error: moveErr } = await admin.rpc('fn_move_stock', {
      p_product_id: item.product_id,
      p_type: 'masuk',
      p_qty: item.qty,
      p_actor: actorId,
      p_to: location,
      p_note: note,
    });
    if (moveErr) throw moveErr;

    if (alokasi > 0) {
      const { error: alokErr } = await admin.rpc('fn_log_perkedel_allocation', {
        p_product_id: item.product_id,
        p_qty: alokasi,
        p_actor: actorId,
        p_note: note,
      });
      if (alokErr) throw alokErr;
    }

    hasil.push({ product_id: item.product_id, nama: p.nama, masuk: item.qty, lokasi: location, alokasi_perkedel: alokasi });
  }

  return { diisi: hasil };
}

export async function fry(
  actorId: string,
  items: { product_id: string; qty: number }[],
  note: string | null,
): Promise<{ digoreng: number }> {
  const admin = supabaseAdmin();
  for (const item of items) {
    const { error } = await admin.rpc('fn_move_stock', {
      p_product_id: item.product_id,
      p_type: 'goreng',
      p_qty: item.qty,
      p_actor: actorId,
      p_from: 'freezer',
      p_to: 'etalase',
      p_note: note,
    });
    if (error) throw error;
  }
  return { digoreng: items.length };
}

export async function perkedelProduction(
  actorId: string,
  items: { product_id: string; qty: number }[],
  note: string | null,
): Promise<{ diproduksi: number }> {
  const admin = supabaseAdmin();
  for (const item of items) {
    const { error } = await admin.rpc('fn_move_stock', {
      p_product_id: item.product_id,
      p_type: 'produksi_perkedel',
      p_qty: item.qty,
      p_actor: actorId,
      p_to: 'gudang',
      p_note: note,
    });
    if (error) throw error;
  }
  return { diproduksi: items.length };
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
  return { dari: from, sampai: to, mutasi: data ?? [] };
}
