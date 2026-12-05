import { AppError } from '../lib/errors.js';
import { supabaseAdmin } from '../lib/supabase.js';
import type { AuthRole } from '../middleware/auth.js';

export interface OpnameFillItem {
  product_id: string;
  location: string;
  physical_qty: number;
}

export interface OpnameItemRow {
  product_id: string;
  location: string;
  system_qty: number;
  physical_qty: number | null;
  kategori: string;
}

// Akurasi dihitung per kategori (§5.10): menjumlahkan potong/porsi/buah dalam
// satu pecahan membuat item bervolume besar mendominasi.
export function computeOpnameAccuracy(
  items: OpnameItemRow[],
): Record<string, number | null> {
  const groups = new Map<string, { diff: number; system: number }>();
  for (const item of items) {
    if (item.physical_qty === null) continue;
    const g = groups.get(item.kategori) ?? { diff: 0, system: 0 };
    g.diff += Math.abs(item.physical_qty - item.system_qty);
    g.system += item.system_qty;
    groups.set(item.kategori, g);
  }
  const result: Record<string, number | null> = {};
  for (const [kategori, g] of groups) {
    result[kategori] = g.system === 0 ? null : Math.round((1 - g.diff / g.system) * 10000) / 10000;
  }
  return result;
}

async function loadItems(sessionId: string): Promise<OpnameItemRow[]> {
  const { data, error } = await supabaseAdmin()
    .from('opname_items')
    .select('product_id, location, system_qty, physical_qty, products(kategori)')
    .eq('session_id', sessionId);
  if (error) throw error;
  return (data ?? []).map((row) => {
    const r = row as unknown as {
      product_id: string;
      location: string;
      system_qty: number;
      physical_qty: number | null;
      products: { kategori: string } | null;
    };
    return {
      product_id: r.product_id,
      location: r.location,
      system_qty: r.system_qty,
      physical_qty: r.physical_qty,
      kategori: r.products?.kategori ?? 'lainnya',
    };
  });
}

export async function openOpname(actorId: string) {
  const { data, error } = await supabaseAdmin()
    .rpc('fn_open_opname', { p_actor: actorId });
  if (error) throw error;
  return { session_id: data as string };
}

export async function getOpname(sessionId: string) {
  const { data: session, error } = await supabaseAdmin()
    .from('opname_sessions')
    .select('id, status, opened_by, opened_at, locked_by, locked_at, note')
    .eq('id', sessionId)
    .maybeSingle();
  if (error) throw error;
  if (!session) throw new AppError('NOT_FOUND', 'Sesi opname tidak ditemukan');

  const items = await loadItems(sessionId);
  return {
    sesi: session,
    items: items,
    akurasi_per_kategori: computeOpnameAccuracy(items),
  };
}

export async function fillOpname(sessionId: string, items: OpnameFillItem[]) {
  const { data: session, error } = await supabaseAdmin()
    .from('opname_sessions')
    .select('status')
    .eq('id', sessionId)
    .maybeSingle();
  if (error) throw error;
  if (!session) throw new AppError('NOT_FOUND', 'Sesi opname tidak ditemukan');
  if ((session as { status: string }).status !== 'draft') {
    throw new AppError('OPNAME_LOCKED', 'Sesi opname sudah terkunci dan tidak bisa diubah');
  }

  const now = new Date().toISOString();
  for (const item of items) {
    const { data: updated, error: updErr } = await supabaseAdmin()
      .from('opname_items')
      .update({ physical_qty: item.physical_qty, checked_at: now })
      .eq('session_id', sessionId)
      .eq('product_id', item.product_id)
      .eq('location', item.location)
      .select('id');
    if (updErr) throw updErr;
    if (!updated || updated.length === 0) {
      throw new AppError(
        'NOT_FOUND',
        `Item produk ${item.product_id} di lokasi ${item.location} tidak ada di sesi ini`,
      );
    }
  }
  return { diisi: items.length };
}

export async function lockOpname(actorId: string, sessionId: string) {
  const { error } = await supabaseAdmin()
    .rpc('fn_lock_opname', { p_session_id: sessionId, p_actor: actorId });
  if (error) throw error;
  return getOpname(sessionId);
}

export async function assertOwnerOnly(actorRole: AuthRole): Promise<void> {
  if (actorRole !== 'owner') {
    throw new AppError('FORBIDDEN', 'Hanya owner yang boleh mengakses opname');
  }
}
