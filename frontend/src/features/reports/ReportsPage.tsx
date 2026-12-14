import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { KeyboardEvent, PointerEvent, ReactNode } from 'react';
import {
  Ban,
  BarChart3,
  Check,
  ChevronDown,
  Clock3,
  Download,
  MessageSquareText,
  Package,
  RefreshCw,
  ShoppingBag,
  Sparkles,
  Star,
  TrendingUp,
} from 'lucide-react';
import api from '../../services/api';

type ApiResponse<T> = { success: true; data: T };
type DailySales = { tanggal: string; jumlah_transaksi: number; total_omzet: number | string };
type TopItem = { product_id: string; nama: string | null; qty: number };
type HourlySales = { tanggal: string; jam: number; product_id: string; qty: number; omzet: number | string };
type HourlyFrying = { tanggal: string; jam: number; product_id: string; qty_goreng: number };
type DailyReport = { tanggal: string; penjualan: DailySales[]; item_terlaris: TopItem[]; kerugian: unknown[] };
type HourlyReport = { penjualan_per_jam: HourlySales[]; penggorengan_per_jam: HourlyFrying[] };
type CancelledTransaction = { transaction_id: string; total: number | string; reason_code: string | null; tanggal: string };
type DayRow = { date: string; amount: number; transactions: number };
type Range = { from: string; to: string; dates: string[] };

type TabId = 'sales' | 'products' | 'stock' | 'forecast' | 'reviews' | 'assistant';
const tabs: { id: TabId; label: string; icon: typeof BarChart3; ready: boolean; hint?: string }[] = [
  { id: 'sales', label: 'Penjualan', icon: TrendingUp, ready: true },
  { id: 'products', label: 'Produk', icon: ShoppingBag, ready: true },
  { id: 'stock', label: 'Stok', icon: Package, ready: false, hint: 'Ringkasan stok dan pergerakan stok per periode.' },
  { id: 'forecast', label: 'Prediksi', icon: Sparkles, ready: false, hint: 'Perkiraan kebutuhan stok harian dari model prediksi.' },
  { id: 'reviews', label: 'Ulasan', icon: Star, ready: false, hint: 'Rangkuman sentimen dan ulasan pelanggan.' },
  { id: 'assistant', label: 'Riwayat Asisten', icon: MessageSquareText, ready: false, hint: 'Riwayat pertanyaan yang diajukan ke Asisten Madani AI.' },
];

const card = 'min-w-0 rounded-xl border border-gray-200 bg-white p-4 sm:p-5';
const iconButton = 'inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-gray-200 bg-white text-gray-700 hover:bg-gray-50 disabled:opacity-50';
const focusRing = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand';

