import { useState } from 'react';
import { X, AlertTriangle } from 'lucide-react';
import { formatRupiah } from './orders.utils';
import type { ClosingItem, CloseStoreRequest, TransactionHistoryItem } from './types/orders.types';
export default function StoreModal({ mode, closingItems, rows, date, busy, error, onClose, onSubmit, overdueDate, owner, onGoToInventory }: {
  overdueDate?: string;
  owner: boolean;
  onGoToInventory: () => void;
  mode: 'open' | 'reopen' | 'close';
  closingItems: ClosingItem[];
  rows: TransactionHistoryItem[];
  date: string;
  busy: boolean;
  error: string;
  onClose: () => void;
  onSubmit: (payload: CloseStoreRequest) => void;
}) {
  const [note, setNote] = useState('');
  const [qty, setQty] = useState<Record<string, string>>({});
  const [confirm, setConfirm] = useState(false);
  const products = closingItems.filter(p => p.qty > 0);
  const valid = products.every(p => qty[p.product_id] !== undefined && qty[p.product_id] !== '' && Number.isInteger(Number(qty[p.product_id]))
    && Number(qty[p.product_id]) >= 0
    && Number(qty[p.product_id]) <= 999
    && Number(qty[p.product_id]) === p.qty);
  const mismatch = products.some(p => qty[p.product_id] !== undefined && qty[p.product_id] !== '' && Number(qty[p.product_id]) !== p.qty);
  const draft = rows.filter(t => t.status === 'draft').length;
  const paid = rows.filter(t => t.status === 'confirmed');
  const title = mode === 'close' && overdueDate
    ? 'Selesaikan sesi sebelumnya'
    : mode === 'open' ? 'Buka toko' : mode === 'reopen' ? 'Buka ulang toko' : 'Tutup toko';
  const blocked = busy || (mode === 'reopen' && note.trim().length < 5) || (mode === 'close' && (!valid || !confirm || draft > 0));
  return <div
    role="dialog"
    aria-modal="true"
    aria-label={title}
    className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-3"
  >
    <section className="flex max-h-[92dvh] w-full max-w-xl flex-col overflow-hidden rounded-2xl bg-white shadow-xl">
      <header className="flex items-center justify-between border-b border-gray-100 p-4 sm:p-5">
        <div>
          <h2 className="text-lg font-bold">
            {title}
          </h2>
          <p className="text-xs text-gray-500">
            {date}
          </p>
        </div>
        <button
          type="button"
          aria-label="Tutup modal"
          disabled={busy}
          onClick={onClose}
          className="rounded-lg p-2 hover:bg-gray-100"
        >
          <X size={20} />
        </button>
      </header>
      <div className="min-h-0 space-y-4 overflow-y-auto p-4 sm:p-5">
        {mode === 'close'
          && <>
            <div className="grid grid-cols-2 gap-2">
              <div className="rounded-lg bg-gray-50 p-3">
                <p className="text-xs text-gray-500">Omzet tanggal bisnis</p>
                <p className="font-bold">
                  {formatRupiah(paid.reduce((n, t) => n + Number(t.total), 0))}
                </p>
              </div>
              <div className="rounded-lg bg-gray-50 p-3">
                <p className="text-xs text-gray-500">Transaksi selesai</p>
                <p className="font-bold">
                  {paid.length}
                </p>
              </div>
            </div>
            {
              draft > 0
                ? <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">Selesaikan {draft} transaksi draft sebelum menutup toko.</p>
                : <p className="text-sm text-green-700">Tidak ada transaksi draft pada daftar yang dimuat.</p>
            }
            <h3 className="font-semibold">Pemeriksaan stok etalase</h3>
            <p className="text-xs text-gray-500">Hitung stok fisik setiap jenis ayam. Isi 0 jika tidak ada. {owner ? 'Jika berbeda, lakukan koreksi stok terlebih dahulu.' : 'Jika berbeda, hubungi owner untuk koreksi stok.'}</p>
            {products.length === 0
              ? <p className="rounded-lg bg-green-50 p-3 text-sm text-green-800">Tidak ada stok ayam di etalase yang perlu dicatat.</p>
              : <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-gray-50 text-xs text-gray-600">
                    <tr>
                      <th className="p-2">Jenis ayam</th>
                      <th className="p-2 text-center">Sistem</th>
                      <th className="p-2">Fisik</th>
                      <th className="p-2 text-right">Selisih</th>
                    </tr>
                  </thead>
                  <tbody>
                    {products.map(p => {
                      const v = qty[p.product_id] ?? '';
                      const d = Number(v) - p.qty;
                      return <tr
                        key={p.product_id}
                        className="border-b border-gray-100"
                      >
                        <td className="break-words p-2">
                          {p.nama}
                          {!p.is_active && (
                            <span className="ml-2 rounded-full bg-gray-100 px-2 py-0.5 text-[10px] font-medium text-gray-600">
                              Nonaktif
                            </span>
                          )}
                        </td>
                        <td className="p-2 text-center">
                          {p.qty}
                        </td>
                        <td className="p-2">
                          <input
                            aria-label={`Stok fisik ${p.nama}`}
                            type="number"
                            min="0"
                            max="999"
                            step="1"
                            value={v}
                            onChange={e => {
                              setQty(old => ({ ...old, [p.product_id]: e.target.value }));
                              setConfirm(false);
                            }}
                            disabled={busy}
                            className="w-16 rounded-lg border border-gray-200 p-2 sm:w-24"
                          />
                        </td>
                        <td className={`p-2 text-right ${d === 0 ? 'text-green-700' : 'text-red-700'}`}>
                          {v === '' ? '—' : d > 0 ? `+${d}` : d}
                        </td>
                      </tr>;
                    })}
                  </tbody>
                </table>
              </div>}
            {mismatch && (
              <div role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-800">
                <div className="flex items-start gap-2">
                  <AlertTriangle size={18} className="shrink-0" />
                  <p>
                    {owner
                      ? 'Terdapat selisih stok fisik dengan sistem. Lakukan koreksi stok di Persediaan sebelum menutup toko.'
                      : 'Terdapat selisih stok. Hubungi owner untuk koreksi stok, lalu tutup modal dan muat ulang.'}
                  </p>
                </div>
                {owner && (
                  <div className="mt-3 flex justify-end">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={onGoToInventory}
                      className="rounded-lg bg-brand px-3 py-2 font-medium text-white disabled:opacity-50"
                    >
                      Ke Persediaan
                    </button>
                  </div>
                )}
              </div>
            )}
            <p className="rounded-lg bg-amber-50 p-3 text-xs text-amber-900">Sisa ayam yang layak diolah dialokasikan ke bahan perkedel. Hasil produksi dicatat oleh dapur melalui Persediaan. Ayam yang tidak layak harus ditangani melalui koreksi stok, bukan produksi.</p>
            <label className="flex gap-2 text-sm"><input
              type="checkbox"
              checked={confirm}
              disabled={busy}
              onChange={e => setConfirm(e.target.checked)}
            /> Stok fisik telah diperiksa dan sisa ayam layak dialokasikan.</label>
          </>}
        {mode === 'open' && (
          <p className="text-sm text-gray-600">Mulai operasional toko hari ini. Catatan boleh dikosongkan.</p>
        )}
        {mode === 'reopen' && (
          <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-900">
            Toko sudah pernah ditutup pada tanggal bisnis ini. Isi alasan untuk membuka kembali toko.
          </p>
        )}
        <label className="block text-sm font-medium">
          {mode === 'reopen' ? 'Alasan buka ulang (wajib, minimal 5 karakter)' : 'Catatan (opsional)'}
          <textarea
            rows={3}
            maxLength={500}
            required={mode === 'reopen'}
            minLength={mode === 'reopen' ? 5 : undefined}
            placeholder={mode === 'reopen' ? 'Contoh: Melanjutkan operasional sore hari' : 'Tambahkan catatan jika diperlukan...'}
            value={note}
            onChange={e => setNote(e.target.value)}
            className="mt-1 w-full rounded-lg border border-gray-200 p-3"
            disabled={busy}
          />
        </label>
        {error
          && <p
            role="alert"
            className="rounded-lg bg-red-50 p-3 text-sm text-red-700"
          >
            {error}
          </p>}
      </div>
      <footer className="flex justify-end gap-2 border-t border-gray-100 p-4">
        <button
          type="button"
          disabled={busy}
          onClick={onClose}
          className="rounded-lg border border-gray-200 px-4 py-2"
        >Batal</button>
        <button
          type="button"
          disabled={blocked}
          onClick={() => onSubmit({
            note: note.trim() || null,
            sisa_etalase: mode === 'close'
              ? products.filter(p => Number(qty[p.product_id]) > 0).map(p => ({ product_id: p.product_id, qty_sisa: Number(qty[p.product_id]) }))
              : [],
            hasil_perkedel: []
          })}
          className="rounded-lg bg-brand px-4 py-2 text-white disabled:opacity-50"
        >
          {busy ? 'Memproses...' : title}
        </button>
      </footer>
    </section>
  </div>;
}
