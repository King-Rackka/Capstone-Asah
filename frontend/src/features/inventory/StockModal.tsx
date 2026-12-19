import InventorySelect from '../../components/ui/Select';
import { useState, useEffect, useRef } from 'react';
import { X, LoaderCircle, Minus, Plus } from 'lucide-react';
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
// Keep the raw input editable, but reject non-integer or out-of-range values.
function boundedInput(value: string, max: number): string | undefined {
  if (value === '') return '';
  if (!/^\d+$/.test(value) || !Number.isSafeInteger(Number(value)) || Number(value) > max) return undefined;
  return String(Number(value));
}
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
  const [reason, setReason] = useState('');
  const [search, setSearch] = useState('');
  const [filterLocation, setFilterLocation] = useState('all');
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(5);
  const [edits, setEdits] = useState<Record<string, string>>({});
  const [confirm, setConfirm] = useState(false);
  const [source, setSource] = useState('cut');
  const [cut, setCut] = useState('');
  const [left, setLeft] = useState('');
  const key = (s: Stock) => `${s.product_id}:${s.location}`;
  const filtered = stock.filter(s => s.nama.toLowerCase().includes(search.trim().toLowerCase()) && (filterLocation === 'all' || s.location === filterLocation));
  const changed = stock.filter(s => edits[key(s)] !== undefined && (edits[key(s)] === '' || Number(edits[key(s)]) !== s.qty));
  const currentPage = Math.min(page, Math.max(1, Math.ceil(filtered.length / size)));
  const correctionValid = changed.length > 0 && changed.length <= 200 && reason.trim().length >= 5 && changed.every(s => {
    const v = Number(edits[key(s)]);
    return edits[key(s)] !== '' && Number.isSafeInteger(v) && v >= 0 && v <= 9999 && Math.abs(v - s.qty) <= 999;
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [uncertain, setUncertain] = useState(false);
  const lock = useRef(false);
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    dialog.current?.showModal();
  }, []);
  const [alloc, setAlloc] = useState<{
    since: string;
    alokasi_perkedel: number;
    sisa_ke_perkedel: number;
  } | null>(null);
  const [allocError, setAllocError] = useState(false);
  const [balanceAttempt, setBalanceAttempt] = useState(0);
  useEffect(
    () => {
      if (action !== 'production')
        return; const controller = new AbortController(); api.get<{
          data: {
            since: string;
            alokasi_perkedel: number;
            sisa_ke_perkedel: number;
          };
        }>(
          '/stock/production-balance',
          { signal: controller.signal }
        ).then(r => {
          if (!controller.signal.aborted)
            setAlloc(r.data.data);
        }).catch(() => {
          if (!controller.signal.aborted)
            setAllocError(true);
        }); return () => controller.abort();
    },
    [action, balanceAttempt]
  );
  const qtyMax = action === 'threshold' ? 9999 : action === 'in' && p?.kategori === 'potongan_ayam' ? 1998 : action === 'fry' ? Math.min(999, row('freezer')?.qty ?? 0) : 999;
  const n = Number(qty);
  const a = action === 'in' && p?.kategori === 'potongan_ayam' ? Number(allocation) : 0;
  const usedCut = source === 'left' ? 0 : Number(cut);
  const usedLeft = source === 'cut' ? 0 : Number(left);
  const productionValid = !!alloc && !!p && !!row('gudang') && Number.isInteger(n) && n >= 1 && n <= 999
    && Number.isInteger(usedCut) && Number.isInteger(usedLeft) && usedCut >= 0 && usedLeft >= 0
    && usedCut <= Math.min(999, alloc.alokasi_perkedel) && usedLeft <= Math.min(999, alloc.sisa_ke_perkedel) && usedCut + usedLeft <= 999
    && (source === 'left' || usedCut > 0) && (source === 'cut' || usedLeft > 0);
  const valid = !uncertain && (action === 'correction' ? correctionValid : action === 'production' ? productionValid : !!p
    && (action === 'threshold'
      ? !!current && (qty === '' || (Number.isInteger(n) && n >= 0 && n <= 9999))
      : qty !== '' && Number.isInteger(n) && n <= qtyMax
      && (action === 'fry'
          ? n >= 1 && n <= 999 && !!row('freezer') && !!row('etalase') && n <= row('freezer')!.qty
          : !!row(target) && n - a >= 1 && n - a <= 999 && Number.isInteger(a) && a >= 0 && a <= 999 && n <= 9999)));
  async function submit() {
    if (!valid || lock.current)
      return;
    if (action === 'correction' && !confirm) { setConfirm(true); return; }
    lock.current = true; setBusy(true); setError(''); try {
        let body: object;
        if (action === 'threshold')
          body = { items: [{ product_id: id, location, min_stock: qty === '' ? null : n }] };
        else if (action === 'correction')
          body = { items: changed.map(s => ({ product_id: s.product_id, location: s.location, expected_qty: s.qty, actual_qty: Number(edits[key(s)]) })), reason: reason.trim() };
        else if (action === 'production')
          body = { items: [{ product_id: id, qty: n }], used_cut: usedCut, used_left: usedLeft, note };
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
      after: (row(target)?.qty ?? 0) + n - a
    }];
  return <dialog
    ref={dialog}
    onCancel={e => {
      e.preventDefault(); if (!busy)
        onClose();
    }}
    className={`fixed inset-0 m-auto max-h-[92dvh] w-[calc(100%-1rem)] open:flex open:flex-col overflow-hidden rounded-2xl bg-white p-0 text-gray-900 shadow-xl backdrop:bg-black/50 ${action === 'correction' ? 'h-[92dvh] max-w-4xl' : action === 'production' ? 'h-[92dvh] max-w-2xl' : 'max-w-lg'}`}
  >
    <div className="flex shrink-0 items-center justify-between border-b border-gray-100 px-4 py-4 sm:px-6">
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
      className="flex min-h-0 flex-1 flex-col overflow-hidden"
      onSubmit={e => {
        e.preventDefault();
        void submit();
      }}
    >
      <div className="min-h-0 min-w-0 flex-1 overflow-y-auto overscroll-contain">
      <fieldset disabled={busy || uncertain} className="min-w-0 space-y-4 px-3 py-4 sm:px-6"
      >
        {action === 'correction' ? <>
          <p className="text-sm text-gray-500">Sesuaikan stok fisik. Hanya baris yang berubah akan disimpan.</p>
          <div className="grid grid-cols-3 gap-1.5 sm:gap-2">
            <div className="rounded-lg bg-gray-50 p-2 text-[10px] sm:p-3 sm:text-xs">Total data<p className="text-lg font-bold sm:text-xl">{stock.length}</p></div>
            <div className="rounded-lg bg-brand-soft p-2 text-[10px] sm:p-3 sm:text-xs">Dikoreksi<p className="text-lg font-bold sm:text-xl text-brand">{changed.length}</p></div>
            <div className="rounded-lg bg-gray-50 p-2 text-[10px] sm:p-3 sm:text-xs">Tidak berubah<p className="text-lg font-bold sm:text-xl">{stock.length - changed.length}</p></div>
          </div>
          <div className="grid gap-2 sm:grid-cols-[2fr_1fr]">
            <input className={field} aria-label="Cari produk" placeholder="Cari nama produk..." value={search} onChange={e => { setSearch(e.target.value); setPage(1); }} />
            <InventorySelect label="Lokasi" value={filterLocation} onChange={v => { setFilterLocation(v); setPage(1); }} options={[{value:'all',label:'Semua lokasi'}, ...Object.entries(labels).map(([value,label]) => ({value,label}))]} />
          </div>
          <div className="rounded-xl border border-gray-200">
            <div className="hidden grid-cols-[2fr_1fr_1fr_1fr] gap-3 bg-gray-50 p-3 text-xs font-semibold sm:grid"><span>Produk / Lokasi</span><span>Stok sistem</span><span>Stok aktual</span><span>Selisih</span></div>
            {filtered.slice((currentPage-1)*size,currentPage*size).map(s => {
              const value = edits[key(s)] ?? String(s.qty);
              const diff = Number(value) - s.qty;
              return <div key={key(s)} className="grid grid-cols-3 items-center gap-3 border-b border-gray-100 p-3 sm:grid-cols-[2fr_1fr_1fr_1fr]">
                <div className="col-span-3 sm:col-span-1"><p className="text-sm font-semibold">{s.nama}</p><p className="text-xs text-gray-500">{labels[s.location]}</p></div>
                <div><span className="block text-xs text-gray-500 sm:hidden">Sistem</span>{s.qty}</div>
                <label className="min-w-0"><span className="block text-xs text-gray-500 sm:hidden">Aktual</span><input aria-label={`Stok aktual ${s.nama} ${labels[s.location]}`} className={field} type="text" inputMode="numeric" maxLength={4} value={value} onChange={e => { const next = boundedInput(e.target.value, 9999); if (next !== undefined) { setEdits(old => ({...old,[key(s)]:next})); setConfirm(false); } }} /></label>
                <div className={diff < 0 ? 'text-red-700' : diff > 0 ? 'text-green-700' : 'text-gray-500'}><span className="block text-xs text-gray-500 sm:hidden">Selisih</span>{value === '' ? '—' : `${diff > 0 ? '+' : ''}${diff}`}{value !== '' && (Math.abs(diff) > 999 || Number(value) > 9999) && <p className="text-xs text-red-700">Maks. stok 9.999, selisih 999</p>}</div>
              </div>;
            })}
            {!filtered.length && <p className="p-5 text-center text-sm text-gray-500">Produk tidak ditemukan.</p>}
            <div className="flex flex-wrap items-center justify-between gap-2 p-3 text-xs">
              <span>{filtered.length ? (currentPage - 1) * size + 1 : 0}–{Math.min(currentPage * size, filtered.length)} dari {filtered.length}</span>
              <select aria-label="Jumlah per halaman" className="rounded-lg border border-gray-200 p-2" value={size} onChange={e => { setSize(Number(e.target.value)); setPage(1); }}>{[5,10,20].map(n => <option key={n} value={n}>{n} / halaman</option>)}</select>
              <div className="flex items-center gap-2"><button type="button" aria-label="Halaman sebelumnya" className="rounded-lg border border-gray-200 px-3 py-2 disabled:opacity-40" disabled={currentPage === 1} onClick={() => setPage(currentPage - 1)}>‹</button><span>{currentPage} / {Math.max(1, Math.ceil(filtered.length / size))}</span><button type="button" aria-label="Halaman berikutnya" className="rounded-lg border border-gray-200 px-3 py-2 disabled:opacity-40" disabled={currentPage * size >= filtered.length} onClick={() => setPage(currentPage + 1)}>›</button></div>
            </div>
          </div>
          <label className="block space-y-1 text-sm font-medium">Alasan koreksi *<textarea className={field} rows={2} maxLength={500} value={reason} onChange={e => { setReason(e.target.value); setConfirm(false); }} placeholder="Minimal 5 karakter" /></label>
          <p className="text-xs text-gray-500">Jumlah harus bulat dan tidak negatif. Maksimal selisih 999 per lokasi.</p>
          <button type="button" className="text-sm font-medium text-brand" onClick={() => { setEdits({}); setConfirm(false); }}>Reset perubahan</button>
          {confirm && <div className="space-y-2 rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm"><p className="font-semibold">Konfirmasi {changed.length} koreksi</p>{changed.map(s => <div key={key(s)} className="flex justify-between gap-2"><span>{s.nama} · {labels[s.location]}</span><span>{s.qty} → {edits[key(s)]}</span></div>)}<p>Alasan: {reason}</p></div>}
        </> : <>
        {action === 'production' && <div className="space-y-4 text-sm">
          <section className="space-y-2 rounded-xl bg-amber-50 p-3">
            <p className="font-semibold">Saldo bahan perkedel tersedia</p>
            <div className="grid grid-cols-2 gap-2">
              <div className="rounded-lg bg-white p-3"><p className="text-xs text-gray-500">Pemotongan ayam</p><p className="text-lg font-bold">{alloc?.alokasi_perkedel ?? '—'} <span className="text-xs font-normal">potong</span></p></div>
              <div className="rounded-lg bg-white p-3"><p className="text-xs text-gray-500">Sisa ayam goreng</p><p className="text-lg font-bold">{alloc?.sisa_ke_perkedel ?? '—'} <span className="text-xs font-normal">potong</span></p></div>
            </div>
            {!alloc && <div role="status" className="flex flex-wrap items-center justify-between gap-2 text-xs">{allocError ? 'Saldo gagal dimuat. Periksa koneksi lalu coba lagi.' : 'Memuat saldo…'}{allocError && <button type="button" className="rounded-lg border border-brand px-3 py-2 font-semibold text-brand" onClick={() => { setAllocError(false); setBalanceAttempt(v => v + 1); }}>Coba lagi</button>}</div>}
          </section>
          <div className="space-y-2">
            <p className="font-semibold">Sumber bahan *</p>
            <div className="grid gap-2 sm:grid-cols-3">
              {[{value:'cut',label:'Pemotongan ayam'},{value:'left',label:'Sisa ayam goreng'},{value:'mix',label:'Kombinasi keduanya'}].map(option => <label key={option.value} className={`flex cursor-pointer items-center gap-2 rounded-lg border p-3 ${source === option.value ? 'border-brand bg-brand-soft text-brand' : 'border-gray-200'}`}><input type="radio" name="material-source" className="accent-brand" checked={source === option.value} onChange={() => setSource(option.value)} />{option.label}</label>)}
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            {source !== 'left' && <label className="block space-y-1 font-medium">Bahan pemotongan (potong)<input className={field} type="text" inputMode="numeric" maxLength={3} value={cut} disabled={!alloc} onChange={e => { const next = boundedInput(e.target.value, Math.min(999, alloc?.alokasi_perkedel ?? 0)); if (next !== undefined) setCut(next); }} placeholder="0" /></label>}
            {source !== 'cut' && <label className="block space-y-1 font-medium">Bahan sisa ayam (potong)<input className={field} type="text" inputMode="numeric" maxLength={3} value={left} disabled={!alloc} onChange={e => { const next = boundedInput(e.target.value, Math.min(999, alloc?.sisa_ke_perkedel ?? 0)); if (next !== undefined) setLeft(next); }} placeholder="0" /></label>}
          </div>
          <div className="rounded-xl border border-gray-200 p-3 space-y-2">
            <p className="font-semibold">Ringkasan bahan</p>
            <div className="flex justify-between gap-2"><span>Total digunakan</span><strong>{usedCut + usedLeft} potong</strong></div>
            <div className="flex justify-between gap-2"><span>Sisa pemotongan</span><strong>{alloc ? alloc.alokasi_perkedel - usedCut : '—'}</strong></div>
            <div className="flex justify-between gap-2"><span>Sisa ayam goreng</span><strong>{alloc ? alloc.sisa_ke_perkedel - usedLeft : '—'}</strong></div>
            {alloc && (usedCut > alloc.alokasi_perkedel || usedLeft > alloc.sisa_ke_perkedel) && <p className="text-red-700">Jumlah bahan melebihi saldo tersedia.</p>}
          </div>
          <p className="text-xs text-gray-500">Gunakan hanya bahan layak konsumsi. Hasil produksi tidak memiliki rasio tetap. Maksimal total bahan 999 potong per produksi.</p>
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
        {action === 'threshold'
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
              type="text"
              inputMode="numeric"
              maxLength={String(qtyMax).length}
              value={qty}
              onChange={e => { const next = boundedInput(e.target.value, qtyMax); if (next !== undefined) setQty(next); }}
              placeholder={action === 'threshold' ? String(current?.min_stock ?? 'Belum diatur') : '0'}
            />
            <button
              type="button"
              className="shrink-0 rounded-lg border border-gray-200 px-3"
              disabled={n >= qtyMax}
              onClick={() => setQty(String(Math.min(qtyMax, n + 1)))}
            >
              <Plus size={17} />
            </button>
          </div>
          <span className="text-xs text-gray-500">
            {p?.unit} · Maks. {qtyMax.toLocaleString('id-ID')}
          </span>
        </label>
        {action === 'in' && p?.kategori === 'potongan_ayam'
          && <label className="block space-y-1.5 text-sm font-medium">Alokasi bahan perkedel (potong)<input
            className={field}
            type="text"
            inputMode="numeric"
            maxLength={3}
            value={allocation}
            onChange={e => { const next = boundedInput(e.target.value, 999); if (next !== undefined) setAllocation(next); }}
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
        {action !== 'threshold'
          && <label className="block space-y-1.5 text-sm font-medium">Catatan<textarea
            className={field}
            maxLength={500}
            rows={3}
            value={note}
            onChange={e => setNote(e.target.value)}
          /></label>}
        </>}
      </fieldset>
      </div>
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
              : action === 'correction' ? (confirm ? 'Konfirmasi & simpan' : `Simpan koreksi (${changed.length})`) : 'Simpan'
          }
        </button>
      </div>
    </form>
  </dialog>;
}
