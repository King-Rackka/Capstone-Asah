import { CheckCircle2 } from 'lucide-react';
import type { Transaction } from './types/orders.types';
import { formatRupiah } from './orders.utils';
export default function PaymentSuccessModal({ transaction, onClose }: {
  transaction: Transaction;
  onClose: () => void;
}) {
  return <div
    role="dialog"
    aria-modal="true"
    aria-label="Pembayaran berhasil"
    className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
  >
    <section className="w-full max-w-sm space-y-4 rounded-xl bg-white p-6 text-center">
      <CheckCircle2
        className="mx-auto text-green-700"
        size={56}
      />
      <h2 className="text-2xl font-bold text-green-700">Lunas</h2>
      <p>Transaksi {transaction.id.slice(0, 8)} selesai</p>
      <p className="font-bold">
        {formatRupiah(Number(transaction.total))}
      </p>
      <p className="text-sm text-gray-500">Pembayaran tercatat. Data stok dimuat ulang.</p>
      <button
        onClick={onClose}
        className="w-full rounded-lg bg-brand p-3 font-semibold text-white"
      >Pesanan baru</button>
    </section>
  </div>;
}
