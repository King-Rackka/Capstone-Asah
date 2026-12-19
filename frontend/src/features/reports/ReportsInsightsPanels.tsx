import { useEffect, useMemo, useRef, useState } from 'react';
import type { KeyboardEvent, ReactNode } from 'react';
import {
  AlertCircle,
  Bot,
  CalendarDays,
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Clock3,
  MessageSquareText,
  Package,
  Star,
} from 'lucide-react';
import api from '../../services/api';
import ChatAnswer from '../chatbot/ChatAnswer';

type ApiResponse<T> = { success: true; data: T };
type Forecast = {
  forecast_date: string;
  product_id: string;
  nama: string | null;
  predicted_qty: number;
  model_version: string;
};
type Review = {
  id: string;
  isi: string;
  sentiment: 'positif' | 'negatif' | null;
  confidence: number | null;
  created_at: string;
  is_dummy?: boolean;
};
type ChatLog = {
  id: string;
  question: string;
  intent: string | null;
  confidence: number | null;
  answer: string | null;
  source: 'database' | 'rag' | 'fallback' | 'out_of_scope' | 'keluhan';
  latency_ms: number | null;
  created_at: string;
};

/* ---------- Gaya & helper (samakan dengan halaman Laporan) ---------- */
const PAGE_SIZE = 10;
const card = 'min-w-0 rounded-xl border border-gray-200 bg-white p-5 @min-[640px]:p-6';
const iconButton = 'inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-gray-200 bg-white text-gray-700 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50';
const focusRing = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand';
const fieldBox = 'flex min-h-10 w-full items-center gap-2 rounded-xl border border-gray-200 bg-white px-3.5 text-sm text-gray-800';

const number = (value: number, digits = 0) => new Intl.NumberFormat('id-ID', { maximumFractionDigits: digits }).format(value);
const wibToday = () => {
  const parts = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jakarta', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date());
  const part = (type: Intl.DateTimeFormatPartTypes) => parts.find((item) => item.type === type)?.value ?? '';
  return `${part('year')}-${part('month')}-${part('day')}`;
};
const shortDateLabel = (value: string) => new Date(`${value}T00:00:00+07:00`).toLocaleDateString('id-ID', { day: 'numeric', month: 'short', timeZone: 'Asia/Jakarta' });
const dateTimeLabel = (value: string) => new Date(value).toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Jakarta' });
const messages = {
  connection: 'Tidak dapat terhubung ke server. Periksa koneksi lalu coba lagi.',
  failed: 'Data gagal dimuat. Coba perbarui kembali.',
};

function requestError(error: unknown) {
  if (typeof error === 'object' && error !== null && 'response' in error) {
    const response = (error as { response?: { data?: { error?: { message?: string } } } }).response;
    return response?.data?.error?.message ?? messages.failed;
  }
  return messages.connection;
}

/* ---------- Komponen kecil bersama ---------- */
function PanelHeader({ title, description, icon, action }: { title: string; description: string; icon: ReactNode; action?: ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
      <div className="min-w-0 flex-1 basis-56">
        <div className="flex items-center gap-2 text-brand">{icon}<h2 className="font-semibold text-gray-900">{title}</h2></div>
        <p className="mt-1 text-xs leading-5 text-gray-500">{description}</p>
      </div>
      {action}
    </div>
  );
}

function Empty({ title, detail }: { title: string; detail: string }) {
  return (
    <div className="grid min-h-40 place-items-center rounded-lg bg-gray-50 px-4 py-8 text-center">
      <div>
        <p className="text-sm font-medium text-gray-700">{title}</p>
        <p className="mx-auto mt-1 max-w-sm text-xs leading-5 text-gray-500">{detail}</p>
      </div>
    </div>
  );
}

function PanelError({ text, onRetry }: { text: string; onRetry: () => void }) {
  return (
    <div role="alert" className="flex flex-col gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800 @min-[480px]:flex-row @min-[480px]:items-center @min-[480px]:justify-between">
      <span className="flex min-w-0 items-center gap-2"><AlertCircle size={17} className="shrink-0" />{text}</span>
      <button type="button" onClick={onRetry} className={`self-start rounded-lg border border-red-200 bg-white px-3 py-2 font-semibold hover:bg-red-100 ${focusRing}`}>Coba lagi</button>
    </div>
  );
}

