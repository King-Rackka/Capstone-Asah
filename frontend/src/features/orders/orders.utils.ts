import type { CartItem, OrderProduct, Transaction, OrderDisplayStatus, CreateTransactionRequest, SalesChannel, PaymentMethod } from './types/orders.types';
import type { MenuProduct } from '../menu/types/menu.types';
export { formatRupiah } from '../menu/types/menu.types';
export function wibDate(date = new Date()): string {
  const parts = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jakarta', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(date);
  const part = (type: string) => parts.find(p => p.type === type)?.value;
  return `${part('year')}-${part('month')}-${part('day')}`;
}
export function getOrderStatus(tx: Transaction): OrderDisplayStatus {
  if (tx.status === 'cancelled')
    return 'cancelled';
  if (tx.status === 'confirmed' && tx.payment_status === 'paid')
    return 'confirmed';
  if (tx.status === 'draft' && tx.payment_status === 'pending')
    return 'pending';
  if (tx.status === 'draft' && tx.payment_status === 'failed')
    return 'failed';
  return 'unknown';
}
export const ORDER_STATUS_LABELS: Record<OrderDisplayStatus, string> = {
  pending: 'Menunggu bayar',
  failed: 'Pembayaran gagal',
  confirmed: 'Selesai',
  cancelled: 'Dibatalkan',
  unknown: 'Status tidak dikenal'
};
export function calculateCartTotal(cart: CartItem[], catalog: OrderProduct[]): number {
  const map = new Map(catalog.map(p => [p.id, p]));
  return cart.reduce(
    (sum, item) => {
      const product = map.get(item.product_id);
      if (!product || !Number.isFinite(product.harga) || product.harga < 0)
        throw new Error('Harga produk tidak tersedia. Muat ulang katalog.');
      return sum + Math.round(product.harga * 100) * item.qty;
    },
    0
  ) / 100;
}
// Gabungkan kebutuhan produk satuan dan seluruh komponen paket.
export function validateCart(cart: CartItem[], catalog: OrderProduct[]): string[] {
  const errors: string[] = [];
  const map = new Map(catalog.map(p => [p.id, p]));
  const needs = new Map<string, {
    product: MenuProduct;
    qty: number;
  }>();
  const seen = new Set<string>();
  function add(product: MenuProduct, qty: number) {
    if (!product.is_active) {
      errors.push(`${product.nama} tidak aktif.`);
      return;
    }
    if (!product.track_stock)
      return;
    needs.set(product.id, { product, qty: (needs.get(product.id)?.qty ?? 0) + qty });
  }
  if (!cart.length || cart.length > 50)
    errors.push('Keranjang harus berisi 1–50 jenis menu.');
  for (const item of cart) {
    if (seen.has(item.product_id)) {
      errors.push('Produk duplikat dalam keranjang.');
      continue;
    }
    seen.add(item.product_id);
    if (!Number.isInteger(item.qty) || item.qty < 1 || item.qty > 99) {
      errors.push('Jumlah per menu harus 1–99.');
      continue;
    }
    const product = map.get(item.product_id);
    if (!product?.is_active) {
      errors.push('Menu tidak tersedia. Muat ulang katalog.');
      continue;
    }
    if (product.kategori === 'paket') {
      if (!product.items.length) {
        errors.push(`${product.nama} belum memiliki komposisi.`);
        continue;
      }
      if (product.kapasitas !== null && item.qty > product.kapasitas)
        errors.push(`Kapasitas ${product.nama} tidak mencukupi.`);
      for (const component of product.items) {
        const leaf = map.get(component.component_product_id);
        if (!leaf || leaf.kategori === 'paket' || !Number.isInteger(component.qty) || component.qty < 1) {
          errors.push(`Komposisi ${product.nama} tidak valid.`);
          continue;
        }
        add(leaf, component.qty * item.qty);
      }
    }
    else
      add(product, item.qty);
  }
  for (const { product, qty } of needs.values()) {
    if (product.stok === null)
      errors.push(`Stok ${product.nama} belum diketahui.`);
    else if (qty > product.stok)
      errors.push(`Stok ${product.nama} tidak cukup (butuh ${qty}, tersedia ${product.stok}).`);
  }
  return [...new Set(errors)];
}
export function buildTransactionRequest(cart: CartItem[], catalog: OrderProduct[], channel: SalesChannel, method: PaymentMethod, clientRef: string, note = ''): CreateTransactionRequest {
  const errors = validateCart(cart, catalog);
  if (errors.length)
    throw new Error(errors.join('\n'));
  if (note.trim().length > 500)
    throw new Error('Catatan maksimal 500 karakter.');
  return {
    client_ref: clientRef,
    total_confirm: calculateCartTotal(cart, catalog),
    channel,
    payment_method: method,
    items: cart.map(({ product_id, qty }) => ({ product_id, qty })),
    note: note.trim() || null
  };
}
export function newClientRef(): string {
  return crypto.randomUUID();
}
export function calculateChange(total: number, received: number): number | null {
  if (!Number.isFinite(total) || !Number.isFinite(received) || total < 0 || received < total)
    return null;
  return (Math.round(received * 100) - Math.round(total * 100)) / 100;
}
export function sortTransactions<T extends Transaction>(rows: T[]): T[] {
  return [...rows].sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at) || a.id.localeCompare(b.id));
}
