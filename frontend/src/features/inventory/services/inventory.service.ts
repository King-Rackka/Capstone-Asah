import api from '../../../services/api';
import { isAxiosError } from 'axios';
import type { Stock, Product, Movement, Action } from '../types/inventory.types';
export async function getInventory(signal?: AbortSignal) {
  const [stock, products] = await Promise.all([api.get<{
    data: Stock[];
  }>('/stock', { signal }), api.get<{
    data: {
      products: Product[];
    };
  }>('/products', { signal })]);
  return { stock: stock.data.data, products: products.data.data.products.filter(p => p.is_active && p.track_stock && p.kategori !== 'paket') };
}
export async function getMovements(from: string, to: string, type: string, signal?: AbortSignal) {
  const r = await api.get<{
    data: {
      mutasi: Movement[];
    };
  }>(
    '/stock/movements',
    { params: { from, to, ...(type ? { type } : {}) }, signal }
  );
  return r.data.data.mutasi;
}
export async function saveStock(action: Action, body: object) {
  const paths = {
    in: '/stock/in',
    fry: '/stock/fry',
    production: '/stock/perkedel-production',
    correction: '/stock/corrections-batch',
    threshold: '/stock/thresholds'
  };
  // Idempotensi batch: satu client_ref per submit — retry jaringan tidak
  // menggandakan stok. Threshold tidak berbatch.
  const isBatch = action === 'in' || action === 'fry' || action === 'production' || action === 'correction';
  const payload = isBatch
    ? { ...body, client_ref: crypto.randomUUID() }
    : body;
  if (action === 'threshold')
    await api.put(paths[action], payload);
  else
    await api.post(paths[action], payload);
}
export function errorMessage(e: unknown) {
  if (isAxiosError(e))
    return e.response?.data?.error?.message
      || (e.response ? 'Permintaan gagal.' : 'Koneksi gagal atau waktu habis. Periksa stok sebelum mengulang.'); return e instanceof Error ? e.message : 'Terjadi kesalahan.';
}