function LoadingRows() {
  return (
    <div className="space-y-3" aria-label="Memuat data" aria-live="polite">
      {[0, 1, 2].map((key) => <div key={key} className="h-16 animate-pulse rounded-xl bg-gray-100" />)}
    </div>
  );
}

function Badge({ children, tone = 'amber' }: { children: ReactNode; tone?: 'amber' | 'brand' | 'gray' }) {
  const styles = {
    amber: 'bg-amber-100 text-amber-800',
    brand: 'bg-brand-soft text-brand',
    gray: 'bg-gray-100 text-gray-600',
  };
  return <span className={`inline-flex shrink-0 items-center rounded-full px-2.5 py-1 text-xs font-medium ${styles[tone]}`}>{children}</span>;
}

type Option = { value: string; label: string };

/** Dropdown custom: sama dengan dropdown di laporan stok (tombol bulat, daftar melayang, item aktif berwarna + centang). */
function Dropdown({ label, value, options, onChange, className = '', align = 'left' }: {
  label: string; value: string; options: Option[]; onChange: (value: string) => void; className?: string; align?: 'left' | 'right';
}) {
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const selected = options.find((option) => option.value === value) ?? options[0];

  useEffect(() => {
    if (!open) return;
    const close = (event: Event) => { if (!root.current?.contains(event.target as Node)) setOpen(false); };
    document.addEventListener('pointerdown', close);
    return () => document.removeEventListener('pointerdown', close);
  }, [open]);

  useEffect(() => {
    if (open) root.current?.querySelector<HTMLElement>('[aria-selected="true"]')?.focus();
  }, [open]);

  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === 'Escape' && open) {
      setOpen(false);
      root.current?.querySelector<HTMLElement>('button')?.focus();
      return;
    }
    if (event.key !== 'ArrowDown' && event.key !== 'ArrowUp') return;
    if (!open) { event.preventDefault(); setOpen(true); return; }
    event.preventDefault();
    const items = Array.from(root.current?.querySelectorAll<HTMLElement>('[role="option"]') ?? []);
    const index = items.indexOf(document.activeElement as HTMLElement);
    items[(index + (event.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length]?.focus();
  };

  return (
    <div ref={root} className={`relative ${className}`} onKeyDown={onKeyDown}>
      <button
        type="button"
        aria-label={label}
        aria-haspopup="listbox"
        aria-expanded={open}
        onClick={() => setOpen((state) => !state)}
        className={`${fieldBox} justify-between hover:bg-gray-50 ${focusRing}`}
      >
        <span className="truncate">{selected?.label}</span>
        <ChevronDown size={16} className={`shrink-0 text-gray-500 transition-transform ${open ? 'rotate-180' : ''}`} aria-hidden="true" />
      </button>
      {open && <div
        role="listbox"
        aria-label={label}
        className={`absolute z-30 mt-2 max-h-72 w-full min-w-48 overflow-y-auto rounded-xl border border-gray-200 bg-white p-1.5 shadow-lg ${align === 'right' ? 'right-0' : 'left-0'}`}
      >
        {options.map((option) => {
          const active = option.value === value;
          return <button
            key={option.value}
            type="button"
            role="option"
            aria-selected={active}
            onClick={() => { onChange(option.value); setOpen(false); root.current?.querySelector<HTMLElement>('button')?.focus(); }}
            className={`flex min-h-11 w-full items-center justify-between gap-3 rounded-lg px-3 text-left text-sm ${active ? 'bg-brand-soft font-semibold text-brand' : 'text-gray-700 hover:bg-gray-50'} ${focusRing}`}
          >
            <span className="truncate">{option.label}</span>
            {active && <Check size={16} className="shrink-0" aria-hidden="true" />}
          </button>;
        })}
      </div>}
    </div>
  );
}

