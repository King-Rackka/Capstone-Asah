import { Plus } from 'lucide-react';
import Pagination from '../../components/ui/Pagination';
import { getMenuStatus } from '../menu/types/menu.types';
import { formatRupiah, validateCart } from './orders.utils';
import type { CartItem, OrderProduct } from './types/orders.types';
export default function ProductCatalog({ products, catalog, cart, page, size, onPage, onSize, onAdd, disabled, loading, failed }: {
  products: OrderProduct[];
  catalog: OrderProduct[];
  cart: CartItem[];
  page: number;
  size: number;
  onPage: (n: number) => void;
  onSize: (n: number) => void;
  onAdd: (id: string) => void;
  disabled: boolean;
  loading: boolean;
  failed: boolean;
}) {
  if (loading) return <p role="status" className="py-8 text-center text-sm text-gray-600">Memuat menu...</p>;
  if (failed) return <p className="py-8 text-center text-sm text-gray-600">Menu belum dapat ditampilkan. Gunakan tombol Muat ulang untuk mencoba lagi.</p>;
  const current = Math.min(page, Math.max(1, Math.ceil(products.length / size)));
  return <>
    <div className="grid gap-3 @min-[420px]:grid-cols-2 @min-[680px]:grid-cols-3">
      {products.slice((current - 1) * size, current * size).map(p => {
        const existing = cart.find(i => i.product_id === p.id);
        const next = existing
          ? cart.map(i => i.product_id === p.id ? { ...i, qty: i.qty + 1 } : i)
          : [...cart, { product_id: p.id, qty: 1 }];
        const errors = validateCart(next, catalog);
        const status = p.kategori === 'paket'
          ? (validateCart([{ product_id: p.id, qty: 1 }], catalog).length ? 'out_of_stock' : 'available')
          : getMenuStatus(p);
        const label = status === 'available'
          ? 'Tersedia'
          : status === 'low_stock' ? 'Menipis' : status === 'out_of_stock' ? 'Habis' : 'Tidak tersedia';
        return <article
          key={p.id}
          className="flex min-w-0 flex-col gap-2 rounded-xl border border-gray-200 bg-white p-3"
        >
          <div className="flex flex-wrap items-start justify-between gap-1">
            <h3 className="text-sm font-semibold">
              {p.nama}
            </h3>
            <span
              className={`rounded-full px-2 py-1 text-[10px] font-semibold ${status === 'available'
                ? 'bg-green-50 text-green-700'
                : status === 'low_stock' ? 'bg-amber-100 text-amber-800' : 'bg-red-50 text-red-700'}`}
            >
              {label}
            </span>
          </div>
          <p className="font-bold">
            {formatRupiah(p.harga)}
          </p>
          <p className="text-xs text-gray-500">
            {
              p.kategori === 'paket'
                ? (p.kapasitas === null ? 'Kapasitas mengikuti komponen' : `Bisa ${p.kapasitas} paket`)
                : p.track_stock ? `Stok ${p.lokasi}: ${p.stok ?? '—'}` : 'Tanpa pencatatan stok'
            }
          </p>
          <button
            type="button"
            title={errors.join('\n')}
            disabled={disabled || errors.length > 0}
            onClick={() => onAdd(p.id)}
            className="mt-auto flex items-center justify-center gap-1 rounded-lg bg-brand px-3 py-2 text-sm font-semibold text-white disabled:bg-gray-200 disabled:text-gray-500"
          ><Plus size={15} /> Tambah</button>
        </article>;
      })}
    </div>
    {!products.length && <p className="py-8 text-center text-sm text-gray-500">Menu tidak ditemukan.</p>}
    <Pagination
      page={current}
      total={products.length}
      size={size}
      onPage={onPage}
      onSize={onSize}
      sizeOptions={[6, 12, 24]}
    />
  </>;
}