const money = (value: number) => new Intl.NumberFormat('id-ID', {
  style: 'currency', currency: 'IDR', maximumFractionDigits: 0,
}).format(value);
const moneyCompact = (value: number) => new Intl.NumberFormat('id-ID', {
  style: 'currency', currency: 'IDR', notation: 'compact', maximumFractionDigits: 1,
}).format(value);
const axisMoney = (value: number) => new Intl.NumberFormat('id-ID', { notation: 'compact', maximumFractionDigits: 1 }).format(value);
const number = (value: number) => new Intl.NumberFormat('id-ID').format(value);
const isoDate = (date: Date) => `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
const parseDate = (value: string) => new Date(`${value}T00:00:00`);
const shortDate = (value: string) => parseDate(value).toLocaleDateString('id-ID', { day: 'numeric', month: 'short' });
const longDate = (value: string) => parseDate(value).toLocaleDateString('id-ID', { weekday: 'long', day: 'numeric', month: 'long' });
const humanize = (code: string | null) => {
  const text = (code ?? 'Tanpa alasan').replaceAll('_', ' ').trim().toLowerCase();
  return text.charAt(0).toUpperCase() + text.slice(1);
};
const errorMessage = (error: unknown) => {
  if (typeof error === 'object' && error !== null && 'response' in error) {
    const response = (error as { response?: { data?: { error?: { message?: string } } } }).response;
    return response?.data?.error?.message ?? 'Data laporan gagal dimuat. Coba perbarui kembali.';
  }
  return 'Koneksi ke server gagal. Periksa jaringan lalu coba lagi.';
};

function rangeDates(days: number): Range {
  const end = new Date();
  const start = new Date(end);
  start.setDate(start.getDate() - (days - 1));
  return {
    from: isoDate(start),
    to: isoDate(end),
    dates: Array.from({ length: days }, (_, index) => {
      const date = new Date(start);
      date.setDate(start.getDate() + index);
      return isoDate(date);
    }),
  };
}

function useWidth<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const element = ref.current;
    if (!element) return;
    const observer = new ResizeObserver(([entry]) => setWidth(Math.floor(entry.contentRect.width)));
    observer.observe(element);
    setWidth(Math.floor(element.getBoundingClientRect().width));
    return () => observer.disconnect();
  }, []);
  return [ref, width] as const;
}

function CardHeader({ title, note, aside, icon }: { title: string; note?: string; aside?: ReactNode; icon?: ReactNode }) {
  return <div className="mb-4 flex items-start justify-between gap-3">
    <div className="min-w-0">
      <div className="flex items-center gap-2">{icon}<h2 className="font-semibold text-gray-900">{title}</h2></div>
      {note && <p className="mt-0.5 text-xs text-gray-500">{note}</p>}
    </div>
    {aside}
  </div>;
}

function EmptyState({ icon, title, text }: { icon: ReactNode; title: string; text?: string }) {
  return <div className="grid min-h-40 place-items-center rounded-lg bg-gray-50 px-4 py-8 text-center">
    <div>
      <span className="mx-auto grid h-10 w-10 place-items-center rounded-xl bg-white text-gray-400 shadow-sm">{icon}</span>
      <p className="mt-3 text-sm font-medium text-gray-700">{title}</p>
      {text && <p className="mx-auto mt-1 max-w-sm text-xs leading-5 text-gray-500">{text}</p>}
    </div>
  </div>;
}

type Tone = 'brand' | 'green' | 'amber' | 'gray';
const tones: Record<Tone, { tile: string; text: string }> = {
  brand: { tile: 'bg-brand-soft text-brand', text: 'text-brand' },
  green: { tile: 'bg-green-100 text-green-700', text: 'text-green-700' },
  amber: { tile: 'bg-amber-100 text-amber-600', text: 'text-amber-600' },
  gray: { tile: 'bg-gray-100 text-gray-600', text: 'text-gray-700' },
};

function MetricCard({ label, value, compact, note, icon: Icon, tone, loading, unavailable }: {
  label: string; value: string; compact?: string; note: string; icon: typeof BarChart3; tone: Tone; loading: boolean; unavailable: boolean;
}) {
  return <article className="min-w-0 rounded-xl border border-gray-200 bg-white p-4">
    <div className="flex items-center justify-between gap-2">
      <p className="text-xs text-gray-500">{label}</p>
      <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${tones[tone].tile}`}>
        <Icon size={19} strokeWidth={1.8} aria-hidden="true" />
      </span>
    </div>
    {loading
      ? <div className="mt-3 h-7 w-24 animate-pulse rounded bg-gray-100" />
      : <p className={`mt-2 whitespace-nowrap text-xl font-bold tabular-nums sm:text-2xl ${tones[tone].text}`}>
        {unavailable ? '—' : compact ? <><span className="sm:hidden">{compact}</span><span className="hidden sm:inline">{value}</span></> : value}
      </p>}
    <p className="mt-0.5 text-xs leading-4 text-gray-500">{note}</p>
  </article>;
}