function Pager({ page, total, onChange }: { page: number; total: number; onChange: (page: number) => void }) {
  const pageCount = Math.ceil(total / PAGE_SIZE);
  if (pageCount <= 1) return null;
  const from = page * PAGE_SIZE + 1;
  const to = Math.min((page + 1) * PAGE_SIZE, total);
  return (
    <div className="mt-5 flex items-center justify-between gap-3 border-t border-gray-100 pt-4">
      <p className="text-xs text-gray-500">{from}–{to} dari {number(total)}</p>
      <div className="flex items-center gap-2">
        <button type="button" aria-label="Halaman sebelumnya" disabled={page === 0} onClick={() => onChange(page - 1)} className={`${iconButton} ${focusRing}`}><ChevronLeft size={17} /></button>
        <span className="min-w-12 text-center text-xs tabular-nums text-gray-600">{page + 1}/{pageCount}</span>
        <button type="button" aria-label="Halaman berikutnya" disabled={page >= pageCount - 1} onClick={() => onChange(page + 1)} className={`${iconButton} ${focusRing}`}><ChevronRight size={17} /></button>
      </div>
    </div>
  );
}

/* ---------- Prediksi ---------- */
const fryingSchedule: Array<{ time: string; title: string; note?: string; highlight?: boolean }> = [
  { time: '07.30', title: 'Kloter pembukaan' },
  { time: '10.30–10.45', title: 'Kloter terbesar', note: 'Sekitar 28% dari total gorengan harian.', highlight: true },
  { time: '12.45', title: 'Persiapan jam makan siang' },
  { time: '16.15', title: 'Persiapan sore' },
  { time: '18.15', title: 'Persiapan jam makan malam', note: 'Kloter terakhir, lebih kecil pada Senin–Kamis.' },
];

