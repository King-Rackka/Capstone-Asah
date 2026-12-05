import { useState } from 'react';
import { X } from 'lucide-react';
import { calculateChange, formatRupiah } from './orders.utils';
import type { PaymentMethod, Transaction } from './types/orders.types';
export default function PaymentModal({ method, total, transaction, busy, error, onClose, onCreate, onSettle }: {
  method: PaymentMethod;
  total: number;
  transaction: Transaction | null;
  busy: boolean;
  error: string;
  onClose: () => void;
  onCreate: () => void;
  onSettle: (result: 'paid' | 'failed', cash?: boolean) => void;
}) {
  const [received, setReceived] = useState('');
  const [verified, setVerified] = useState(false);
  const [cash, setCash] = useState(transaction?.payment_status === 'failed');
  const [missing, setMissing] = useState(false);
  const isCash = method === 'tunai' || cash;
  const change = received.trim() ? calculateChange(total, Number(received)) : null;
  const button = 'rounded-lg bg-brand px-4 py-3 text-sm font-semibold text-white disabled:opacity-50';
  return <div
    className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
    role="dialog"
    aria-modal="true"
    aria-label="Pembayaran"
  >
    <section className="max-h-[90dvh] w-full max-w-lg overflow-y-auto rounded-xl bg-white p-5 space-y-4">
      <header className="flex justify-between">
        <div>
          <p className="text-xs font-bold text-brand">PEMBAYARAN</p>
          <h2 className="text-lg font-bold">
            {isCash ? 'Pembayaran tunai' : 'Pembayaran QRIS'}
          </h2>
        </div>
        <button
          disabled={busy}
          onClick={onClose}
          aria-label="Tutup"
        >
          <X size={20} />
        </button>
      </header>
      <p className="text-3xl font-bold text-brand">
        {formatRupiah(total)}
      </p>
      {transaction && <p className="text-xs text-gray-500">Transaksi {transaction.id.slice(0, 8)}</p>}
      {
        isCash
          ? <>
            <label className="block text-sm">Uang diterima<input
              type="number"
              min="0"
              step="1"
              value={received}
              onChange={e => setReceived(e.target.value)}
              disabled={busy}
              className="mt-1 w-full rounded-lg border p-3"
            /></label>
            <p className="text-sm">Kembalian: <strong>
              {change === null ? '—' : formatRupiah(change)}
            </strong></p>
          </>
          : transaction
            ? <>
              <img
                src={`${import.meta.env.BASE_URL}qris-madani.png`}
                alt="QRIS resmi Madani"
                onError={() => setMissing(true)}
                className={`mx-auto max-h-56 max-w-full ${missing ? 'hidden' : ''}`}
              />
              {missing
                && <p className="rounded-lg bg-amber-50 p-3 text-sm">Aset QRIS belum tersedia. Gunakan QRIS resmi fisik milik toko.</p>}
              <p className="text-sm text-gray-600">Pelanggan memasukkan nominal sendiri. Periksa dana masuk di aplikasi merchant sebelum konfirmasi.</p>
              <label className="flex gap-2 text-sm"><input
                type="checkbox"
                checked={verified}
                onChange={e => setVerified(e.target.checked)}
                disabled={busy}
              /> Dana dengan nominal yang benar sudah diterima.</label>
            </>
            : <p className="text-sm text-gray-600">Buat transaksi QRIS terlebih dahulu. Stok akan berkurang saat transaksi dibuat, sebelum konfirmasi lunas.</p>
      }
      {error && <p
        role="alert"
        className="text-sm text-red-700"
      >
        {error}
      </p>}
      <div className="flex flex-wrap justify-end gap-2">
        <button
          disabled={busy}
          onClick={onClose}
          className="rounded-lg border px-4 py-2 text-sm"
        >Tutup</button>
        {transaction && !isCash
          && <>
            <button
              disabled={busy}
              onClick={() => onSettle('failed')}
              className="rounded-lg border px-3 py-2 text-sm"
            >Tandai gagal</button>
            <button
              disabled={busy}
              onClick={() => setCash(true)}
              className="rounded-lg border px-3 py-2 text-sm"
            >Ganti tunai</button>
          </>}
        <button
          className={button}
          disabled={busy || (isCash ? change === null : !!transaction && !verified)}
          onClick={() => transaction ? onSettle('paid', isCash) : onCreate()}
        >
          {busy
            ? 'Memproses...'
            : transaction ? 'Konfirmasi lunas' : isCash ? 'Terima pembayaran' : 'Buat transaksi QRIS'}
        </button>
      </div>
    </section>
  </div>;
}