function TrendChart({ rows }: { rows: DayRow[] }) {
  const [box, width] = useWidth<HTMLDivElement>();
  const [active, setActive] = useState<number | null>(null);
  const height = 240;
  const pad = { top: 14, right: 22, bottom: 30, left: 46 };
  const max = Math.max(...rows.map((row) => row.amount), 1);
  const best = rows.reduce((top, row, index) => (row.amount > rows[top].amount ? index : top), 0);
  const shown = Math.min(active ?? best, rows.length - 1);
  const plotW = Math.max(width - pad.left - pad.right, 1);
  const plotH = height - pad.top - pad.bottom;
  const x = (index: number) => pad.left + (rows.length < 2 ? plotW / 2 : (index * plotW) / (rows.length - 1));
  const y = (value: number) => pad.top + (1 - value / max) * plotH;
  const line = rows.map((row, index) => `${index ? 'L' : 'M'} ${x(index)} ${y(row.amount)}`).join(' ');
  const area = `${line} L ${x(rows.length - 1)} ${pad.top + plotH} L ${x(0)} ${pad.top + plotH} Z`;
  const maxLabels = Math.max(2, Math.floor(plotW / 72));
  const step = Math.ceil(rows.length / maxLabels);
  const showDots = rows.length <= 14;

  const pick = (event: PointerEvent<SVGSVGElement>) => {
    if (rows.length < 2) return setActive(0);
    const rect = event.currentTarget.getBoundingClientRect();
    const ratio = (event.clientX - rect.left - pad.left) / plotW;
    setActive(Math.min(rows.length - 1, Math.max(0, Math.round(ratio * (rows.length - 1)))));
  };

  const current = rows[shown];
  return <div>
    <div className="mb-3 flex flex-wrap items-center gap-x-3 gap-y-1 rounded-lg bg-gray-50 px-3 py-2 text-sm" aria-live="polite">
      <span className="font-medium text-gray-900">{longDate(current.date)}</span>
      <span className="font-bold tabular-nums text-brand">{money(current.amount)}</span>
      <span className="text-gray-500">{number(current.transactions)} transaksi</span>
      {shown === best && active === null && <span className="rounded-full bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-700">Omzet tertinggi</span>}
    </div>
    <div ref={box} className="w-full" style={{ height }}>
      {width > 0 && <svg
        width={width}
        height={height}
        role="img"
        aria-label="Grafik omzet harian. Rincian angka ada di tabel di bawah."
        className="touch-pan-y select-none"
        onPointerMove={pick}
        onPointerDown={pick}
        onPointerLeave={(event) => { if (event.pointerType === 'mouse') setActive(null); }}
      >
        <defs>
          <linearGradient id="salesFill" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stopColor="#A0251B" stopOpacity=".16" />
            <stop offset="100%" stopColor="#A0251B" stopOpacity=".01" />
          </linearGradient>
        </defs>
        {[0, 1, 2, 3].map((tick) => {
          const value = (max * (3 - tick)) / 3;
          const lineY = pad.top + (tick * plotH) / 3;
          return <g key={tick}>
            <line x1={pad.left} x2={width - pad.right} y1={lineY} y2={lineY} stroke="#e5e7eb" strokeDasharray={tick === 3 ? undefined : '3 5'} />
            <text x={pad.left - 8} y={lineY + 4} textAnchor="end" fill="#6b7280" fontSize="11">{value === 0 ? '0' : axisMoney(value)}</text>
          </g>;
        })}
        <path d={area} fill="url(#salesFill)" />
        <path d={line} fill="none" stroke="#A0251B" strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" />
        <line x1={x(shown)} x2={x(shown)} y1={pad.top} y2={pad.top + plotH} stroke="#A0251B" strokeOpacity=".25" />
        {rows.map((row, index) => (showDots || index === shown)
          && <circle key={row.date} cx={x(index)} cy={y(row.amount)} r={index === shown ? 5 : 3.5} fill={index === shown ? '#A0251B' : '#fff'} stroke="#A0251B" strokeWidth="2" />)}
        {rows.map((row, index) => (rows.length - 1 - index) % step === 0
          && <text key={row.date} x={x(index)} y={height - 9} textAnchor="middle" fill="#6b7280" fontSize="11">{shortDate(row.date)}</text>)}
      </svg>}
    </div>
    <p className="mt-1 text-xs text-gray-500">Arahkan kursor atau sentuh grafik untuk melihat omzet tiap hari.</p>
  </div>;
}

