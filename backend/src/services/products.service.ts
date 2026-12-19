import { AppError } from '../lib/errors.js';
import { supabaseAdmin } from '../lib/supabase.js';
import { wibToday } from '../utils/wib.js';

export interface ProductRow {
  id: string;
  nama: string;
  kategori: string;
  unit: string;
  harga: string | number;
  is_active: boolean;
  track_stock: boolean;
}

export async function listProducts(includeInactive = false) {
  const admin = supabaseAdmin();
  let query = admin
    .from('products')
    .select('id, nama, kategori, unit, harga, is_active, track_stock');
  if (!includeInactive) query = query.eq('is_active', true);
  const { data: products, error } = await query.order('nama');
  if (error) throw error;

  const { data: thresholds, error: tErr } = await admin
    .from('stock_thresholds')
    .select('product_id, location, min_stock');
  if (tErr) throw tErr;

  const { data: resep, error: rErr } = await admin
    .from('paket_items')
    .select('paket_product_id, component_product_id, qty');
  if (rErr) throw rErr;

  const { data: paketAvail, error: pErr } = await admin
    .from('v_paket_availability')
    .select('paket_product_id, available, komponen_penghambat');
  if (pErr) throw pErr;

  const rows = (products ?? []) as ProductRow[];
  const ambang = new Map<string, Record<string, number | null>>();
  for (const t of (thresholds ?? []) as { product_id: string; location: string; min_stock: number | null }[]) {
    const m = ambang.get(t.product_id) ?? {};
    m[t.location] = t.min_stock;
    ambang.set(t.product_id, m);
  }

  const namaById = new Map(rows.map((p) => [p.id, p.nama]));
  const komposisi = new Map<string, { product_id: string; nama: string | null; qty: number }[]>();
  for (const r of (resep ?? []) as { paket_product_id: string; component_product_id: string; qty: number }[]) {
    const list = komposisi.get(r.paket_product_id) ?? [];
    list.push({ product_id: r.component_product_id, nama: namaById.get(r.component_product_id) ?? null, qty: r.qty });
    komposisi.set(r.paket_product_id, list);
  }
  const tersedia = new Map(
    ((paketAvail ?? []) as { paket_product_id: string; available: number | null; komponen_penghambat: string | null }[]).map(
      (v) => [v.paket_product_id, { available: v.available, komponen_penghambat: v.komponen_penghambat }],
    ),
  );

  return {
    products: rows.map((p) => ({ ...p, ambang_minimum: ambang.get(p.id) ?? {} })),
    paket: rows
      .filter((p) => p.kategori === 'paket')
      .map((p) => ({
        product_id: p.id,
        nama: p.nama,
        harga: p.harga,
        komposisi: komposisi.get(p.id) ?? [],
        ketersediaan: tersedia.get(p.id) ?? { available: null, komponen_penghambat: null },
      })),
  };
}

export async function createProduct(
  body: { nama: string; kategori: string; unit: string; harga: number; track_stock: boolean },
) {
  const { data, error } = await supabaseAdmin()
    .from('products')
    .insert({
      nama: body.nama,
      kategori: body.kategori,
      unit: body.unit,
      harga: body.harga,
      track_stock: body.track_stock,
    })
    .select('id, nama, kategori, unit, harga, track_stock')
    .single();
  if (error) throw error;
  return data;
}

export async function updateProduct(
  id: string,
  body: { nama?: string; kategori?: string; unit?: string; harga?: number; is_active?: boolean; track_stock?: boolean },
) {
  const patch: Record<string, unknown> = {};
  if (body.nama !== undefined) patch.nama = body.nama;
  if (body.kategori !== undefined) patch.kategori = body.kategori;
  if (body.unit !== undefined) patch.unit = body.unit;
  if (body.harga !== undefined) patch.harga = body.harga;
  if (body.is_active !== undefined) patch.is_active = body.is_active;
  if (body.track_stock !== undefined) patch.track_stock = body.track_stock;
  if (Object.keys(patch).length === 0) {
    throw new AppError('VALIDATION_ERROR', 'Tidak ada perubahan yang dikirim');
  }

  const admin = supabaseAdmin();
  if (body.is_active === false) {
    const { data: current, error: currentError } = await admin
      .from('products')
      .select('id, nama, unit, is_active')
      .eq('id', id)
      .maybeSingle();
    if (currentError) throw currentError;
    if (!current) throw new AppError('NOT_FOUND', 'Produk tidak ditemukan');

    const product = current as { id: string; nama: string; unit: string; is_active: boolean };
    if (product.is_active) {
      const { data: balances, error: balanceError } = await admin
        .from('stock_balances')
        .select('location, qty')
        .eq('product_id', id)
        .gt('qty', 0);
      if (balanceError) throw balanceError;

      const positive = (balances ?? []) as { location: string; qty: number }[];
      const total = positive.reduce((sum, row) => sum + Number(row.qty), 0);
      if (total > 0) {
        const locations = positive.map((row) => row.location).join(', ');
        throw new AppError(
          'PRODUCT_HAS_STOCK',
          `Menu "${product.nama}" masih memiliki stok ${total} ${product.unit} di ${locations}. Kosongkan stok atau catat sisa etalase saat tutup toko sebelum menonaktifkan menu.`,
        );
      }
    }
  }

  const { data, error } = await admin
    .from('products')
    .update(patch)
    .eq('id', id)
    .select('id, nama, kategori, unit, harga, is_active, track_stock')
    .maybeSingle();
  if (error) throw error;
  if (!data) throw new AppError('NOT_FOUND', 'Produk tidak ditemukan');
  return data;
}