export function ForecastPanel({ refreshKey }: { refreshKey: number }) {
  const [forecastDate, setForecastDate] = useState(wibToday);
  const [selectedModel, setSelectedModel] = useState('');
  const [rows, setRows] = useState<Forecast[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [retryKey, setRetryKey] = useState(0);
  const requestId = useRef(0);

  useEffect(() => {
    const id = ++requestId.current;
    // Request starts when the selected date or explicit refresh changes.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setLoading(true);
    setError('');
    void api.get<ApiResponse<{ tanggal: string; prediksi: Forecast[] }>>('/forecasts', { params: { date: forecastDate } })
      .then((response) => { if (id === requestId.current) setRows(response.data.data.prediksi ?? []); })
      .catch((reason: unknown) => { if (id === requestId.current) setError(requestError(reason)); })
      .finally(() => { if (id === requestId.current) setLoading(false); });
    return () => { requestId.current += 1; };
  }, [forecastDate, refreshKey, retryKey]);

  const modelVersions = useMemo(() => [...new Set(rows.map((row) => row.model_version))], [rows]);
  const activeModel = modelVersions.includes(selectedModel) ? selectedModel : modelVersions[0];
  const visibleRows = useMemo(
    () => rows.filter((row) => row.model_version === activeModel).sort((a, b) => Number(b.predicted_qty) - Number(a.predicted_qty)),
    [rows, activeModel],
  );
  const total = useMemo(() => visibleRows.reduce((sum, row) => sum + Number(row.predicted_qty), 0), [visibleRows]);
  const max = Math.max(...visibleRows.map((row) => Number(row.predicted_qty)), 1);
  // ridge-v1 dilatih dari data simulasi; model baru harus ditinjau sebelum label ini berubah.
  const isDemoModel = activeModel === 'ridge-v1';

  return (
    <div className="space-y-5">
      <section className={`${card} @container`}>
        <PanelHeader
          title="Prediksi kebutuhan stok"
          description="Perkiraan jumlah terjual per produk pada tanggal yang dipilih. Ini bukan saldo stok aktual."
          icon={<Package size={18} />}
          action={<div className="flex w-full flex-col gap-2 @min-[520px]:w-auto @min-[520px]:flex-row">
            <label className={`${fieldBox} @min-[520px]:w-auto`}>
              <CalendarDays size={16} className="shrink-0 text-gray-500" aria-hidden="true" />
              <input aria-label="Tanggal prediksi" type="date" value={forecastDate} onChange={(event) => event.target.value && setForecastDate(event.target.value)} className={`min-w-0 flex-1 bg-transparent text-sm ${focusRing}`} />
            </label>
            {modelVersions.length > 1 && <Dropdown
              label="Pilih versi model prediksi"
              value={activeModel}
              options={modelVersions.map((version) => ({ value: version, label: `Model ${version}` }))}
              onChange={setSelectedModel}
              align="right"
              className="@min-[520px]:w-44"
            />}
          </div>}
        />
        {isDemoModel && !loading && !error && visibleRows.length > 0 && <div className="mb-4"><Badge>Data simulasi</Badge></div>}
        {error ? <PanelError text={error} onRetry={() => setRetryKey((key) => key + 1)} /> : loading ? <LoadingRows /> : rows.length ? (
          <>
            <div className="mb-5 grid grid-cols-2 gap-3 @min-[560px]:grid-cols-3">
              <div className="rounded-xl bg-gray-50 p-4"><p className="text-xs text-gray-500">Tanggal</p><p className="mt-1 text-sm font-semibold text-gray-900">{shortDateLabel(forecastDate)}</p></div>
              <div className="rounded-xl bg-gray-50 p-4"><p className="text-xs text-gray-500">Produk</p><p className="mt-1 text-sm font-semibold text-gray-900">{number(visibleRows.length)} produk</p></div>
              <div className="col-span-2 rounded-xl bg-brand-soft p-4 @min-[560px]:col-span-1"><p className="text-xs text-gray-600">Total perkiraan</p><p className="mt-1 text-sm font-bold tabular-nums text-brand">{number(total, 1)} potong</p></div>
            </div>

            <div className="mb-3 flex items-center justify-between gap-3 text-xs font-medium text-gray-500">
              <span>Produk (terbanyak dulu)</span>
              <span>Perkiraan terjual (potong)</span>
            </div>
            <ol className="space-y-4">
              {visibleRows.map((row, index) => <li key={row.product_id} className="flex items-center gap-3">
                <span className={`grid h-8 w-8 shrink-0 place-items-center rounded-lg text-xs font-bold ${index === 0 ? 'bg-amber-100 text-amber-700' : 'bg-gray-100 text-gray-500'}`}>{index + 1}</span>
                <div className="min-w-0 flex-1">
                  <div className="flex items-baseline justify-between gap-3">
                    <span className="truncate text-sm font-medium text-gray-800">{row.nama ?? row.product_id}</span>
                    <span className="shrink-0 text-sm font-semibold tabular-nums text-gray-700">{number(Number(row.predicted_qty), 1)}</span>
                  </div>
                  <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-gray-100">
                    <div className="h-full rounded-full bg-brand" style={{ width: `${(Number(row.predicted_qty) / max) * 100}%` }} />
                  </div>
                </div>
              </li>)}
            </ol>

            <div className="mt-5 border-t border-gray-100 pt-4 text-xs leading-5 text-gray-500">
              <p>{isDemoModel ? 'Perkiraan ini berasal dari data simulasi. ' : ''}Cek saldo aktual di halaman Persediaan sebelum menyiapkan stok.</p>
            </div>
          </>
        ) : <Empty title="Belum ada prediksi untuk tanggal ini" detail="Coba pilih tanggal lain. Prediksi muncul setelah datanya tersedia." />}
      </section>

      <section className={`${card} @container`}>
        <PanelHeader
          title="Rekomendasi jadwal goreng"
          description="Saran waktu menggoreng berdasarkan pola penjualan simulasi. Bukan instruksi otomatis."
          icon={<Clock3 size={18} />}
          action={<Badge>Data simulasi</Badge>}
        />
        <ol className="ml-1.5 space-y-2 border-l-2 border-gray-100 pl-5">
          {fryingSchedule.map((item, index) => <li key={item.time} className={`relative rounded-xl px-3.5 py-3 ${item.highlight ? 'bg-brand-soft' : ''}`}>
            <span className={`absolute -left-[26px] top-4 h-2.5 w-2.5 rounded-full border-2 border-white ${item.highlight ? 'bg-brand' : 'bg-gray-300'}`} aria-hidden="true" />
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
              <span className={`text-sm font-semibold tabular-nums ${item.highlight ? 'text-brand' : 'text-gray-900'}`}>{item.time} WIB</span>
              <span className="text-xs text-gray-400">Kloter {index + 1}</span>
              {item.highlight && <Badge tone="brand">Terbesar</Badge>}
            </div>
            <p className="mt-1 text-sm font-medium text-gray-800">{item.title}</p>
            {item.note && <p className="mt-0.5 text-xs leading-5 text-gray-500">{item.note}</p>}
          </li>)}
        </ol>
        <p className="mt-4 text-xs leading-5 text-gray-500">Puncak penjualan simulasi ada di sekitar 11.00–12.30 dan 18.15–20.00 WIB. Sesuaikan dengan transaksi nyata sebelum dijadikan jadwal tetap.</p>
      </section>
    </div>
  );
}

/* ---------- Ulasan ---------- */
type SentimentFilter = 'all' | 'positif' | 'negatif' | 'pending';

export function ReviewsPanel({ from, to, refreshKey }: { from: string; to: string; refreshKey: number }) {
  const [rows, setRows] = useState<Review[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [retryKey, setRetryKey] = useState(0);
  const [filter, setFilter] = useState<SentimentFilter>('all');
  const [page, setPage] = useState(0);
  const requestId = useRef(0);

  useEffect(() => {
    const id = ++requestId.current;
    // Request starts when the reporting period or explicit refresh changes.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setLoading(true);
    setError('');
    void api.get<ApiResponse<{ dari: string; sampai: string; ulasan: Review[] }>>('/reviews', { params: { from, to } })
      .then((response) => { if (id === requestId.current) { setRows(response.data.data.ulasan ?? []); setPage(0); } })
      .catch((reason: unknown) => { if (id === requestId.current) setError(requestError(reason)); })
      .finally(() => { if (id === requestId.current) setLoading(false); });
    return () => { requestId.current += 1; };
  }, [from, to, refreshKey, retryKey]);

  const summary = useMemo(() => rows.reduce((result, row) => {
    if (row.sentiment === 'positif') result.positive += 1;
    else if (row.sentiment === 'negatif') result.negative += 1;
    else result.pending += 1;
    return result;
  }, { positive: 0, negative: 0, pending: 0 }), [rows]);
  const hasDummy = rows.some((row) => row.is_dummy);
  const analyzed = summary.positive + summary.negative;

  const filtered = useMemo(() => rows.filter((row) => (
    filter === 'all' ? true : filter === 'pending' ? row.sentiment === null : row.sentiment === filter
  )), [rows, filter]);
  const visible = filtered.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);

  const chips: { id: SentimentFilter; label: string; count: number }[] = [
    { id: 'all', label: 'Semua', count: rows.length },
    { id: 'positif', label: 'Positif', count: summary.positive },
    { id: 'negatif', label: 'Negatif', count: summary.negative },
    { id: 'pending', label: 'Belum dianalisis', count: summary.pending },
  ];

  return (
    <section className={`${card} @container`}>
      <PanelHeader
        title="Ulasan pelanggan"
        description={`Ulasan pada ${shortDateLabel(from)} – ${shortDateLabel(to)}. Sentimen dihitung otomatis oleh layanan AI.`}
        icon={<Star size={18} />}
        action={hasDummy ? <Badge>Data contoh</Badge> : undefined}
      />
      {error ? <PanelError text={error} onRetry={() => setRetryKey((key) => key + 1)} /> : loading ? <LoadingRows /> : rows.length ? (
        <>
          <div className="mb-5 grid grid-cols-3 gap-2.5 @min-[480px]:gap-3">
            <div className="min-w-0 rounded-xl bg-green-50 p-3.5"><p className="text-xs text-green-700">Positif</p><p className="mt-1.5 text-xl font-bold tabular-nums text-green-800">{number(summary.positive)}</p></div>
            <div className="min-w-0 rounded-xl bg-red-50 p-3.5"><p className="text-xs text-red-700">Negatif</p><p className="mt-1.5 text-xl font-bold tabular-nums text-red-800">{number(summary.negative)}</p></div>
            <div className="min-w-0 rounded-xl bg-gray-50 p-3.5"><p className="text-xs leading-4 text-gray-600">Belum dianalisis</p><p className="mt-1.5 text-xl font-bold tabular-nums text-gray-800">{number(summary.pending)}</p></div>
          </div>

          {analyzed > 0 && <div className="mb-5" aria-label={`${summary.positive} ulasan positif dan ${summary.negative} negatif`}>
            <div className="flex h-2 overflow-hidden rounded-full bg-gray-100">
              <div className="bg-green-500" style={{ width: `${(summary.positive / analyzed) * 100}%` }} />
              <div className="bg-red-500" style={{ width: `${(summary.negative / analyzed) * 100}%` }} />
            </div>
            <p className="mt-1.5 text-xs text-gray-500">{number((summary.positive / analyzed) * 100)}% positif dari {number(analyzed)} ulasan yang sudah dianalisis</p>
          </div>}

          {summary.pending > 0 && <p className="mb-5 rounded-lg bg-gray-50 px-3.5 py-3 text-xs leading-5 text-gray-600">Sebagian ulasan sudah tersimpan tetapi belum punya label sentimen. Hasilnya belum bisa disimpulkan.</p>}

          <div className="-mx-1 mb-4 overflow-x-auto px-1 py-0.5 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
            <div role="group" aria-label="Filter sentimen" className="flex w-max gap-1.5">
              {chips.map((chip) => <button
                key={chip.id}
                type="button"
                aria-pressed={filter === chip.id}
                onClick={() => { setFilter(chip.id); setPage(0); }}
                className={`inline-flex min-h-9 items-center gap-1.5 whitespace-nowrap rounded-lg border px-3 text-sm ${filter === chip.id ? 'border-transparent bg-brand-soft font-semibold text-brand' : 'border-gray-200 bg-white text-gray-600 hover:bg-gray-50'} ${focusRing}`}
              >{chip.label}<span className="text-xs tabular-nums opacity-70">{number(chip.count)}</span></button>)}
            </div>
          </div>

          {visible.length ? <ul className="space-y-3">
            {visible.map((row) => <li key={row.id} className="rounded-xl border border-gray-100 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${row.sentiment === 'positif' ? 'bg-green-100 text-green-800' : row.sentiment === 'negatif' ? 'bg-red-100 text-red-800' : 'bg-gray-100 text-gray-700'}`}>{row.sentiment ? `Sentimen ${row.sentiment}` : 'Belum dianalisis'}</span>
                <time className="text-xs text-gray-500" dateTime={row.created_at}>{dateTimeLabel(row.created_at)}</time>
              </div>
              <p className="mt-3 whitespace-pre-wrap break-words text-sm leading-6 text-gray-800">{row.isi}</p>
              {(typeof row.confidence === 'number' || row.is_dummy) && <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-gray-500">
                {typeof row.confidence === 'number' && <span>Keyakinan model {number(row.confidence * 100, 1)}%</span>}
                {row.is_dummy && <Badge>Data contoh</Badge>}
              </div>}
            </li>)}
          </ul> : <Empty title="Tidak ada ulasan untuk filter ini" detail="Pilih filter lain untuk melihat ulasan." />}
          <Pager page={page} total={filtered.length} onChange={setPage} />
        </>
      ) : <Empty title="Belum ada ulasan pada periode ini" detail="Ulasan akan muncul setelah dicatat oleh kasir atau owner." />}
    </section>
  );
}

/* ---------- Riwayat Asisten ---------- */
const sourceNames: Record<ChatLog['source'], string> = {
  database: 'Data toko',
  rag: 'SOP',
  fallback: 'Jawaban cadangan',
  out_of_scope: 'Di luar topik',
  keluhan: 'Keluhan',
};
const sourceOptions: Option[] = [
  { value: '', label: 'Semua sumber' },
  { value: 'database', label: 'Data toko' },
  { value: 'rag', label: 'SOP' },
  { value: 'fallback', label: 'Jawaban cadangan' },
  { value: 'out_of_scope', label: 'Di luar topik' },
  { value: 'keluhan', label: 'Keluhan' },
];
const intentNames: Record<string, string> = {
  cek_stok_potongan: 'Cek stok',
  cek_omzet: 'Cek omzet',
  tanya_sop: 'Tanya SOP',
  keluhan: 'Keluhan',
  out_of_scope: 'Di luar topik',
};
const LONG_ANSWER = 160;

export function AssistantHistoryPanel({ from, to, refreshKey }: { from: string; to: string; refreshKey: number }) {
  const [source, setSource] = useState('');
  const [rows, setRows] = useState<ChatLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [retryKey, setRetryKey] = useState(0);
  const [page, setPage] = useState(0);
  const [expanded, setExpanded] = useState<Set<string>>(() => new Set());
  const requestId = useRef(0);

  useEffect(() => {
    const id = ++requestId.current;
    // Request starts when the reporting period, filter, or refresh changes.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setLoading(true);
    setError('');
    void api.get<ApiResponse<{ dari: string; sampai: string; riwayat: ChatLog[] }>>('/chat-logs', { params: { from, to, ...(source ? { source } : {}) } })
      .then((response) => { if (id === requestId.current) { setRows(response.data.data.riwayat ?? []); setPage(0); setExpanded(new Set()); } })
      .catch((reason: unknown) => { if (id === requestId.current) setError(requestError(reason)); })
      .finally(() => { if (id === requestId.current) setLoading(false); });
    return () => { requestId.current += 1; };
  }, [from, to, source, refreshKey, retryKey]);

  const visible = rows.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);
  const toggle = (id: string) => setExpanded((current) => {
    const next = new Set(current);
    if (next.has(id)) next.delete(id); else next.add(id);
    return next;
  });

  return (
    <section className={`${card} @container`}>
      <PanelHeader
        title="Riwayat Asisten"
        description={`Pertanyaan dan jawaban chatbot pada ${shortDateLabel(from)} – ${shortDateLabel(to)}. Hanya dapat dilihat Owner.`}
        icon={<MessageSquareText size={18} />}
        action={<Dropdown label="Filter sumber jawaban" value={source} options={sourceOptions} onChange={(value) => { setSource(value); setPage(0); }} align="right" className="w-full @min-[520px]:w-48" />}
      />
      {error ? <PanelError text={error} onRetry={() => setRetryKey((key) => key + 1)} /> : loading ? <LoadingRows /> : rows.length ? (
        <>
          <ol className="space-y-3">
            {visible.map((row) => {
              const answer = row.answer ?? 'Jawaban tidak tersedia.';
              const isLong = answer.length > LONG_ANSWER;
              const open = expanded.has(row.id);
              return <li key={row.id} className="rounded-xl border border-gray-100 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Badge tone="brand">{sourceNames[row.source] ?? row.source}</Badge>
                  <time className="text-xs text-gray-500" dateTime={row.created_at}>{dateTimeLabel(row.created_at)}</time>
                </div>
                <div className="mt-3 grid gap-3 @min-[720px]:grid-cols-2">
                  <div className="min-w-0 rounded-lg bg-gray-50 p-3.5">
                    <p className="text-xs font-medium text-gray-500">Pertanyaan</p>
                    <p className="mt-1.5 whitespace-pre-wrap break-words text-sm leading-6 text-gray-800">{row.question}</p>
                  </div>
                  <div className="min-w-0 rounded-lg bg-gray-50 p-3.5">
                    <p className="text-xs font-medium text-gray-500">Jawaban</p>
                    <div className={`relative mt-1.5 ${isLong && !open ? 'max-h-24 overflow-hidden' : ''}`}>
                      <ChatAnswer text={answer} source={row.source} question={row.question} showLink={false} />
                      {isLong && !open && <div className="pointer-events-none absolute inset-x-0 bottom-0 h-8 bg-gradient-to-t from-gray-50 to-transparent" aria-hidden="true" />}
                    </div>
                    {isLong && <button
                      type="button"
                      aria-expanded={open}
                      onClick={() => toggle(row.id)}
                      className={`mt-1.5 inline-flex min-h-8 items-center gap-1 rounded-md text-xs font-medium text-brand hover:underline ${focusRing}`}
                    >{open ? 'Lebih sedikit' : 'Selengkapnya'}<ChevronDown size={14} className={open ? 'rotate-180' : ''} /></button>}
                    <p className="mt-2 border-t border-gray-200 pt-2 text-[11px] leading-5 text-gray-500">
                      Intent: {row.intent ? intentNames[row.intent] ?? row.intent : 'Belum tersedia'}
                      {' · '}Keyakinan: {typeof row.confidence === 'number' ? `${number(row.confidence * 100, 1)}%` : '—'}
                      {' · '}Waktu respons: {typeof row.latency_ms === 'number' ? `${number(row.latency_ms)} ms` : '—'}
                    </p>
                  </div>
                </div>
              </li>;
            })}
          </ol>
          <Pager page={page} total={rows.length} onChange={setPage} />
          <p className="mt-4 flex items-center gap-1.5 border-t border-gray-100 pt-4 text-xs text-gray-500"><Bot size={14} className="shrink-0" />Jawaban chatbot bukan pengganti pengecekan saldo di halaman Persediaan.</p>
        </>
      ) : <Empty title="Belum ada riwayat pada periode ini" detail="Pertanyaan dan jawaban akan muncul setelah chatbot digunakan." />}
    </section>
  );
}