function HourlyChart({ sales, frying }: { sales: Map<number, number>; frying: Map<number, number> }) {
  const hours = Array.from({ length: 24 }, (_, hour) => hour);
  const [selected, setSelected] = useState<number | null>(null);
  const max = Math.max(...hours.map((hour) => Math.max(sales.get(hour) ?? 0, frying.get(hour) ?? 0)), 1);
  const peak = hours.reduce((top, hour) => ((sales.get(hour) ?? 0) > (sales.get(top) ?? 0) ? hour : top), 0);
  const shown = selected ?? peak;
  const hh = (hour: number) => `${String(hour).padStart(2, '0')}:00`;
  const bar = (value: number) => `${value ? Math.max((value / max) * 100, 4) : 0}%`;

  return <div>
    <div className="mb-3 flex flex-wrap items-center gap-x-4 gap-y-1 rounded-lg bg-gray-50 px-3 py-2 text-sm" aria-live="polite">
      <span className="font-medium text-gray-900">Jam {hh(shown)}{selected === null && <span className="ml-2 rounded-full bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-700">Paling ramai</span>}</span>
      <span className="inline-flex items-center gap-1.5 text-gray-600"><i className="h-2.5 w-2.5 rounded-sm bg-brand" />Jual <b className="tabular-nums text-gray-900">{number(sales.get(shown) ?? 0)}</b></span>
      <span className="inline-flex items-center gap-1.5 text-gray-600"><i className="h-2.5 w-2.5 rounded-sm bg-[#F9DB48]" />Goreng <b className="tabular-nums text-gray-900">{number(frying.get(shown) ?? 0)}</b></span>
      <span className="text-xs text-gray-500">potong</span>
    </div>
    <div className="flex h-44 items-end gap-0.5 border-b border-gray-200 sm:gap-1" role="group" aria-label="Penjualan dan penggorengan per jam">
      {hours.map((hour) => {
        const sale = sales.get(hour) ?? 0;
        const fry = frying.get(hour) ?? 0;
        return <button
          key={hour}
          type="button"
          aria-label={`Jam ${hh(hour)}: jual ${sale} potong, goreng ${fry} potong`}
          aria-pressed={shown === hour}
          onClick={() => setSelected(hour)}
          onMouseEnter={() => setSelected(hour)}
          onMouseLeave={() => setSelected(null)}
          onFocus={() => setSelected(hour)}
          onBlur={() => setSelected(null)}
          className={`flex h-full min-w-0 flex-1 items-end justify-center gap-px rounded-t-md ${shown === hour ? 'bg-gray-100' : 'hover:bg-gray-50'} ${focusRing}`}
        >
          <span className="w-[40%] rounded-t-sm bg-brand" style={{ height: bar(sale) }} />
          <span className="w-[40%] rounded-t-sm bg-[#F9DB48]" style={{ height: bar(fry) }} />
        </button>;
      })}
    </div>
    <div className="mt-1 flex gap-0.5 sm:gap-1" aria-hidden="true">
      {hours.map((hour) => <span key={hour} className="relative h-4 min-w-0 flex-1">
        {hour % 3 === 0 && <span className={`absolute left-1/2 -translate-x-1/2 text-[10px] text-gray-500 ${hour % 6 === 0 ? '' : 'hidden sm:block'}`}>{String(hour).padStart(2, '0')}</span>}
      </span>)}
    </div>
    <p className="mt-2 text-xs text-gray-500">Sentuh atau arahkan kursor ke batang untuk melihat angka per jam. Skala dalam jumlah potong.</p>
  </div>;
}

function ProductList({ items, limit }: { items: TopItem[]; limit?: number }) {
  const list = limit ? items.slice(0, limit) : items;
  const max = Math.max(...list.map((item) => Number(item.qty)), 1);
  return <ol className="space-y-3">
    {list.map((item, index) => <li key={item.product_id} className="flex items-center gap-3">
      <span className={`grid h-8 w-8 shrink-0 place-items-center rounded-lg text-xs font-bold ${index === 0 ? 'bg-amber-100 text-amber-700' : 'bg-gray-100 text-gray-500'}`}>{index + 1}</span>
      <div className="min-w-0 flex-1">
        <div className="flex items-baseline justify-between gap-3">
          <span className="truncate text-sm font-medium text-gray-800">{item.nama ?? 'Produk'}</span>
          <span className="shrink-0 text-sm font-semibold tabular-nums text-gray-700">{number(Number(item.qty))} <small className="font-normal text-gray-500">terjual</small></span>
        </div>
        <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-gray-100">
          <div className="h-full rounded-full bg-brand" style={{ width: `${(Number(item.qty) / max) * 100}%` }} />
        </div>
      </div>
    </li>)}
  </ol>;
}

function SkeletonCard({ height = 'h-56', className = '' }: { height?: string; className?: string }) {
  return <div className={`${card} ${className}`}>
    <div className="h-4 w-40 animate-pulse rounded bg-gray-100" />
    <div className="mt-2 h-3 w-56 max-w-full animate-pulse rounded bg-gray-100" />
    <div className={`mt-5 w-full animate-pulse rounded-lg bg-gray-100 ${height}`} />
  </div>;
}