export async function deleteProduct(id: string) {
  const admin = supabaseAdmin();

  const { data: product, error: productErr } = await admin
    .from('products')
    .select('id, nama, kategori')
    .eq('id', id)
    .maybeSingle();

  if (productErr) throw productErr;

  if (!product) {
    throw new AppError(
      'NOT_FOUND',
      'Produk tidak ditemukan',
    );
  }

  const jejak: Array<[string, number]> = [];

  const cek = async (table: string, column: string) => {
    const { count, error } = await admin
      .from(table)
      .select('*', {
        count: 'exact',
        head: true,
      })
      .eq(column, id);

    if (error) {
      console.error(`Gagal memeriksa tabel ${table}:`, error);
      throw error;
    }

    jejak.push([table, count ?? 0]);
  };

  await cek('stock_movements', 'product_id');

  await cek('transaction_items', 'product_id');

  await cek('opname_items', 'product_id');

  await cek('stock_forecasts', 'product_id');

  await cek('paket_items', 'component_product_id');

  const ada = jejak.find(
    ([, jumlah]) => jumlah > 0,
  );

  if (ada) {
    throw new AppError(
      'PRODUCT_HAS_HISTORY',
      'Produk sudah memiliki riwayat atau digunakan dalam paket lain. Silakan nonaktifkan produk.',
    );
  }

  const { error } = await admin
    .from('products')
    .delete()
    .eq('id', id);

  if (error) {
    console.error('Gagal menghapus produk:', error);
    throw error;
  }

  return { terhapus: true };
}

// Resep paket berkomposisi tetap: ganti seluruh isi resep satu paket.
export async function replaceResep(paketId: string, items: { product_id: string; qty: number }[]) {
  const admin = supabaseAdmin();
  const { data: paket, error } = await admin
    .from('products')
    .select('id, nama, kategori, is_active')
    .eq('id', paketId)
    .maybeSingle();
  if (error) throw error;
  if (!paket) throw new AppError('NOT_FOUND', 'Produk paket tidak ditemukan');
  const p = paket as unknown as { nama: string; kategori: string; is_active: boolean };
  if (p.kategori !== 'paket') {
    throw new AppError('VALIDATION_ERROR', 'Resep hanya untuk produk kategori paket');
  }

  const ids = new Set(items.map((i) => i.product_id));
  if (ids.size !== items.length) {
    throw new AppError('VALIDATION_ERROR', 'Ada komponen yang duplikat');
  }

  for (const componentId of ids) {
    const { data: comp, error: cErr } = await admin
      .from('products')
      .select('nama, kategori, is_active')
      .eq('id', componentId)
      .maybeSingle();
    if (cErr) throw cErr;
    if (!comp) throw new AppError('VALIDATION_ERROR', `Komponen ${componentId} tidak ditemukan`);
    const c = comp as unknown as { nama: string; kategori: string; is_active: boolean };
    if (c.kategori === 'paket') {
      throw new AppError('VALIDATION_ERROR', 'Komponen tidak boleh paket (resep tidak boleh bersarang)');
    }
    if (!c.is_active) {
      throw new AppError('VALIDATION_ERROR', `Komponen ${c.nama} nonaktif`);
    }
  }

  const { error: delErr } = await admin.from('paket_items').delete().eq('paket_product_id', paketId);
  if (delErr) throw delErr;
  const { error: insErr } = await admin
    .from('paket_items')
    .insert(items.map((i) => ({ paket_product_id: paketId, component_product_id: i.product_id, qty: i.qty })));
  if (insErr) throw insErr;

  return { paket_product_id: paketId, nama: p.nama, komposisi: items };
}

export function todayIso(): string {
  return wibToday();
}
