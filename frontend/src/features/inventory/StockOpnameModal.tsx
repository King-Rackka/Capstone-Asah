import { useState, useRef, useEffect } from 'react';
import { ClipboardCheck, LoaderCircle, X, AlertTriangle } from 'lucide-react';
import api from '../../services/api';
import type { Product, Location } from './types/inventory.types';
import { labels } from './types/inventory.types';
import { errorMessage } from './services/inventory.service';
import Pagination from '../../components/ui/Pagination';
type Item = {
  product_id: string;
  location: Location;
  system_qty: number;
  physical_qty: number | null;
};
type Detail = {
  sesi: {
    id: string;
    status: string;
  };
  items: Item[];
  akurasi_per_kategori: Record<string, number | null>;
};
const storageKey = 'madani_opname_session';
export default function StockOpnameModal({ products, onClose, onLocked }: {
  products: Product[];
  onClose: () => void;
  onLocked: () => void;
}) {
  const [id, setId] = useState(() => localStorage.getItem(storageKey) ?? '');
  const [detail, setDetail] = useState<Detail | null>(null);
  const [values, setValues] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [page, setPage] = useState(1);
  const [confirm, setConfirm] = useState(false);
  const lock = useRef(false);
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    dialog.current?.showModal();
  }, []);
  async function run(fn: () => Promise<void>) {
    if (lock.current)
      return; lock.current = true; setBusy(true); setError(''); try {
        await fn();
      }
    catch (e) {
      setError(errorMessage(e));
    }
    finally {
      lock.current = false;
      setBusy(false);
    }
  }
  function apply(d: Detail) {
    setDetail(d); setValues(d.items.map(i => i.physical_qty === null ? '' : String(i.physical_qty))); setPage(1); if (d.sesi.status === 'locked')
      localStorage.removeItem(storageKey);
    else
      localStorage.setItem(storageKey, d.sesi.id);
  }
  async function load(session: string) {
    const r = await api.get<{
      data: Detail;
    }>(`/opname/${session}`); apply(r.data.data);
  }
  const valid = !!detail && detail.items.length > 0 && values.length === detail.items.length
    && values.every(v => v.trim() !== '' && Number.isSafeInteger(Number(v)) && Number(v) >= 0 && Number(v) <= 9999);
  const locked = detail?.sesi.status === 'locked';
  return <dialog
    ref={dialog}
    onCancel={e => {
      e.preventDefault(); if (!busy)
        onClose();
    }}
    className="fixed inset-0 m-auto max-h-[92dvh] w-[calc(100%-1.5rem)] max-w-3xl overflow-y-auto rounded-2xl bg-white p-4 sm:p-6 shadow-xl backdrop:bg-black/40"
  >
    <header className="sticky top-0 z-10 flex items-start justify-between bg-white border-b border-gray-100 pb-4">
      <div>
        <h2 className="flex items-center gap-2 text-lg font-bold"><ClipboardCheck className="text-brand" /> Stock Opname</h2>
        <p className="text-xs text-gray-500">Cocokkan stok fisik dengan saldo sistem.</p>
      </div>
      <button
        disabled={busy}
        onClick={onClose}
        aria-label="Tutup"
      >
        <X size={20} />
      </button>
    </header>
    <div className="my-4 flex gap-2 rounded-lg bg-amber-50 p-3 text-sm text-amber-800"><AlertTriangle
      className="shrink-0"
      size={18}
    /> Hanya sebelum buka atau setelah tutup toko. Menutup modal tidak membatalkan sesi draft.</div>
    {error
      && <p
        role="alert"
        className="my-3 rounded-lg bg-red-50 p-3 text-sm text-red-700"
      >
        {error}
      </p>}
    {
      !detail
        ? <div className="space-y-3">
          <button
            disabled={busy || !!id}
            className="rounded-lg bg-brand px-4 py-2 text-white disabled:opacity-50"
            onClick={() => void run(async () => {
              const r = await api.post<{
                data: {
                  session_id: string;
                };
              }>('/opname'); const session = r.data.data.session_id; setId(session); localStorage.setItem(storageKey, session); await load(session);
            })}
          >Mulai sesi baru</button>
          <label className="block text-sm">ID sesi untuk melanjutkan<input
            className="mt-1 w-full rounded-lg border border-gray-200 p-2"
            value={id}
            disabled={busy}
            onChange={e => setId(e.target.value)}
          /></label>
          <button
            disabled={busy || !id.trim()}
            className="rounded-lg border border-gray-200 px-4 py-2 text-sm disabled:opacity-50"
            onClick={() => void run(() => load(id.trim()))}
          >Buka sesi</button>
          <p className="text-xs text-gray-500">Simpan ID sesi. API belum menyediakan daftar atau pembatalan sesi draft.</p>
        </div>
        : <>
          <p className="mb-3 break-all text-xs text-gray-500">Sesi: {detail.sesi.id} · {detail.sesi.status}</p>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-100">
                <tr>
                  {['Produk / Lokasi', 'Sistem', 'Fisik', 'Selisih'].map(h => <th
                    key={h}
                    className="p-3"
                  >
                    {h}
                  </th>)}
                </tr>
              </thead>
              <tbody>
                {detail.items.slice((page - 1) * 5, page * 5).map((item, j) => {
                  const i = (page - 1) * 5 + j; return <tr
                    key={`${item.product_id}-${item.location}`}
                    className="border-b border-gray-100"
                  >
                    <td className="p-3">
                      {products.find(p => p.id === item.product_id)?.nama ?? item.product_id}
                      <p className="text-xs text-gray-500">
                        {labels[item.location]}
                      </p>
                    </td>
                    <td className="p-3">
                      {item.system_qty}
                    </td>
                    <td className="p-3">
                      <input
                        aria-label={`Jumlah fisik ${item.product_id} ${item.location}`}
                        className="w-20 rounded-lg border border-gray-200 p-2"
                        type="text"
                        inputMode="numeric"
                        maxLength={4}
                        disabled={busy || locked}
                        value={values[i]}
                        onChange={e => {
                          const raw = e.target.value;
                          if (!/^\d{0,4}$/.test(raw)) return;
                          setConfirm(false);
                          setValues(v => v.map((x, k) => k === i ? (raw === '' ? '' : String(Number(raw))) : x));
                        }}
                      />
                    </td>
                    <td className="p-3">
                      {values[i] === '' ? '—' : Number(values[i]) - item.system_qty}
                    </td>
                  </tr>;
                })}
              </tbody>
            </table>
          </div>
          <Pagination
            page={page}
            total={detail.items.length}
            size={5}
            onPage={setPage}
          />
          <p className="my-3 text-sm">Terisi: {values.filter(v => v !== '' && Number.isSafeInteger(Number(v)) && Number(v) >= 0).length} / {detail.items.length}</p>
          {
            locked
              ? <p className="rounded-lg bg-green-50 p-3 text-green-700">Hasil audit terkunci.</p>
              : <div className="sticky bottom-0 flex flex-wrap justify-end gap-2 border-t border-gray-100 bg-white py-3">
                {confirm
                  && <p className="w-full text-sm text-amber-700">Konfirmasi: penguncian akan menerapkan koreksi stok dan tidak dapat dibatalkan.</p>}
                <button
                  disabled={busy || !valid}
                  className="rounded-lg border border-gray-200 px-4 py-2 disabled:opacity-50"
                  onClick={() => void run(async () => {
                    await api.put(
                      `/opname/${detail.sesi.id}`,
                      { items: detail.items.map((i, j) => ({ product_id: i.product_id, location: i.location, physical_qty: Number(values[j]) })) }
                    );
                    await load(detail.sesi.id);
                  })}
                >Simpan draft</button>
                <button
                  disabled={busy || !valid}
                  className="rounded-lg bg-brand px-4 py-2 text-white disabled:opacity-50"
                  onClick={() => {
                    if (!confirm) {
                      setConfirm(true);
                      return;
                    } void run(async () => {
                      await api.put(
                        `/opname/${detail.sesi.id}`,
                        { items: detail.items.map((i, j) => ({ product_id: i.product_id, location: i.location, physical_qty: Number(values[j]) })) }
                      ); const r = await api.post<{
                        data: Detail;
                      }>(`/opname/${detail.sesi.id}/lock`); apply(r.data.data); onLocked();
                    });
                  }}
                >
                  {confirm ? 'Konfirmasi kunci' : 'Kunci hasil'}
                </button>
                <button
                  disabled={busy}
                  className="rounded-lg border px-3 py-2"
                  onClick={() => void run(() => load(detail.sesi.id))}
                >Muat ulang sesi</button>
              </div>
          }
        </>
    }
    {busy
      && <div
        role="status"
        className="mt-3 flex gap-2 text-sm text-gray-500"
      ><LoaderCircle
          size={18}
          className="animate-spin text-brand"
        /> Memproses...</div>}
  </dialog>;
}
