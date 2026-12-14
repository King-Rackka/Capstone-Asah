import { useState, useRef, useEffect } from 'react';
import axios from 'axios';
import { AlertTriangle, ArrowDown, ArrowUp, Check, ClipboardCheck, Copy, HelpCircle, LoaderCircle, RefreshCw, Search, X } from 'lucide-react';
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

type LocationFilter = 'all' | Location;

const storageKey = 'madani_opname_session';
const pageSize = 8;
const locationOrder: Location[] = ['freezer', 'etalase', 'gudang'];

const focusRing = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand';
const iconButton = `inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-lg text-gray-600 hover:bg-gray-100 ${focusRing}`;
const secondaryButton = `inline-flex min-h-11 items-center justify-center gap-2 whitespace-nowrap rounded-lg border border-gray-300 bg-white px-4 py-2 text-sm font-medium text-gray-800 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50 ${focusRing}`;
const primaryButton = `inline-flex min-h-11 items-center justify-center gap-2 whitespace-nowrap rounded-lg bg-brand px-4 py-2 text-sm font-semibold text-white hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50 ${focusRing}`;
const numberInput = `min-h-11 w-full rounded-lg border border-gray-300 bg-white px-3 text-base tabular-nums focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20 disabled:bg-gray-50 disabled:text-gray-500`;

const isCounted = (value: string) => value !== '' && Number.isSafeInteger(Number(value)) && Number(value) >= 0;

function DiffBadge({ value, system }: { value: string; system: number }) {
  const base = 'inline-flex items-center gap-1 whitespace-nowrap rounded-full px-2.5 py-1 text-xs font-medium';
  if (value === '') return <span className={`${base} bg-gray-100 text-gray-600`}>Belum dihitung</span>;
  const diff = Number(value) - system;
  if (diff === 0) return <span className={`${base} bg-green-50 text-green-800`}><Check size={14} aria-hidden="true" />Sesuai</span>;
  return diff > 0
    ? <span className={`${base} bg-amber-50 text-amber-900`}><ArrowUp size={14} aria-hidden="true" />Lebih {diff}</span>
    : <span className={`${base} bg-red-50 text-red-800`}><ArrowDown size={14} aria-hidden="true" />Kurang {-diff}</span>;
}

function HelpDialog({ onClose }: { onClose: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    ref.current?.showModal();
  }, []);

  return <dialog
    ref={ref}
    aria-labelledby="opname-help-title"
    onCancel={event => {
      event.preventDefault();
      onClose();
    }}
    onClick={event => {
      if (event.target === ref.current) onClose();
    }}
    className="fixed inset-0 m-auto max-h-[85dvh] w-[calc(100%-1.5rem)] max-w-md overflow-y-auto rounded-2xl bg-white p-0 shadow-xl backdrop:bg-black/50"
  >
    <div className="p-5">
      <div className="flex items-start justify-between gap-3">
        <h3 id="opname-help-title" className="text-lg font-bold text-gray-900">Apa itu hitung stok fisik?</h3>
        <button type="button" className={iconButton} onClick={onClose} aria-label="Tutup penjelasan"><X size={20} /></button>
      </div>
      <p className="mt-2 text-sm leading-6 text-gray-700">
        Biasa disebut <b>stock opname</b>: mencocokkan jumlah barang yang benar-benar ada dengan jumlah yang tercatat di aplikasi.
      </p>

      <h4 className="mt-4 text-sm font-semibold text-gray-900">Cara kerjanya</h4>
      <ol className="mt-2 space-y-2 text-sm text-gray-700">
        {[
          ['Mulai hitung', 'Aplikasi menampilkan jumlah di sistem untuk setiap produk dan lokasi.'],
          ['Isi jumlah fisik', 'Hitung barang di freezer, etalase, dan gudang, lalu isi hasilnya. Selisih muncul otomatis.'],
          ['Selesaikan hitung', 'Selisih diterapkan ke stok sistem dan tidak bisa dibatalkan.']
        ].map(([title, text], i) => <li key={title} className="flex gap-3">
          <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand text-xs font-semibold text-white" aria-hidden="true">{i + 1}</span>
          <span><b className="text-gray-900">{title}.</b> {text}</span>
        </li>)}
      </ol>

      <div className="mt-4 rounded-xl bg-gray-50 p-3 text-sm text-gray-700">
        <p className="font-semibold text-gray-900">Contoh</p>
        <p className="mt-1">Sayap di etalase tercatat <b>10</b>, hasil hitung <b>8</b>. Selisihnya <b>Kurang 2</b>. Setelah diselesaikan, stok sayap di etalase menjadi 8.</p>
      </div>

      <div className="mt-3 flex items-start gap-2 rounded-xl bg-amber-50 p-3 text-sm text-amber-900">
        <AlertTriangle className="mt-0.5 shrink-0" size={18} aria-hidden="true" />
        <p>Hitung sebelum toko buka atau setelah tutup agar stok tidak berubah di tengah penghitungan.</p>
      </div>

      <button type="button" className={`${primaryButton} mt-4 w-full`} onClick={onClose}>Mengerti</button>
    </div>
  </dialog>;
}

