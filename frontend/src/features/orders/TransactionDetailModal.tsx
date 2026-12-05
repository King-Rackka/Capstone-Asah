import { X } from 'lucide-react';
import { formatRupiah, getOrderStatus, ORDER_STATUS_LABELS } from './orders.utils';
import type { TransactionHistoryItem } from './types/orders.types';
export default function TransactionDetailModal({ transaction: t, names, onClose }: {
  transaction: TransactionHistoryItem;
  names: Map<string, string>;
  onClose: () => void;
}) {
  return <div
    className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
    role="dialog"
    aria-modal="true"
    aria-label="Detail transaksi"
  >
    <section className="max-h-[90dvh] w-full max-w-lg space-y-4 overflow-y-auto rounded-xl bg-white p-5">
      <header className="flex justify-between">
        <div>
          <p className="text-xs font-bold text-brand">DAFTAR PESANAN</p>
          <h2 className="text-lg font-bold">Detail transaksi</h2>
        </div>
        <button
          onClick={onClose}
          aria-label="Tutup"
        >
          <X size={20} />
        </button>
      </header>
      <p className="break-all text-xs text-gray-500">ID: {t.id}</p>
      <p className="text-sm">{new Date(t.created_at).toLocaleString('id-ID', { timeZone: 'Asia/Jakarta' })} WIB</p>
      <div className="grid grid-cols-2 gap-3 text-sm">
        <div>Status: <strong>
          {ORDER_STATUS_LABELS[getOrderStatus(t)]}
        </strong></div>
        <div>Bayar: <strong>
          {t.payment_method === 'qr' ? 'QRIS' : 'Tunai'}
        </strong></div>
        <div>Channel: <strong>
          {t.channel}
        </strong></div>
      </div>
      <div className="divide-y divide-gray-100 rounded-lg border border-gray-200">
        {t.transaction_items.filter(i => !i.parent_item_id).map(i => <div
          key={i.id}
          className="flex justify-between gap-3 p-3 text-sm"
        >
          <div>
            {names.get(i.product_id) ?? i.product_id}
            <p className="text-xs text-gray-500">{i.qty} × {formatRupiah(Number(i.unit_price))}</p>
          </div>
          <strong>
            {formatRupiah(Number(i.subtotal))}
          </strong>
        </div>)}
      </div>
      <div className="flex justify-between font-bold">
        <span>Total</span>
        <span className="text-brand">
          {formatRupiah(Number(t.total))}
        </span>
      </div>
      {t.note && <p className="break-words text-sm">Catatan: {t.note}</p>}
      {t.cancel_reason && <p className="break-words text-sm">Alasan batal: {t.cancel_reason}</p>}
      {Number(t.loss_amount) > 0
        && <div className="rounded-lg bg-amber-50 p-3 text-sm">Kerugian: {formatRupiah(Number(t.loss_amount))}<br />Penanggung: {t.loss_bearer ?? '—'}<br />{t.loss_bearer === 'kasir' ? (t.loss_settled_at ? 'Sudah dilunasi' : 'Belum dilunasi') : ''}</div>}
      <button
        onClick={onClose}
        className="w-full rounded-lg bg-brand p-3 text-sm font-semibold text-white"
      >Tutup</button>
    </section>
  </div>;
}
