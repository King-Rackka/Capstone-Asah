import InventorySelect from '../../components/ui/Select';
import { useState, useEffect, useRef } from 'react';
import { X, LoaderCircle, Info, Minus, Plus } from 'lucide-react';
import type { Action, Product, Stock, Location } from './types/inventory.types';
import { labels } from './types/inventory.types';
import api from '../../services/api';
import { saveStock, errorMessage } from './services/inventory.service';
const titles = {
  in: 'Catat Stok Masuk',
  fry: 'Catat Penggorengan',
  production: 'Catat Produksi Perkedel',
  correction: 'Koreksi Stok',
  threshold: 'Minimum Stok'
};
const field = 'min-w-0 w-full rounded-lg border border-gray-200 bg-white px-3 py-2.5 text-sm outline-none focus:border-brand focus:ring-2 focus:ring-brand/10';
export default function StockModal({ action, products, stock, initialId, onClose, onSaved, onUncertain }: {
  action: Action;
  products: Product[];
  stock: Stock[];
  initialId?: string;
  onClose: () => void;
  onSaved: () => void;
  onUncertain: () => void;
}) {
  const options = products.filter(p => action === 'fry'
    ? p.kategori === 'potongan_ayam'
    : action === 'production' ? p.kategori === 'perkedel' : action === 'in' ? p.kategori !== 'perkedel' : true);
  const [id, setId] = useState(options.find(p => p.id === initialId)?.id ?? options[0]?.id ?? '');
  const p = options.find(p => p.id === id);
  const locations: Location[] = p?.kategori === 'potongan_ayam' ? ['freezer', 'etalase'] : ['gudang'];
  const [loc, setLoc] = useState<Location>(locations[0]);
  const location = locations.includes(loc) ? loc : locations[0];
  const row = (l: Location) => stock.find(s => s.product_id === id && s.location === l);
  const current = row(location);
  const target = action === 'in'
    ? (p?.kategori === 'potongan_ayam' ? 'freezer' : 'gudang')
    : action === 'production' ? 'gudang' : location;
  const [qty, setQty] = useState('');
  const [allocation, setAllocation] = useState('0');
  const [note, setNote] = useState('');
  const [reason, setReason] = useState('Salah catat');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [uncertain, setUncertain] = useState(false);
  const lock = useRef(false);
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    dialog.current?.showModal();
  }, []);
  const [alloc, setAlloc] = useState<{
    date: string;
    alokasi_perkedel: number;
    sisa_ke_perkedel: number;
  } | null>(null);
  const [allocError, setAllocError] = useState(false);
  useEffect(
    () => {
      if (action !== 'production')
        return; const controller = new AbortController(); api.get<{
          data: {
            date: string;
            alokasi_perkedel: number;
            sisa_ke_perkedel: number;
          };
        }>(
          '/stock/production-allocations',
          { signal: controller.signal }
        ).then(r => {
          if (!controller.signal.aborted)
            setAlloc(r.data.data);
        }).catch(() => {
          if (!controller.signal.aborted)
            setAllocError(true);
        }); return () => controller.abort();
    },
    [action]
  );
  const n = Number(qty);
  const a = action === 'in' && p?.kategori === 'potongan_ayam' ? Number(allocation) : 0;
  const delta = n - (current?.qty ?? 0);
  const why = [reason, note.trim()].filter(Boolean).join(': ');
  const valid = !!p && !uncertain
    && (action === 'threshold'
      ? !!current && (qty === '' || (Number.isInteger(n) && n >= 0 && n <= 9999))
      : qty !== '' && Number.isInteger(n)
      && (action === 'correction'
        ? !!current && n >= 0 && Math.abs(delta) >= 1 && Math.abs(delta) <= 999 && why.length <= 500
        : action === 'fry'
          ? n >= 1 && n <= 999 && !!row('freezer') && !!row('etalase') && n <= row('freezer')!.qty
          : !!row(target) && n - a >= 1 && n - a <= 999 && Number.isInteger(a) && a >= 0 && a <= 999 && n <= 9999));
  async function submit() {
    if (!valid || lock.current)
      return; lock.current = true; setBusy(true); setError(''); try {
        let body: object;
        if (action === 'threshold')
          body = { items: [{ product_id: id, location, min_stock: qty === '' ? null : n }] };
        else if (action === 'correction')
          body = {
            product_id: id,
            location,
            qty: Math.abs(delta),
            direction: delta > 0 ? 'tambah' : 'kurang',
            reason: why
          };
        else
          body = { items: [{ product_id: id, qty: n - a, ...(a > 0 ? { alokasi_perkedel: a, total_potong: n } : {}) }], note };
        await saveStock(action, body);
        onSaved();
      }
    catch (e) {
      setError(errorMessage(e));
      setUncertain(true);
      onUncertain();
    }
    finally {
      lock.current = false;
      setBusy(false);
    }
  }
  const previews = action === 'fry'
    ? [{ l: 'Freezer', before: row('freezer')?.qty, after: (row('freezer')?.qty ?? 0) - n }, { l: 'Etalase', before: row('etalase')?.qty, after: (row('etalase')?.qty ?? 0) + n }]
    : [{
      l: labels[target],
      before: row(target)?.qty,
      after: action === 'correction' ? n : (row(target)?.qty ?? 0) + n - a
    }];
  return <dialog
    ref={dialog}
    onCancel={e => {
      e.preventDefault(); if (!busy)
        onClose();
    }}
    className="fixed inset-0 m-auto max-h-[92dvh] w-[calc(100%-1.5rem)] max-w-lg overflow-hidden rounded-2xl bg-white p-0 text-gray-900 shadow-xl backdrop:bg-black/50"
  >
    <div className="flex items-center justify-between border-b border-gray-100 px-4 py-4 sm:px-6">
      <h2 className="text-lg font-bold">
        {titles[action]}
      </h2>
      <button
        type="button"
        aria-label="Tutup"
        disabled={busy}
        onClick={onClose}
      >
        <X size={20} />
      </button>
    </div>
    <form
      className="flex max-h-[calc(92dvh-65px)] flex-col"
      onSubmit={e => {
        e.preventDefault();
        void submit();
      }}
    >
      <fieldset
        disabled={busy || uncertain}
        className="min-h-0 flex-1 space-y-4 overflow-y-auto px-4 py-4 sm:px-6"
      >
        {action === 'production'
          && <div className="space-y-2 rounded-lg bg-amber-50 p-3 text-xs text-amber-900">
            <p className="font-semibold">Riwayat alokasi bahan {alloc?.date ?? 'hari ini'}</p>
            {
              alloc
                ? <div className="grid grid-cols-2 gap-2">
                  <div className="rounded-lg bg-white p-3">Pemotongan ayam<p className="text-lg font-bold">{alloc.alokasi_perkedel} potong</p></div>
                  <div className="rounded-lg bg-white p-3">Sisa etalase<p className="text-lg font-bold">{alloc.sisa_ke_perkedel} potong</p></div>
                </div>
                : <p>
                  {allocError ? 'Informasi alokasi gagal dimuat.' : 'Memuat alokasi...'}
                </p>
            }
            <p>Riwayat pencatatan, bukan saldo bahan yang belum diolah. Catat hanya hasil produksi aktual.</p>
          </div>}
        <div className="space-y-1.5 text-sm font-medium">Produk *<InventorySelect
          label="Produk"
          value={id}
          onChange={v => {
            setId(v);
            setQty('');
            setAllocation('0');
          }}
          options={options.map(x => ({ value: x.id, label: x.nama }))}
        /></div>
        {(action === 'threshold' || action === 'correction')
          && <div className="space-y-1.5 text-sm font-medium">Lokasi<InventorySelect
            label="Lokasi"
            value={location}
            onChange={v => {
              setLoc(v as Location);
              setQty('');
            }}
            options={locations.map(l => ({ value: l, label: labels[l] }))}
          /></div>}
        <label className="block space-y-1.5 text-sm font-medium">
          {
            action === 'threshold'
              ? 'Minimum stok (kosong = belum diatur)'
              : action === 'correction'
                ? 'Jumlah fisik sebenarnya'
                : action === 'production' ? 'Jumlah hasil produksi' : action === 'fry' ? 'Jumlah digoreng' : 'Jumlah diterima'
          }
          <div className="flex gap-2">
            <button
              type="button"
              className="shrink-0 rounded-lg border border-gray-200 px-3"
              onClick={() => setQty(String(Math.max(0, n - 1)))}
            >
              <Minus size={17} />
            </button>
            <input
              className={field}
              type="number"
              min="0"
              step="1"
              value={qty}
              onChange={e => setQty(e.target.value)}
              placeholder={action === 'threshold' ? String(current?.min_stock ?? 'Belum diatur') : '0'}
            />
            <button
              type="button"
              className="shrink-0 rounded-lg border border-gray-200 px-3"
              onClick={() => setQty(String(n + 1))}
            >
              <Plus size={17} />
            </button>
          </div>
          <span className="text-xs text-gray-500">
            {p?.unit}
          </span>
        </label>
        {action === 'in' && p?.kategori === 'potongan_ayam'
          && <label className="block space-y-1.5 text-sm font-medium">Alokasi bahan perkedel (potong)<input
            className={field}
            type="number"
            min="0"
            step="1"
            value={allocation}
            onChange={e => setAllocation(e.target.value)}
          /><span className="text-xs text-gray-500">Tidak langsung menambah stok perkedel jadi.</span></label>}
        {action !== 'threshold'
          && <div className="grid grid-cols-2 gap-2">
            {previews.map(v => <div
              key={v.l}
              className="rounded-lg bg-gray-100 p-3"
            >
              <p className="text-xs text-gray-500">
                {v.l}
              </p>
              <p className="font-semibold">{v.before ?? '—'} → <span className={v.after < (v.before ?? 0) ? 'text-red-700' : 'text-green-700'}>
                {valid ? v.after : '—'}
              </span></p>
            </div>)}
          </div>}
        {action === 'correction'
          && <div className="space-y-1.5 text-sm font-medium">Alasan koreksi *<InventorySelect
            label="Alasan koreksi"
            value={reason}
            onChange={setReason}
            options={['Salah catat', 'Rusak', 'Dikonsumsi', 'Lainnya'].map(r => ({ value: r, label: r }))}
          /></div>}
        {action !== 'threshold'
          && <label className="block space-y-1.5 text-sm font-medium">Catatan<textarea
            className={field}
            maxLength={action === 'correction' ? 480 : 500}
            rows={3}
            value={note}
            onChange={e => setNote(e.target.value)}
          /></label>}
      </fieldset>
      {error
        && <p
          role="alert"
          className="rounded-lg bg-red-50 p-3 text-sm text-red-800"
        >{error} Tutup modal dan periksa stok terbaru sebelum mengulang.</p>}
      <div className="flex shrink-0 justify-end gap-2 border-t border-gray-100 bg-white px-4 py-3 sm:px-6">
        <button
          type="button"
          disabled={busy}
          className="shrink-0 rounded-lg border border-gray-200 px-3 py-2"
          onClick={onClose}
        >Batal</button>
        <button
          disabled={!valid || busy}
          className="rounded-lg bg-[#A0251B] px-4 py-2 text-white disabled:opacity-50"
        >
          {
            busy
              ? <span className="inline-flex items-center gap-2"><LoaderCircle
                size={16}
                className="animate-spin"
              /> Menyimpan…</span>
              : 'Simpan'
          }
        </button>
      </div>
    </form>
  </dialog>;
}
