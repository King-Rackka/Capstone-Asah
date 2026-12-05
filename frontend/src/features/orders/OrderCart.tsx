import { Minus, Plus, ShoppingCart } from 'lucide-react';
import Select from '../../components/ui/Select';
import { formatRupiah, validateCart } from './orders.utils';
import type { CartItem, OrderProduct, PaymentMethod, SalesChannel } from './types/orders.types';
export default function OrderCart({ cart, catalog, total, note, channel, method, onNote, onChannel, onMethod, onQty, disabled, onCheckout }: {
  cart: CartItem[];
  catalog: OrderProduct[];
  total: number | null;
  note: string;
  channel: SalesChannel;
  method: PaymentMethod;
  onNote: (v: string) => void;
  onChannel: (v: SalesChannel) => void;
  onMethod: (v: PaymentMethod) => void;
  onQty: (id: string, delta: number) => void;
  disabled: boolean;
  onCheckout: () => void;
}) {
  const errors = cart.length ? validateCart(cart, catalog) : [];
  return <section className="space-y-4 rounded-xl border border-gray-200 bg-white p-4">
    <header className="flex items-center justify-between">
      <div>
        <p className="text-xs font-bold uppercase text-brand">Keranjang</p>
        <h2 className="font-bold">Pesanan saat ini</h2>
      </div>
      <span className="rounded-full bg-gray-100 px-2 py-1 text-xs">{cart.reduce((n, i) => n + i.qty, 0)} item</span>
    </header>
    {!cart.length
      && <div className="py-8 text-center text-gray-400">
        <ShoppingCart className="mx-auto mb-2" />
        <p className="text-sm">Keranjang masih kosong</p>
      </div>}
    {cart.map(i => {
      const p = catalog.find(p => p.id === i.product_id); return <div
        key={i.product_id}
        className="flex flex-wrap items-center gap-2 border-b border-gray-100 pb-3"
      >
        <div className="min-w-[90px] flex-1">
          <p className="text-sm font-semibold">
            {p?.nama ?? 'Menu tidak tersedia'}
          </p>
          <p className="text-xs text-gray-500">{p ? formatRupiah(p.harga) : '—'} / item</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            aria-label="Kurangi jumlah"
            onClick={() => onQty(i.product_id, -1)}
            className="rounded border p-1"
          >
            <Minus size={14} />
          </button>
          <span className="text-sm">
            {i.qty}
          </span>
          <button
            type="button"
            aria-label="Tambah jumlah"
            disabled={disabled
              || validateCart(cart.map(x => x.product_id === i.product_id ? { ...x, qty: x.qty + 1 } : x), catalog).length > 0}
            onClick={() => onQty(i.product_id, 1)}
            className="rounded border p-1 disabled:opacity-40"
          >
            <Plus size={14} />
          </button>
        </div>
        <span className="text-sm font-bold">
          {p ? formatRupiah(p.harga * i.qty) : '—'}
        </span>
      </div>;
    })}
    <label className="block text-xs text-gray-600">Catatan<textarea
      value={note}
      onChange={e => onNote(e.target.value)}
      maxLength={500}
      placeholder="Tambah catatan pesanan (opsional)"
      className="mt-1 w-full rounded-lg border border-gray-200 p-3 text-sm"
    /></label>
    <div>
      <p className="mb-1 text-xs text-gray-600">Channel penjualan</p>
      <Select
        label="Channel penjualan"
        value={channel}
        onChange={v => onChannel(v as SalesChannel)}
        options={[{ value: 'offline', label: 'Offline' }, { value: 'whatsapp', label: 'WhatsApp' }, { value: 'ojol', label: 'Ojol' }]}
      />
    </div>
    <div className="flex justify-between">
      <span className="text-sm text-gray-500">Total</span>
      <strong className="text-xl text-brand">
        {total === null ? '—' : formatRupiah(total)}
      </strong>
    </div>
    <div>
      <p className="mb-2 text-xs text-gray-600">Bayar</p>
      <div className="grid grid-cols-2 gap-2">
        {(['tunai', 'qr'] as const).map(m => <button
          key={m}
          type="button"
          aria-pressed={method === m}
          onClick={() => onMethod(m)}
          className={`rounded-lg border p-2 text-sm ${method === m ? 'border-brand bg-brand-soft font-semibold text-brand' : 'border-gray-200'}`}
        >
          {m === 'tunai' ? 'Tunai' : 'QRIS'}
        </button>)}
      </div>
    </div>
    {errors.map(e => <p
      key={e}
      className="text-xs text-red-700"
    >
      {e}
    </p>)}
    <button
      type="button"
      onClick={onCheckout}
      disabled={disabled || !cart.length || total === null || errors.length > 0}
      className="w-full rounded-lg bg-brand p-3 text-sm font-semibold text-white disabled:opacity-50"
    >Proses pesanan</button>
  </section>;
}
