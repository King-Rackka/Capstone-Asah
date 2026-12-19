import { useState } from 'react';
import { X } from 'lucide-react';
import type { CancelReason, TransactionHistoryItem } from './types/orders.types';
import { formatRupiah, wibDate } from './orders.utils';
export default function VoidTransactionModal({ transaction, ojol, busy, error, activeBusinessDate, onClose, onSubmit }: {
  transaction: TransactionHistoryItem;
  ojol: boolean;
  busy: boolean;
  error: string;
  activeBusinessDate: string;
  onClose: () => void;
  onSubmit: (code: CancelReason, reason: string, platform: string) => void;
}) {
  const [code, setCode] = useState<CancelReason>('salah_input');
  const [reason, setReason] = useState('');
  const [platform, setPlatform] = useState('');
  const sessionClosed = wibDate(new Date(transaction.created_at)) !== activeBusinessDate;
  return <div
    className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
    role="dialog"
    aria-modal="true"
    aria-label="Batalkan transaksi"
  >
    <form
      onSubmit={e => {
        e.preventDefault(); if (!busy && !sessionClosed && reason.trim().length >= 5)
          onSubmit(ojol ? 'ojol_batal' : code, reason.trim(), platform.trim());
      }}
      className="max-h-[90dvh] w-full max-w-lg space-y-4 overflow-y-auto rounded-xl bg-white p-5"
    >
      <header className="flex justify-between">
        <h2 className="text-lg font-bold">
          {ojol ? 'Batalkan pesanan Ojol' : 'Batalkan transaksi'}
        </h2>
        <button
          type="button"
          disabled={busy}
          onClick={onClose}
          aria-label="Tutup"
        >
          <X size={20} />
        </button>
      </header>
      <p className="text-sm">#{transaction.id.slice(0, 8)} · {formatRupiah(Number(transaction.total))}</p>
      {sessionClosed
        ? <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">Sesi tanggal transaksi ini sudah ditutup — pembatalan hanya melalui laporan owner. Transaksi pada sesi tertutup tidak bisa diubah agar laporan harian tetap akurat.</p>
        : <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-900">Stok tidak dikembalikan setelah pembatalan. Kerugian dicatat sesuai alasan pembatalan. Pastikan transaksi yang dipilih benar.</p>}
      {
        ojol
          ? <label className="block text-sm">Platform (opsional)<input
            maxLength={50}
            value={platform}
            onChange={e => setPlatform(e.target.value)}
            className="mt-1 w-full rounded-lg border border-gray-200 p-3"
          /></label>
          : <label className="block text-sm">Kategori alasan<select
            value={code}
            onChange={e => setCode(e.target.value as CancelReason)}
            className="mt-1 w-full rounded-lg border border-gray-200 p-3"
          >
            <option value="salah_input">Salah input</option>
            <option value="pelanggan_batal">Pelanggan batal</option>
            <option value="stok_habis">Stok habis</option>
            <option value="lainnya">Lainnya</option>
          </select></label>
      }
      <label className="block text-sm">Alasan pembatalan<textarea
        required
        minLength={5}
        maxLength={500}
        value={reason}
        onChange={e => setReason(e.target.value)}
        className="mt-1 w-full rounded-lg border border-gray-200 p-3"
        rows={3}
      /></label>
      {error && <p
        role="alert"
        className="text-sm text-red-700"
      >
        {error}
      </p>}
      <div className="flex justify-end gap-2">
        <button
          type="button"
          disabled={busy}
          onClick={onClose}
          className="rounded-lg border px-4 py-2 text-sm"
        >Kembali</button>
        <button
          disabled={busy || sessionClosed || reason.trim().length < 5}
          title={sessionClosed ? 'Sesi tanggal transaksi sudah ditutup' : undefined}
          className="rounded-lg bg-brand px-4 py-2 text-sm text-white disabled:opacity-50"
        >
          {busy ? 'Memproses...' : 'Batalkan transaksi'}
        </button>
      </div>
    </form>
  </div>;
}