export default function StockOpnameModal({ products, onClose, onLocked }: {
  products: Product[];
  onClose: () => void;
  onLocked: () => void;
}) {
  const [savedSessionId, setSavedSessionId] = useState(() => localStorage.getItem(storageKey) ?? '');
  const [manualSessionId, setManualSessionId] = useState('');
  const [detail, setDetail] = useState<Detail | null>(null);
  const [values, setValues] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [page, setPage] = useState(1);
  const [confirm, setConfirm] = useState(false);
  const [showHelp, setShowHelp] = useState(false);
  const [showSessionInput, setShowSessionInput] = useState(false);
  const [copied, setCopied] = useState(false);
  const [pendingAction, setPendingAction] = useState<'close' | 'refresh' | null>(null);
  const [query, setQuery] = useState('');
  const [place, setPlace] = useState<LocationFilter>('all');
  const lock = useRef(false);
  const dialog = useRef<HTMLDialogElement>(null);
  const unsavedDialog = useRef<HTMLDialogElement>(null);
  const body = useRef<HTMLDivElement>(null);

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  useEffect(() => {
    if (pendingAction) unsavedDialog.current?.showModal();
  }, [pendingAction]);

  useEffect(() => {
    body.current?.scrollTo({ top: 0 });
  }, [page]);

  async function run(fn: () => Promise<void>) {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    setError('');
    try {
      await fn();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }

  function apply(d: Detail) {
    setDetail(d);
    setValues(d.items.map(item => item.physical_qty === null ? '' : String(item.physical_qty)));
    setPage(1);
    setConfirm(false);
    setCopied(false);
    if (d.sesi.status === 'locked') {
      localStorage.removeItem(storageKey);
      setSavedSessionId('');
    } else {
      localStorage.setItem(storageKey, d.sesi.id);
      setSavedSessionId(d.sesi.id);
    }
  }

  async function load(session: string) {
    try {
      const r = await api.get<{ data: Detail }>(`/opname/${session}`);
      apply(r.data.data);
    } catch (e) {
      if (axios.isAxiosError(e) && e.response?.status === 404 && session === savedSessionId) {
        localStorage.removeItem(storageKey);
        setSavedSessionId('');
        setError('Hitungan tersimpan tidak ditemukan. Mulai hitung baru atau masukkan ID sesi yang benar.');
        return;
      }
      throw e;
    }
  }

  async function copySessionId(sessionId: string) {
    try {
      await navigator.clipboard.writeText(sessionId);
      setCopied(true);
    } catch {
      setError('ID sesi belum bisa disalin. Silakan salin ID secara manual.');
    }
  }

  function productName(item: Item) {
    return products.find(product => product.id === item.product_id)?.nama ?? item.product_id;
  }

  function updatePhysicalQty(index: number, raw: string) {
    if (!/^\d{0,4}$/.test(raw)) return;
    setConfirm(false);
    setValues(current => current.map((value, i) => i === index ? (raw === '' ? '' : String(Number(raw))) : value));
  }

  const total = detail?.items.length ?? 0;
  const valid = !!detail && total > 0 && values.length === total
    && values.every(value => value.trim() !== '' && Number.isSafeInteger(Number(value)) && Number(value) >= 0 && Number(value) <= 9999);
  const hasCounted = !!detail && values.some(value => value.trim() !== '' && Number.isSafeInteger(Number(value)) && Number(value) >= 0 && Number(value) <= 9999);
  const dirty = !!detail && detail.items.some((item, index) => {
    const value = values[index] ?? '';
    return value !== (item.physical_qty === null ? '' : String(item.physical_qty));
  });
  const locked = detail?.sesi.status === 'locked';
  const entries = (detail?.items ?? []).map((item, index) => ({ item, index }));
  const counted = values.filter(isCounted).length;
  const differing = entries.filter(({ item, index }) => isCounted(values[index] ?? '') && Number(values[index]) !== item.system_qty).length;
  const places = locationOrder.filter(l => entries.some(({ item }) => item.location === l));
  const pending = (l: LocationFilter) => entries.filter(({ item, index }) => (l === 'all' || item.location === l) && (values[index] ?? '') === '').length;

  const q = query.trim().toLowerCase();
  const filtered = entries.filter(({ item }) =>
    (place === 'all' || item.location === place)
    && (!q || `${productName(item)} ${labels[item.location]}`.toLowerCase().includes(q)));
  const currentPage = Math.min(page, Math.max(1, Math.ceil(filtered.length / pageSize)));
  const visibleItems = filtered.slice((currentPage - 1) * pageSize, currentPage * pageSize);
  const percent = total ? Math.round(counted / total * 100) : 0;

  const payload = (partial = false) => detail!.items.flatMap((item, index) => {
    const value = values[index] ?? '';
    if (partial && value.trim() === '') return [];
    return [{ product_id: item.product_id, location: item.location, physical_qty: Number(value) }];
  });
  const closeSafely = () => {
    if (dirty) {
      setPendingAction('close');
      return;
    }
    onClose();
  };
  const refreshSafely = () => {
    if (dirty) {
      setPendingAction('refresh');
      return;
    }
    void run(() => load(detail!.sesi.id));
  };
  const cancelPendingAction = () => setPendingAction(null);
  const confirmPendingAction = () => {
    const action = pendingAction;
    setPendingAction(null);
    if (action === 'close') onClose();
    if (action === 'refresh' && detail) void run(() => load(detail.sesi.id));
  };

  return <>
    <dialog
      ref={dialog}
      aria-labelledby="opname-title"
      onCancel={event => {
        event.preventDefault();
        if (!busy) closeSafely();
      }}
      className="fixed inset-0 m-auto max-h-[92dvh] w-[calc(100%-1rem)] max-w-3xl flex-col overflow-hidden rounded-2xl bg-white p-0 shadow-xl backdrop:bg-black/40 open:flex sm:max-h-[88dvh] sm:w-[calc(100%-2rem)]"
    >
      <header className="shrink-0 border-b border-gray-100 px-4 py-3 sm:px-6 sm:py-4">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="flex items-center gap-1.5">
              <ClipboardCheck className="shrink-0 text-brand" size={22} aria-hidden="true" />
              <h2 id="opname-title" className="text-lg font-bold">Hitung Stok Fisik</h2>
              <button
                type="button"
                className={iconButton}
                aria-label="Apa itu hitung stok fisik?"
                aria-haspopup="dialog"
                onClick={() => setShowHelp(true)}
              >
                <HelpCircle size={19} aria-hidden="true" />
              </button>
            </div>
            <p className="mt-0.5 text-sm text-gray-600">Hitung barang yang tersedia, lalu bandingkan dengan catatan stok di sistem.</p>
          </div>
          <button type="button" className={iconButton} disabled={busy} onClick={closeSafely} aria-label="Tutup">
            <X size={20} />
          </button>
        </div>
      </header>

      <div ref={body} className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-4 py-4 sm:px-6">
        {error && <p role="alert" className="mb-3 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}

        {!detail
          ? <div className="space-y-3">
            <div className="flex items-start gap-2 rounded-xl bg-amber-50 p-3 text-sm text-amber-900">
              <AlertTriangle className="mt-0.5 shrink-0" size={18} aria-hidden="true" />
              <p>Hitung sebelum toko buka atau setelah tutup agar stok tidak berubah di tengah penghitungan.</p>
            </div>

            {savedSessionId ? <section className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-4 sm:p-5">
              <div className="flex items-start gap-3">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-white text-emerald-700">
                  <ClipboardCheck size={20} aria-hidden="true" />
                </span>
                <div className="min-w-0 flex-1">
                  <h3 className="font-semibold text-gray-900">Lanjutkan hitungan tersimpan</h3>
                  <p className="mt-1 text-sm leading-5 text-gray-600">Kami menemukan hitungan yang belum selesai di perangkat ini.</p>
                  <button
                    type="button"
                    disabled={busy}
                    className={`${primaryButton} mt-3 w-full sm:w-auto`}
                    onClick={() => void run(() => load(savedSessionId))}
                  >{busy ? 'Membuka hitungan…' : 'Lanjutkan hitungan'}</button>
                </div>
              </div>
            </section> : <section className="rounded-xl border border-gray-200 p-4 sm:p-5">
              <h3 className="font-semibold text-gray-900">Mulai hitung stok baru</h3>
              <p className="mt-1 text-sm leading-5 text-gray-600">Jumlah stok saat ini akan ditampilkan sebagai pembanding. Setelah mulai, hitung jumlah barang yang benar-benar tersedia.</p>
              <button
                type="button"
                disabled={busy}
                className={`${primaryButton} mt-3 w-full sm:w-auto`}
                onClick={() => void run(async () => {
                  const r = await api.post<{ data: { session_id: string } }>('/opname');
                  const session = r.data.data.session_id;
                  setSavedSessionId(session);
                  localStorage.setItem(storageKey, session);
                  await load(session);
                })}
              >{busy ? 'Menyiapkan hitungan…' : 'Mulai hitung'}</button>
            </section>}

            <section className="rounded-xl border border-gray-200 p-4">
              <button
                type="button"
                className={`flex min-h-10 w-full items-center justify-between gap-3 text-left font-medium text-gray-800 ${focusRing}`}
                aria-expanded={showSessionInput}
                aria-controls="opname-session-id-panel"
                onClick={() => setShowSessionInput(open => !open)}
              >
                <span>{showSessionInput ? 'Sembunyikan pilihan ID' : 'Lanjutkan dengan ID dari perangkat lain'}</span>
                <span aria-hidden="true" className="text-xl leading-none">{showSessionInput ? '−' : '+'}</span>
              </button>
              {showSessionInput && <div id="opname-session-id-panel" className="mt-3 space-y-3 border-t border-gray-100 pt-3">
                <p className="text-sm leading-5 text-gray-600">Gunakan pilihan ini hanya jika hitungan dimulai di perangkat lain.</p>
                <label className="block text-sm font-medium text-gray-800" htmlFor="opname-session-id">ID hitungan</label>
                <input
                  id="opname-session-id"
                  className={numberInput}
                  value={manualSessionId}
                  placeholder="Tempel ID sesi di sini"
                  disabled={busy}
                  onChange={event => setManualSessionId(event.target.value)}
                />
                <button
                  type="button"
                  disabled={busy || !manualSessionId.trim()}
                  className={`${secondaryButton} w-full sm:w-auto`}
                  onClick={() => void run(() => load(manualSessionId.trim()))}
                >Buka sesi</button>
              </div>}
            </section>
          </div>
          : <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-gray-50 p-3">
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <p className="text-sm font-medium text-gray-800">Sesi {locked ? 'selesai' : 'berjalan'}</p>
                  <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${locked ? 'bg-green-100 text-green-800' : 'bg-amber-100 text-amber-900'}`}>
                    {locked ? 'Selesai' : 'Draf'}
                  </span>
                </div>
                <p className="mt-0.5 truncate text-xs text-gray-500" title={detail.sesi.id}>ID sesi: {detail.sesi.id}</p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  className={`${secondaryButton} !min-h-10 !px-3`}
                  onClick={() => void copySessionId(detail.sesi.id)}
                  aria-label="Salin ID sesi"
                >
                  {copied ? <Check size={16} aria-hidden="true" /> : <Copy size={16} aria-hidden="true" />}
                  <span>{copied ? 'Tersalin' : 'Salin ID'}</span>
                </button>
                <button
                  type="button"
                  disabled={busy}
                  className={`${secondaryButton} !min-h-10 !px-3`}
                  onClick={refreshSafely}
                  aria-label="Perbarui data"
                >
                  <RefreshCw size={16} aria-hidden="true" />
                  <span className="hidden sm:inline">Perbarui</span>
                </button>
              </div>
            </div>

            <p className="text-sm text-gray-600">Masukkan jumlah barang yang benar-benar tersedia. Selisih dihitung otomatis.</p>

            <div className="space-y-2">
              <label className="flex items-center gap-2 rounded-lg border border-gray-300 px-3 focus-within:border-brand focus-within:ring-2 focus-within:ring-brand/20">
                <Search size={17} className="shrink-0 text-gray-400" aria-hidden="true" />
                <input
                  aria-label="Cari produk"
                  className="h-11 min-w-0 flex-1 bg-transparent text-sm outline-none"
                  placeholder="Cari produk…"
                  value={query}
                  onChange={event => {
                    setQuery(event.target.value);
                    setPage(1);
                  }}
                />
              </label>
              <div className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-1 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden" role="group" aria-label="Filter lokasi">
                {(['all', ...places] as LocationFilter[]).map(l => {
                  const active = place === l;
                  const left = pending(l);
                  return <button
                    key={l}
                    type="button"
                    aria-pressed={active}
                    onClick={() => {
                      setPlace(l);
                      setPage(1);
                    }}
                    className={`inline-flex min-h-10 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-lg border px-3 text-sm font-medium ${active ? 'border-brand bg-brand text-white' : 'border-gray-300 bg-white text-gray-700 hover:bg-gray-50'} ${focusRing}`}
                  >
                    {l === 'all' ? 'Semua' : labels[l]}
                    {left > 0
                      ? <span className={`rounded-full px-1.5 py-0.5 text-xs ${active ? 'bg-white/20' : 'bg-gray-100 text-gray-600'}`}>{left} belum</span>
                      : <Check size={14} aria-label="Semua sudah dihitung" />}
                  </button>;
                })}
              </div>
            </div>

            {!filtered.length && <p className="rounded-xl bg-gray-50 p-6 text-center text-sm text-gray-500">Tidak ada produk yang cocok.</p>}

            {!!filtered.length && <>
              <div className="hidden sm:block">
                <table className="w-full table-fixed text-left text-sm">
                  <colgroup>
                    <col />
                    <col className="w-24" />
                    <col className="w-32" />
                    <col className="w-40" />
                  </colgroup>
                  <thead className="bg-gray-100 text-xs text-gray-700">
                    <tr>
                      <th className="rounded-l-lg p-3 font-semibold">Produk dan lokasi</th>
                      <th className="p-3 text-right font-semibold">Di sistem</th>
                      <th className="p-3 font-semibold">Jumlah fisik</th>
                      <th className="rounded-r-lg p-3 font-semibold">Selisih</th>
                    </tr>
                  </thead>
                  <tbody>
                    {visibleItems.map(({ item, index }) => <tr key={`${item.product_id}-${item.location}`} className="border-b border-gray-100 align-middle">
                      <td className="p-3">
                        <span className="break-words font-medium text-gray-900">{productName(item)}</span>
                        <p className="text-xs text-gray-500">{labels[item.location]}</p>
                      </td>
                      <td className="p-3 text-right tabular-nums">{item.system_qty}</td>
                      <td className="p-3">
                        <input
                          aria-label={`Hasil hitung ${productName(item)} di ${labels[item.location]}`}
                          className={numberInput}
                          type="text"
                          inputMode="numeric"
                          maxLength={4}
                          disabled={busy || locked}
                          value={values[index] ?? ''}
                          onChange={event => updatePhysicalQty(index, event.target.value)}
                        />
                      </td>
                      <td className="p-3"><DiffBadge value={values[index] ?? ''} system={item.system_qty} /></td>
                    </tr>)}
                  </tbody>
                </table>
              </div>

              <div className="space-y-2 sm:hidden">
                {visibleItems.map(({ item, index }) => <article key={`${item.product_id}-${item.location}`} className="rounded-xl border border-gray-200 p-3">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <h3 className="break-words font-semibold text-gray-900">{productName(item)}</h3>
                      <p className="text-xs text-gray-500">{labels[item.location]} · di sistem <b className="text-gray-700">{item.system_qty}</b></p>
                    </div>
                    <DiffBadge value={values[index] ?? ''} system={item.system_qty} />
                  </div>
                  <label className="mt-2 flex items-center justify-between gap-3 text-sm text-gray-700">
                    <span>Jumlah fisik</span>
                    <input
                      aria-label={`Hasil hitung ${productName(item)} di ${labels[item.location]}`}
                      className={`${numberInput} !w-28`}
                      type="text"
                      inputMode="numeric"
                      maxLength={4}
                      disabled={busy || locked}
                      value={values[index] ?? ''}
                      onChange={event => updatePhysicalQty(index, event.target.value)}
                    />
                  </label>
                </article>)}
              </div>

              <Pagination page={currentPage} total={filtered.length} size={pageSize} onPage={setPage} />
            </>}
          </div>}
      </div>

      {detail && <footer className="shrink-0 border-t border-gray-100 bg-white px-4 py-3 sm:px-6">
        {locked
          ? <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <p className="rounded-lg bg-green-50 p-3 text-sm text-green-800">Hitung stok selesai. Selisih sudah diterapkan ke stok dan tidak bisa dibatalkan.</p>
            <button type="button" className={secondaryButton} onClick={onClose}>Tutup</button>
          </div>
          : <>
            {confirm && <div className="mb-3 flex items-start gap-2 rounded-lg bg-amber-50 p-3 text-sm text-amber-900">
              <AlertTriangle className="mt-0.5 shrink-0" size={18} aria-hidden="true" />
              <p>{differing === 0 ? 'Semua jumlah sesuai dengan sistem.' : `${differing} produk berselisih.`} Setelah diselesaikan, perbedaan diterapkan ke stok sistem dan tidak bisa dibatalkan.</p>
            </div>}
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div className="min-w-0 sm:w-64" aria-live="polite">
                {busy
                  ? <p role="status" className="flex items-center gap-2 text-sm text-gray-600">
                    <LoaderCircle size={18} className="animate-spin text-brand" aria-hidden="true" />
                    Menyimpan perubahan…
                  </p>
                  : <>
                    <p className="text-sm text-gray-700">Sudah dihitung: <b>{counted}</b> dari {total} produk</p>
                    <div
                      className="mt-1 h-1.5 overflow-hidden rounded-full bg-gray-200"
                      role="progressbar"
                      aria-label="Progres hitung stok"
                      aria-valuemin={0}
                      aria-valuemax={total}
                      aria-valuenow={counted}
                    >
                      <div className="h-full rounded-full bg-brand transition-[width]" style={{ width: `${percent}%` }} />
                    </div>
                  </>}
              </div>
              <div className="grid grid-cols-2 gap-2 sm:flex">
                <button
                  type="button"
                  disabled={busy || !hasCounted}
                  className={secondaryButton}
                  onClick={() => void run(async () => {
                    await api.put(`/opname/${detail.sesi.id}`, { items: payload(true) });
                    await load(detail.sesi.id);
                  })}
                >Simpan sementara</button>
                <button
                  type="button"
                  disabled={busy || !valid}
                  className={primaryButton}
                  onClick={() => {
                    if (!confirm) {
                      setConfirm(true);
                      return;
                    }
                    void run(async () => {
                      await api.put(`/opname/${detail.sesi.id}`, { items: payload() });
                      const r = await api.post<{ data: Detail }>(`/opname/${detail.sesi.id}/lock`);
                      apply(r.data.data);
                      onLocked();
                    });
                  }}
                >{confirm ? 'Konfirmasi selesai' : 'Selesaikan hitung'}</button>
              </div>
            </div>
            {!valid && <p className="mt-2 text-xs text-gray-500">Simpan sementara dapat menyimpan produk yang sudah dihitung. Isi semua produk untuk menyelesaikan hitungan.</p>}
          </>}
      </footer>}
    </dialog>
    {pendingAction && <dialog
      ref={unsavedDialog}
      aria-labelledby="opname-unsaved-title"
      aria-describedby="opname-unsaved-description"
      onCancel={event => {
        event.preventDefault();
        cancelPendingAction();
      }}
      className="fixed inset-0 z-50 m-auto w-[calc(100%-2rem)] max-w-md rounded-2xl bg-white p-0 shadow-2xl backdrop:bg-black/50"
    >
      <div className="p-5 sm:p-6">
        <div className="flex items-start gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-amber-50 text-amber-700">
            <AlertTriangle size={20} aria-hidden="true" />
          </span>
          <div>
            <h2 id="opname-unsaved-title" className="text-lg font-bold text-gray-900">Perubahan belum disimpan</h2>
            <p id="opname-unsaved-description" className="mt-2 text-sm leading-6 text-gray-600">
              {pendingAction === 'close'
                ? 'Tutup hitung stok dan buang perubahan jumlah fisik yang belum disimpan?'
                : 'Muat ulang data sesi dan buang perubahan jumlah fisik yang belum disimpan?'}
            </p>
          </div>
        </div>
        <div className="mt-6 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <button type="button" className={secondaryButton} onClick={cancelPendingAction} autoFocus>
            Lanjut mengedit
          </button>
          <button
            type="button"
            className={`${primaryButton} !bg-red-700 hover:!bg-red-800`}
            onClick={confirmPendingAction}
          >{pendingAction === 'close' ? 'Tutup dan buang' : 'Muat ulang dan buang'}</button>
        </div>
      </div>
    </dialog>}
    {showHelp && <HelpDialog onClose={() => setShowHelp(false)} />}
  </>;
}