export default function ReportsPage() {
  const [tab, setTab] = useState<TabId>('sales');
  const [days, setDays] = useState(7);
  const [range, setRange] = useState<Range>(() => rangeDates(7));
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null);
  const [showAllDays, setShowAllDays] = useState(false);
  const [showAllCancelled, setShowAllCancelled] = useState(false);
  const [dailyRows, setDailyRows] = useState<DailySales[]>([]);
  const [dailyItems, setDailyItems] = useState<TopItem[]>([]);
  const [hourlySales, setHourlySales] = useState<HourlySales[]>([]);
  const [hourlyFrying, setHourlyFrying] = useState<HourlyFrying[]>([]);
  const [cancelled, setCancelled] = useState<CancelledTransaction[]>([]);
  const requestId = useRef(0);

  const load = useCallback(async () => {
    const id = ++requestId.current;
    const next = rangeDates(days);
    setLoading(true);
    setError('');
    setRange(next);
    try {
      const [dailyResponses, hourlyResponse, cancelledResponse] = await Promise.all([
        Promise.all(next.dates.map((date) => api.get<ApiResponse<DailyReport>>('/reports/daily', { params: { date, include_dummy: false } }))),
        api.get<ApiResponse<HourlyReport>>('/reports/hourly', { params: { from: next.from, to: next.to, include_dummy: false } }),
        api.get<ApiResponse<{ pembatalan: CancelledTransaction[] }>>('/reports/cancellations', { params: { from: next.from, to: next.to, include_dummy: false } }),
      ]);
      if (id !== requestId.current) return;
      const reports = dailyResponses.map((response) => response.data.data);
      setDailyRows(reports.flatMap((report) => report.penjualan ?? []));
      setDailyItems(reports.at(-1)?.item_terlaris ?? []);
      setHourlySales(hourlyResponse.data.data.penjualan_per_jam ?? []);
      setHourlyFrying(hourlyResponse.data.data.penggorengan_per_jam ?? []);
      setCancelled(cancelledResponse.data.data.pembatalan ?? []);
      setUpdatedAt(new Date());
    } catch (requestError) {
      if (id !== requestId.current) return;
      setError(errorMessage(requestError));
    } finally {
      if (id === requestId.current) setLoading(false);
    }
  }, [days]);

  // Memuat data laporan memang mengubah status loading setelah render pertama.
  // eslint-disable-next-line react-hooks/set-state-in-effect
  useEffect(() => { void load(); }, [load]);

  const dailyChart = useMemo<DayRow[]>(() => {
    const byDate = new Map<string, DayRow>();
    for (const row of dailyRows) {
      const current = byDate.get(row.tanggal) ?? { date: row.tanggal, amount: 0, transactions: 0 };
      current.amount += Number(row.total_omzet);
      current.transactions += Number(row.jumlah_transaksi);
      byDate.set(row.tanggal, current);
    }
    return range.dates.map((date) => byDate.get(date) ?? { date, amount: 0, transactions: 0 });
  }, [dailyRows, range]);

  const totals = useMemo(() => dailyChart.reduce((result, row) => ({
    sales: result.sales + row.amount,
    transactions: result.transactions + row.transactions,
  }), { sales: 0, transactions: 0 }), [dailyChart]);
  const avgOrder = totals.transactions ? totals.sales / totals.transactions : 0;
  const bestDate = useMemo(() => {
    const top = dailyChart.reduce((best, row) => (row.amount > best.amount ? row : best), dailyChart[0] ?? { date: '', amount: 0, transactions: 0 });
    return top.amount > 0 ? top.date : '';
  }, [dailyChart]);

  const hourlySalesTotals = useMemo(() => {
    const map = new Map<number, number>();
    hourlySales.forEach((row) => map.set(Number(row.jam), (map.get(Number(row.jam)) ?? 0) + Number(row.qty)));
    return map;
  }, [hourlySales]);
  const hourlyFryingTotals = useMemo(() => {
    const map = new Map<number, number>();
    hourlyFrying.forEach((row) => map.set(Number(row.jam), (map.get(Number(row.jam)) ?? 0) + Number(row.qty_goreng)));
    return map;
  }, [hourlyFrying]);
  const totalItems = hourlySales.reduce((sum, row) => sum + Number(row.qty), 0);
  const labelRange = `${shortDate(range.from)} – ${shortDate(range.to)}`;
  const cancelledTotal = cancelled.reduce((sum, row) => sum + Number(row.total), 0);
  const dayRows = dailyChart.slice().reverse();
  const visibleDayRows = showAllDays ? dayRows : dayRows.slice(0, 7);
  const visibleCancelled = showAllCancelled ? cancelled : cancelled.slice(0, 5);
  const activeTab = tabs.find((item) => item.id === tab) ?? tabs[0];

  const exportCsv = () => {
    const rows = [['Tanggal', 'Transaksi', 'Omzet'], ...dailyChart.map((row) => [row.date, String(row.transactions), String(row.amount)])];
    const csv = rows.map((row) => row.map((cell) => `"${cell.replaceAll('"', '""')}"`).join(',')).join('\n');
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([`\uFEFF${csv}`], { type: 'text/csv;charset=utf-8' }));
    link.download = `laporan-penjualan-${range.from}-${range.to}.csv`;
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  };

  const onTabKey = (event: KeyboardEvent<HTMLButtonElement>, index: number) => {
    if (event.key !== 'ArrowRight' && event.key !== 'ArrowLeft') return;
    event.preventDefault();
    const next = (index + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length;
    setTab(tabs[next].id);
    document.getElementById(`report-tab-${tabs[next].id}`)?.focus();
  };

  const twoColumns = 'grid items-start gap-4 @min-[1100px]:grid-cols-[minmax(0,1fr)_360px]';

  return <section className="@container mx-auto w-full min-w-0 max-w-[1440px] space-y-4 text-gray-900">
    <header className="flex flex-wrap items-end justify-between gap-3">
      <div className="min-w-0">
        <h1 className="text-2xl font-bold">Laporan</h1>
        <p className="mt-1 text-sm text-gray-500">
          Pantau penjualan dan aktivitas operasional · {labelRange}
          {updatedAt && !loading && <span className="text-gray-400"> · diperbarui {updatedAt.toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit' })}</span>}
        </p>
      </div>
      <div className="flex w-full items-center gap-2 @min-[620px]:w-auto">
        <div role="group" aria-label="Periode laporan" className="flex flex-1 gap-1 rounded-xl border border-gray-200 bg-white p-1 text-sm @min-[620px]:flex-none">
          {[7, 30].map((value) => <button
            key={value}
            type="button"
            aria-pressed={days === value}
            onClick={() => { setDays(value); setShowAllDays(false); }}
            className={`flex-1 whitespace-nowrap rounded-lg px-4 py-1.5 ${days === value ? 'bg-brand-soft font-semibold text-brand' : 'text-gray-500 hover:text-gray-900'} ${focusRing}`}
          >{value} hari</button>)}
        </div>
        <button type="button" onClick={() => void load()} disabled={loading} aria-label="Perbarui laporan" title="Perbarui laporan" className={iconButton}>
          <RefreshCw size={17} className={loading ? 'animate-spin' : ''} />
        </button>
        <button
          type="button"
          onClick={exportCsv}
          disabled={loading || !!error || totals.transactions === 0}
          aria-label="Unduh CSV"
          className="inline-flex min-h-10 items-center justify-center gap-2 whitespace-nowrap rounded-lg bg-[#A0251B] px-3 text-sm font-semibold text-white disabled:opacity-50 sm:px-4"
        >
          <Download size={17} /><span className="hidden sm:inline">Unduh CSV</span>
        </button>
      </div>
    </header>

    <div className="grid grid-cols-2 gap-3 @min-[850px]:grid-cols-4">
      <MetricCard label="Omzet" value={money(totals.sales)} compact={moneyCompact(totals.sales)} note={`${days} hari terakhir`} icon={BarChart3} tone="brand" loading={loading} unavailable={!!error} />
      <MetricCard label="Transaksi" value={number(totals.transactions)} note="Transaksi terkonfirmasi" icon={ShoppingBag} tone="green" loading={loading} unavailable={!!error} />
      <MetricCard label="Rata-rata per transaksi" value={money(avgOrder)} compact={moneyCompact(avgOrder)} note="Omzet ÷ transaksi" icon={TrendingUp} tone="amber" loading={loading} unavailable={!!error} />
      <MetricCard label="Pesanan dibatalkan" value={number(cancelled.length)} note="Tidak masuk omzet" icon={Ban} tone="gray" loading={loading} unavailable={!!error} />
    </div>

    <div className="-mx-1 overflow-x-auto px-1 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
      <div role="tablist" aria-label="Jenis laporan" className="flex w-max min-w-full gap-1 rounded-xl border border-gray-200 bg-white p-1 text-sm @min-[900px]:w-fit @min-[900px]:min-w-0">
        {tabs.map(({ id, label, icon: Icon, ready }, index) => <button
          key={id}
          id={`report-tab-${id}`}
          type="button"
          role="tab"
          aria-selected={tab === id}
          aria-controls="report-panel"
          tabIndex={tab === id ? 0 : -1}
          onClick={() => setTab(id)}
          onKeyDown={(event) => onTabKey(event, index)}
          className={`relative inline-flex min-h-9 items-center gap-2 whitespace-nowrap rounded-lg px-3 sm:px-4 ${tab === id ? 'bg-brand-soft font-semibold text-brand' : 'text-gray-500 hover:text-gray-900'} ${focusRing}`}
        >
          <Icon size={16} aria-hidden="true" />
          <span>{label}</span>
          {!ready && <>
            <span className="hidden rounded-full bg-gray-100 px-1.5 py-0.5 text-[10px] font-medium text-gray-500 @min-[900px]:inline">Segera</span>
            <span className="h-1.5 w-1.5 rounded-full bg-gray-300 @min-[900px]:hidden" aria-hidden="true" /><span className="sr-only @min-[900px]:hidden">(segera)</span>
          </>}
        </button>)}
      </div>
    </div>

    <div id="report-panel" role="tabpanel" aria-labelledby={`report-tab-${tab}`} aria-busy={loading} className="space-y-4">
      {!activeTab.ready && <section className={card}>
        <EmptyState
          icon={<activeTab.icon size={20} />}
          title={`Laporan ${activeTab.label.toLowerCase()} sedang disiapkan`}
          text={`${activeTab.hint} Bagian ini akan muncul setelah datanya tersedia, supaya angka yang tampil tidak menyesatkan.`}
        />
      </section>}

      {activeTab.ready && error && <div role="alert" className="flex flex-col gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800 sm:flex-row sm:items-center sm:justify-between">
        <p>{error}</p>
        <button type="button" onClick={() => void load()} className="self-start rounded-lg border border-red-200 bg-white px-3 py-2 font-semibold hover:bg-red-100">Coba lagi</button>
      </div>}

      {activeTab.ready && loading && !error && <>
        <SkeletonCard height="h-72" />
        <div className={twoColumns}><SkeletonCard /><SkeletonCard /></div>
      </>}

      {!loading && !error && tab === 'sales' && <>
        <section className={card}>
          <CardHeader
            title="Tren omzet harian"
            note="Omzet dari transaksi yang sudah dikonfirmasi."
            aside={<span className="hidden shrink-0 items-center gap-1.5 rounded-full bg-brand-soft px-2.5 py-1 text-xs font-medium text-brand sm:inline-flex"><span className="h-2 w-2 rounded-full bg-brand" />{labelRange}</span>}
          />
          {totals.sales > 0
            ? <TrendChart rows={dailyChart} />
            : <EmptyState icon={<TrendingUp size={20} />} title="Belum ada transaksi terkonfirmasi" text="Grafik akan muncul setelah ada penjualan pada periode ini." />}
        </section>

        <div className={twoColumns}>
          <section className={card}>
            <CardHeader icon={<Clock3 size={18} className="text-brand" />} title="Aktivitas per jam" note="Penjualan dan penggorengan pada periode yang sama." />
            {(hourlySales.length || hourlyFrying.length)
              ? <HourlyChart sales={hourlySalesTotals} frying={hourlyFryingTotals} />
              : <EmptyState icon={<Clock3 size={20} />} title="Belum ada data per jam" />}
          </section>
          <section className={card}>
            <CardHeader title="Produk terlaris" note={`Pada ${shortDate(range.to)}`} icon={<ShoppingBag size={18} className="text-brand" />} />
            {dailyItems.length
              ? <ProductList items={dailyItems} limit={5} />
              : <EmptyState icon={<ShoppingBag size={20} />} title="Belum ada produk terjual" text="Belum ada penjualan pada tanggal ini." />}
            <p className="mt-4 border-t border-gray-100 pt-3 text-xs text-gray-500">Total item terjual selama periode: <strong className="text-gray-700">{number(totalItems)}</strong></p>
          </section>
        </div>

        <div className={twoColumns}>
          <section className={`${card} !p-0 overflow-hidden`}>
            <div className="p-4 pb-3 sm:p-5 sm:pb-3">
              <CardHeader title="Rincian per hari" note="Transaksi terkonfirmasi dan omzet tiap hari." aside={<span className="shrink-0 text-xs text-gray-500">{labelRange}</span>} />
            </div>
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-100 text-xs text-gray-600">
                <tr>
                  <th className="px-4 py-2.5 font-medium sm:px-5">Tanggal</th>
                  <th className="px-3 py-2.5 text-right font-medium">Transaksi</th>
                  <th className="hidden px-3 py-2.5 text-right font-medium sm:table-cell">Rata-rata</th>
                  <th className="px-4 py-2.5 text-right font-medium sm:px-5">Omzet</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {visibleDayRows.map((row) => <tr key={row.date} className={row.amount === 0 ? 'text-gray-400' : 'text-gray-700'}>
                  <td className="px-4 py-3 sm:px-5">
                    <span className="whitespace-nowrap">{parseDate(row.date).toLocaleDateString('id-ID', { weekday: 'short', day: 'numeric', month: 'short' })}</span>
                    {row.date === bestDate && <span className="ml-2 inline-block rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-medium text-amber-700">Tertinggi</span>}
                  </td>
                  <td className="px-3 py-3 text-right tabular-nums">{row.transactions ? number(row.transactions) : '—'}</td>
                  <td className="hidden px-3 py-3 text-right tabular-nums sm:table-cell">{row.transactions ? money(row.amount / row.transactions) : '—'}</td>
                  <td className="px-4 py-3 text-right font-medium tabular-nums sm:px-5">{row.amount ? money(row.amount) : '—'}</td>
                </tr>)}
              </tbody>
              <tfoot className="border-t border-gray-200 bg-gray-50 font-semibold text-gray-900">
                <tr>
                  <td className="px-4 py-3 sm:px-5">Total {days} hari</td>
                  <td className="px-3 py-3 text-right tabular-nums">{number(totals.transactions)}</td>
                  <td className="hidden px-3 py-3 text-right tabular-nums sm:table-cell">{money(avgOrder)}</td>
                  <td className="px-4 py-3 text-right tabular-nums sm:px-5">{money(totals.sales)}</td>
                </tr>
              </tfoot>
            </table>
            {dayRows.length > 7 && <button
              type="button"
              onClick={() => setShowAllDays((open) => !open)}
              className={`flex min-h-11 w-full items-center justify-center gap-1.5 border-t border-gray-100 text-sm font-medium text-brand hover:bg-gray-50 ${focusRing}`}
            >
              {showAllDays ? 'Tampilkan lebih sedikit' : `Tampilkan semua ${dayRows.length} hari`}
              <ChevronDown size={16} className={showAllDays ? 'rotate-180' : ''} />
            </button>}
          </section>

          <section className={card}>
            <CardHeader
              title="Pesanan dibatalkan"
              note="Tidak dihitung sebagai omzet."
              icon={<Ban size={18} className="text-gray-500" />}
              aside={cancelled.length > 0 ? <span className="shrink-0 rounded-full bg-gray-100 px-2.5 py-1 text-xs font-medium text-gray-600">{number(cancelled.length)} pesanan</span> : undefined}
            />
            {cancelled.length
              ? <>
                <ul className="divide-y divide-gray-100">
                  {visibleCancelled.map((row) => <li key={row.transaction_id} className="flex items-center justify-between gap-3 py-2.5 first:pt-0">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-gray-800">{humanize(row.reason_code)}</p>
                      <p className="text-xs text-gray-500">{shortDate(row.tanggal.slice(0, 10))}</p>
                    </div>
                    <span className="shrink-0 text-sm font-semibold tabular-nums text-gray-700">{money(Number(row.total))}</span>
                  </li>)}
                </ul>
                {cancelled.length > 5 && <button
                  type="button"
                  onClick={() => setShowAllCancelled((open) => !open)}
                  className={`mt-2 flex min-h-10 w-full items-center justify-center gap-1.5 rounded-lg text-sm font-medium text-brand hover:bg-gray-50 ${focusRing}`}
                >
                  {showAllCancelled ? 'Tampilkan lebih sedikit' : `Lihat semua ${cancelled.length}`}
                  <ChevronDown size={16} className={showAllCancelled ? 'rotate-180' : ''} />
                </button>}
                <p className="mt-3 border-t border-gray-100 pt-3 text-xs text-gray-500">Nilai pesanan yang dibatalkan: <strong className="text-gray-700">{money(cancelledTotal)}</strong></p>
              </>
              : <EmptyState icon={<Check size={20} />} title="Tidak ada pembatalan" text="Tidak ada pesanan yang dibatalkan pada periode ini." />}
          </section>
        </div>
      </>}

      {!loading && !error && tab === 'products' && <section className={card}>
        <CardHeader title="Produk terlaris" note={`Peringkat produk pada ${shortDate(range.to)}`} icon={<ShoppingBag size={18} className="text-brand" />} />
        {dailyItems.length
          ? <ProductList items={dailyItems} />
          : <EmptyState icon={<ShoppingBag size={20} />} title="Belum ada data produk" text="Belum ada produk terjual pada tanggal ini." />}
      </section>}
    </div>
  </section>;
}