import { StockReportPanel } from './StockReportPanel';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { KeyboardEvent, PointerEvent, ReactNode, WheelEvent } from 'react';
import {
  Ban,
  BarChart3,
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Clock3,
  Download,
  MessageSquareText,
  Package,
  RefreshCw,
  RotateCcw,
  ShoppingBag,
  Sparkles,
  Star,
  TrendingUp,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';
import api from '../../services/api';
import { AssistantHistoryPanel, ForecastPanel, ReviewsPanel } from './ReportsInsightsPanels';

type ApiResponse<T> = { success: true; data: T };
type DailySales = { tanggal: string; jumlah_transaksi: number; total_omzet: number | string };
type TopItem = { product_id: string; nama: string | null; qty: number };
type HourlySales = { jam: number; qty: number; omzet: number | string };
type HourlyFrying = { jam: number; qty_goreng: number };
type DailyLoss = { total_kerugian: number | string; kerugian_kasir: number | string; kerugian_toko: number | string };
type DailyReport = { tanggal: string; penjualan: DailySales[]; item_terlaris: TopItem[]; kerugian: DailyLoss[]; data_contoh: boolean };
type HourlyReport = { penjualan_per_jam: HourlySales[]; penggorengan_per_jam: HourlyFrying[]; peringkat_produk: TopItem[]; data_contoh: boolean };
type CancelledTransaction = { transaction_id: string; total: number | string; reason_code: string | null; loss_bearer: 'kasir' | 'toko' | null; tanggal: string };
type DayRow = { date: string; amount: number; transactions: number };
type Range = { from: string; to: string; dates: string[] };

type TabId = 'sales' | 'products' | 'stock' | 'forecast' | 'reviews' | 'assistant';
const tabs: { id: TabId; label: string; icon: typeof BarChart3; ready: boolean; hint?: string }[] = [
  { id: 'sales', label: 'Penjualan', icon: TrendingUp, ready: true },
  { id: 'products', label: 'Produk', icon: ShoppingBag, ready: true },
  { id: 'stock', label: 'Stok', icon: Package, ready: true, hint: 'Ringkasan stok dan pergerakan stok per periode.' },
  { id: 'forecast', label: 'Prediksi', icon: Sparkles, ready: true },
  { id: 'reviews', label: 'Ulasan', icon: Star, ready: true },
  { id: 'assistant', label: 'Riwayat Asisten', icon: MessageSquareText, ready: true },
];

const card = 'min-w-0 rounded-xl border border-gray-200 bg-white p-5 @min-[640px]:p-6';
const iconButton = 'inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-gray-200 bg-white text-gray-700 transition-colors hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-45';
const zoomButton = 'inline-flex h-11 w-11 items-center justify-center rounded-lg border border-gray-200 bg-white text-gray-600 transition-colors hover:bg-gray-50 hover:text-gray-900 disabled:cursor-not-allowed disabled:opacity-40';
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
  return (
    <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          {icon}
          <h2 className="text-base font-semibold leading-snug text-gray-900">{title}</h2>
        </div>
        {note && <p className="mt-1 text-xs leading-relaxed text-gray-500">{note}</p>}
      </div>
      {aside && <div className="shrink-0">{aside}</div>}
    </div>
  );
}

function EmptyState({ icon, title, text }: { icon: ReactNode; title: string; text?: string }) {
  return (
    <div className="grid min-h-44 place-items-center rounded-xl bg-gray-50/80 px-5 py-10 text-center">
      <div>
        <span className="mx-auto grid h-11 w-11 place-items-center rounded-xl bg-white text-gray-600 shadow-sm">{icon}</span>
        <p className="mt-3.5 text-sm font-medium text-gray-700">{title}</p>
        {text && <p className="mx-auto mt-1.5 max-w-sm text-xs leading-5 text-gray-500">{text}</p>}
      </div>
    </div>
  );
}

function ZoomControls({
  zoom,
  min = 1,
  max = 3,
  onZoomIn,
  onZoomOut,
  onReset,
}: {
  zoom: number;
  min?: number;
  max?: number;
  onZoomIn: () => void;
  onZoomOut: () => void;
  onReset: () => void;
}) {
  return (
    <div className="inline-flex shrink-0 items-center gap-1 rounded-xl border border-gray-200 bg-gray-50/80 p-1" role="group" aria-label="Kontrol perbesaran grafik">
      <button
        type="button"
        onClick={onZoomOut}
        disabled={zoom <= min}
        aria-label="Perkecil grafik"
        title="Perkecil grafik"
        className={`${zoomButton} ${focusRing}`}
      >
        <ZoomOut size={15} />
      </button>
      <span className="min-w-11 text-center text-xs font-medium tabular-nums text-gray-600">{Math.round(zoom * 100)}%</span>
      <button
        type="button"
        onClick={onZoomIn}
        disabled={zoom >= max}
        aria-label="Perbesar grafik"
        title="Perbesar grafik"
        className={`${zoomButton} ${focusRing}`}
      >
        <ZoomIn size={15} />
      </button>
      {zoom > min && (
        <button
          type="button"
          onClick={onReset}
          aria-label="Reset ukuran grafik"
          title="Reset ukuran grafik"
          className={`${zoomButton} ${focusRing}`}
        >
          <RotateCcw size={14} />
        </button>
      )}
    </div>
  );
}

type Tone = 'brand' | 'green' | 'amber' | 'gray';
const tones: Record<Tone, { tile: string; text: string }> = {
  brand: { tile: 'bg-brand-soft text-brand', text: 'text-brand' },
  green: { tile: 'bg-green-100 text-green-700', text: 'text-green-700' },
  amber: { tile: 'bg-amber-100 text-amber-600', text: 'text-amber-600' },
  gray: { tile: 'bg-gray-100 text-gray-600', text: 'text-gray-700' },
};

function MetricCard({ label, value, compact, note, extra, icon: Icon, tone, loading, unavailable }: {
  label: string; value: string; compact?: string; note: string; extra?: ReactNode; icon: typeof BarChart3; tone: Tone; loading: boolean; unavailable: boolean;
}) {
  return (
    <article className="flex min-w-0 flex-col justify-between rounded-xl border border-gray-200 bg-white p-3.5 sm:p-5">
      <div className="flex items-start justify-between gap-2">
        <p className="line-clamp-2 text-xs font-medium leading-tight text-gray-500">{label}</p>
        <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-lg sm:h-8 sm:w-8 ${tones[tone].tile}`}>
          <Icon size={15} strokeWidth={1.9} aria-hidden="true" />
        </span>
      </div>
      <div className="mt-2.5 sm:mt-3">
        {loading ? (
          <div className="h-6 w-20 animate-pulse rounded bg-gray-100 sm:h-7 sm:w-24" />
        ) : (
          <p className={`truncate text-lg font-bold tracking-tight tabular-nums sm:text-2xl ${tones[tone].text}`}>
            {unavailable ? '—' : compact ? <><span className="sm:hidden">{compact}</span><span className="hidden sm:inline">{value}</span></> : value}
          </p>
        )}
        <p className="mt-1 text-[11px] leading-snug text-gray-500 sm:text-xs">{note}</p>
      </div>
      {extra && !loading && !unavailable && <div className="mt-3">{extra}</div>}
    </article>
  );
}

function TrendChart({ rows }: { rows: DayRow[] }) {
  const [box, containerWidth] = useWidth<HTMLDivElement>();
  const scrollRef = useRef<HTMLDivElement>(null);
  const [active, setActive] = useState<number | null>(null);
  const [zoom, setZoom] = useState(1);

  const height = 250;
  const pad = { top: 16, right: 24, bottom: 32, left: 48 };
  const max = Math.max(...rows.map((row) => row.amount), 1);
  const best = rows.reduce((top, row, index) => (row.amount > rows[top].amount ? index : top), 0);
  const shown = Math.min(active ?? best, rows.length - 1);

  const baseWidth = Math.max(containerWidth, 280);
  const chartWidth = Math.round(baseWidth * zoom);
  const plotW = Math.max(chartWidth - pad.left - pad.right, 1);
  const plotH = height - pad.top - pad.bottom;

  const x = (index: number) => pad.left + (rows.length < 2 ? plotW / 2 : (index * plotW) / (rows.length - 1));
  const y = (value: number) => pad.top + (1 - value / max) * plotH;
  const line = rows.map((row, index) => `${index ? 'L' : 'M'} ${x(index)} ${y(row.amount)}`).join(' ');
  const area = `${line} L ${x(rows.length - 1)} ${pad.top + plotH} L ${x(0)} ${pad.top + plotH} Z`;

  const maxLabels = Math.max(2, Math.floor(plotW / 68));
  const step = Math.ceil(rows.length / maxLabels);
  const showDots = rows.length <= 14 || zoom >= 1.5;

  const updateZoom = (nextZoom: number) => {
    const clamped = Math.min(3, Math.max(1, Number(nextZoom.toFixed(2))));
    setZoom(clamped);
  };

  const handleWheel = (event: WheelEvent<HTMLDivElement>) => {
    if (!event.ctrlKey && !event.metaKey) return;
    event.preventDefault();
    const delta = event.deltaY < 0 ? 0.25 : -0.25;
    updateZoom(zoom + delta);
  };

  const pick = (event: PointerEvent<SVGSVGElement>) => {
    if (rows.length < 2) return setActive(0);
    const rect = event.currentTarget.getBoundingClientRect();
    const ratio = (event.clientX - rect.left - pad.left) / plotW;
    setActive(Math.min(rows.length - 1, Math.max(0, Math.round(ratio * (rows.length - 1)))));
  };

  const current = rows[shown];
  const bestRow = rows[best];

  return (
    <div>
      {/* Puncak omzet statis & kontrol zoom di baris atas agar tidak bergeser */}
      <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
        {bestRow && bestRow.amount > 0 ? (
          <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-800 ring-1 ring-inset ring-amber-200/70">
            Omzet tertinggi: <strong className="font-semibold">{shortDate(bestRow.date)}</strong> ({moneyCompact(bestRow.amount)})
          </span>
        ) : (
          <span />
        )}
        <ZoomControls
          zoom={zoom}
          onZoomIn={() => updateZoom(zoom + 0.5)}
          onZoomOut={() => updateZoom(zoom - 0.5)}
          onReset={() => updateZoom(1)}
        />
      </div>

      {/* Kotak info 2 baris tetap agar tinggi stabil & tidak loncat */}
      <div className="mb-3 rounded-xl bg-gray-50 px-3.5 py-2.5" aria-live="polite">
        <p className="text-xs font-medium text-gray-600">{longDate(current.date)}</p>
        <div className="mt-0.5 flex items-baseline gap-2.5 text-sm">
          <span className="font-bold tabular-nums text-brand">{money(current.amount)}</span>
          <span className="text-xs text-gray-500">· {number(current.transactions)} transaksi</span>
        </div>
      </div>

      <div ref={box} className="w-full">
        <div
          ref={scrollRef}
          onWheel={handleWheel}
          className="w-full overflow-x-auto rounded-xl border border-gray-100 bg-white pb-1"
        >
          {containerWidth > 0 && (
            <svg
              width={chartWidth}
              height={height}
              role="img"
              aria-label="Grafik omzet harian. Rincian angka ada di tabel di bawah."
              className="block touch-pan-x touch-pan-y select-none"
              onPointerMove={pick}
              onPointerDown={pick}
              onPointerLeave={(event) => {
                if (event.pointerType === 'mouse') setActive(null);
              }}
            >
              <defs>
                <linearGradient id="salesFill" x1="0" x2="0" y1="0" y2="1">
                  <stop offset="0%" stopColor="#A0251B" stopOpacity=".18" />
                  <stop offset="100%" stopColor="#A0251B" stopOpacity=".01" />
                </linearGradient>
              </defs>
              {[0, 1, 2, 3].map((tick) => {
                const value = (max * (3 - tick)) / 3;
                const lineY = pad.top + (tick * plotH) / 3;
                return (
                  <g key={tick}>
                    <line
                      x1={pad.left}
                      x2={chartWidth - pad.right}
                      y1={lineY}
                      y2={lineY}
                      stroke="#e5e7eb"
                      strokeDasharray={tick === 3 ? undefined : '3 5'}
                    />
                    <text x={pad.left - 8} y={lineY + 4} textAnchor="end" fill="#6b7280" fontSize="11">
                      {value === 0 ? '0' : axisMoney(value)}
                    </text>
                  </g>
                );
              })}
              <path d={area} fill="url(#salesFill)" />
              <path d={line} fill="none" stroke="#A0251B" strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" />
              <line x1={x(shown)} x2={x(shown)} y1={pad.top} y2={pad.top + plotH} stroke="#A0251B" strokeOpacity=".25" />
              {rows.map(
                (row, index) =>
                  (showDots || index === shown) && (
                    <circle
                      key={row.date}
                      cx={x(index)}
                      cy={y(row.amount)}
                      r={index === shown ? 5.5 : 3.5}
                      fill={index === shown ? '#A0251B' : '#fff'}
                      stroke="#A0251B"
                      strokeWidth="2"
                    />
                  ),
              )}
              {rows.map(
                (row, index) =>
                  (rows.length - 1 - index) % step === 0 && (
                    <text key={row.date} x={x(index)} y={height - 10} textAnchor="middle" fill="#6b7280" fontSize="11">
                      {shortDate(row.date)}
                    </text>
                  ),
              )}
            </svg>
          )}
        </div>
      </div>

      <p className="mt-2.5 text-xs leading-relaxed text-gray-500">
        Sentuh grafik untuk melihat detail harian. Gunakan tombol <strong className="font-medium text-gray-700">+ / -</strong> untuk memperbesar dan menggeser grafik ke samping.
      </p>
    </div>
  );
}

function HourlyChart({ sales, frying }: { sales: Map<number, number>; frying: Map<number, number> }) {
  const viewportRef = useRef<HTMLDivElement>(null);
  const initialScrollDone = useRef(false);
  const hours = Array.from({ length: 24 }, (_, hour) => hour);
  const [selected, setSelected] = useState<number | null>(null);
  const [zoom, setZoom] = useState(1);

  const max = Math.max(...hours.map((hour) => Math.max(sales.get(hour) ?? 0, frying.get(hour) ?? 0)), 1);
  const peakQty = Math.max(...hours.map((hour) => sales.get(hour) ?? 0));
  const peakHours = peakQty > 0
    ? hours.filter((hour) => (sales.get(hour) ?? 0) === peakQty)
    : [];
  const peak = peakHours[0] ?? 0;
  // Centre the initial viewport on the busiest available hour; preserve user scroll afterwards.
  useEffect(() => {
    if (initialScrollDone.current) return;
    const viewport = viewportRef.current;
    const chart = viewport?.firstElementChild as HTMLElement | null;
    if (!viewport || !chart) return;
    const active = sales.size ? sales : frying;
    const busiest = [...active].reduce((best, entry) => entry[1] > best[1] ? entry : best, [0, 0]);
    viewport.scrollLeft = Math.max(0, ((busiest[0] + 0.5) / 24) * chart.offsetWidth - viewport.clientWidth / 2);
    initialScrollDone.current = true;
  }, [sales, frying]);
  const shown = selected ?? peak;
  const hh = (hour: number) => `${String(hour).padStart(2, '0')}:00`;
  const bar = (value: number) => `${value ? Math.max((value / max) * 100, 4) : 0}%`;

  const updateZoom = (nextZoom: number) => {
    setZoom(Math.min(2.5, Math.max(1, Number(nextZoom.toFixed(2)))));
  };

  const pickHourFromPointer = (event: PointerEvent<HTMLDivElement>) => {
    const rect = event.currentTarget.getBoundingClientRect();
    if (rect.width <= 0) return;
    const ratio = (event.clientX - rect.left) / rect.width;
    const nextHour = Math.min(23, Math.max(0, Math.floor(ratio * 24)));
    setSelected((prev) => (prev === nextHour ? prev : nextHour));
  };

  return (
    <div>
      {/* Badge Paling ramai dipisah ke baris kontrol statis di atas agar tidak mendorong isi kotak info */}
      <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-800 ring-1 ring-inset ring-amber-200/70">
          Puncak penjualan: <strong className="font-semibold tabular-nums">
            {peakHours.length ? peakHours.map(hh).join(', ') : 'Belum ada penjualan'}
          </strong>
        </span>
        <ZoomControls
          zoom={zoom}
          max={2.5}
          onZoomIn={() => updateZoom(zoom + 0.5)}
          onZoomOut={() => updateZoom(zoom - 0.5)}
          onReset={() => updateZoom(1)}
        />
      </div>

      {/* Kotak info 2 baris dengan tinggi tetap sehingga tidak bergetar saat digeser */}
      <div className="mb-3 rounded-xl bg-gray-50 px-3.5 py-2.5" aria-live="polite">
        <p className="text-xs font-medium tabular-nums text-gray-600">Pukul {hh(shown)}</p>
        <div className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
          <span className="inline-flex items-center gap-1.5 text-gray-600">
            <i className="h-2.5 w-2.5 rounded-sm bg-brand" />
            Jual <b className="tabular-nums text-gray-900">{number(sales.get(shown) ?? 0)}</b>
          </span>
          <span className="inline-flex items-center gap-1.5 text-gray-600">
            <i className="h-2.5 w-2.5 rounded-sm bg-[#F9DB48]" />
            Goreng <b className="tabular-nums text-gray-900">{number(frying.get(shown) ?? 0)}</b>
          </span>
          <span className="text-xs text-gray-500">potong</span>
        </div>
      </div>

      <div ref={viewportRef} className="w-full overflow-x-auto pb-1">
        <div style={{ width: `${zoom * 100}%`, minWidth: `${1160 * zoom}px` }}>
          <div
            className="flex h-44 select-none items-end gap-1 border-b border-gray-200 px-1"
            role="group"
            aria-label="Penjualan dan penggorengan per jam"
            onPointerMove={pickHourFromPointer}
            onPointerDown={pickHourFromPointer}
            onPointerLeave={(event) => {
              if (event.pointerType === 'mouse') setSelected(null);
            }}
          >
            {hours.map((hour) => {
              const sale = sales.get(hour) ?? 0;
              const fry = frying.get(hour) ?? 0;
              return (
                <button
                  key={hour}
                  type="button"
                  aria-label={`Jam ${hh(hour)}: jual ${sale} potong, goreng ${fry} potong`}
                  aria-pressed={shown === hour}
                  onClick={() => setSelected(hour)}
                  onFocus={() => setSelected(hour)}
                  onBlur={() => setSelected(null)}
                  className={`flex h-full min-w-0 flex-1 items-end justify-center gap-0.5 rounded-t-md px-0.5 ${shown === hour ? 'bg-gray-100' : ''} ${focusRing}`}
                >
                  <span className="pointer-events-none w-[42%] rounded-t-sm bg-brand" style={{ height: bar(sale) }} />
                  <span className="pointer-events-none w-[42%] rounded-t-sm bg-[#F9DB48]" style={{ height: bar(fry) }} />
                </button>
              );
            })}
          </div>
          <div className="mt-1.5 flex gap-1 px-1" aria-hidden="true">
            {hours.map((hour) => {
              const labelInterval = zoom >= 1.5 ? 2 : 3;
              return (
                <span key={hour} className="relative h-4 min-w-0 flex-1">
                  {hour % labelInterval === 0 && (
                    <span className="absolute left-1/2 -translate-x-1/2 text-[10px] text-gray-500">
                      {String(hour).padStart(2, '0')}
                    </span>
                  )}
                </span>
              );
            })}
          </div>
        </div>
      </div>

      <p className="mt-2.5 text-xs leading-relaxed text-gray-500">
        Geser grafik ke samping untuk memilih jam. Sentuh batang untuk melihat detail penjualan dan penggorengan.
      </p>
    </div>
  );
}

function ProductList({ items, limit }: { items: TopItem[]; limit?: number }) {
  const list = limit ? items.slice(0, limit) : items;
  const max = Math.max(...list.map((item) => Number(item.qty)), 1);
  return (
    <ol className="space-y-4">
      {list.map((item, index) => (
        <li key={item.product_id} className="flex items-center gap-3.5">
          <span
            className={`grid h-8 w-8 shrink-0 place-items-center rounded-xl text-xs font-bold ${
              index === 0 ? 'bg-amber-100 text-amber-700' : 'bg-gray-100 text-gray-500'
            }`}
          >
            {index + 1}
          </span>
          <div className="min-w-0 flex-1">
            <div className="flex items-baseline justify-between gap-3">
              <span className="truncate text-sm font-medium text-gray-800">{item.nama ?? 'Produk'}</span>
              <span className="shrink-0 text-sm font-semibold tabular-nums text-gray-700">
                {number(Number(item.qty))} <small className="font-normal text-gray-500">terjual</small>
              </span>
            </div>
            <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-gray-100">
              <div className="h-full rounded-full bg-brand" style={{ width: `${(Number(item.qty) / max) * 100}%` }} />
            </div>
          </div>
        </li>
      ))}
    </ol>
  );
}

function SkeletonCard({ height = 'h-56', className = '' }: { height?: string; className?: string }) {
  return (
    <div className={`${card} ${className}`}>
      <div className="h-4 w-40 animate-pulse rounded bg-gray-100" />
      <div className="mt-2 h-3 w-56 max-w-full animate-pulse rounded bg-gray-100" />
      <div className={`mt-5 w-full animate-pulse rounded-xl bg-gray-100 ${height}`} />
    </div>
  );
}

export default function ReportsPage() {
  const [tab, setTab] = useState<TabId>('sales');
  const [productRankTab, setProductRankTab] = useState<'popular' | 'low'>('popular');
  const [productPage, setProductPage] = useState(0);
  const [days, setDays] = useState(7);
  const [range, setRange] = useState<Range>(() => rangeDates(7));
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null);
  const [showAllDays, setShowAllDays] = useState(false);
  const [showAllCancelled, setShowAllCancelled] = useState(false);
  const [dailyRows, setDailyRows] = useState<DailySales[]>([]);
  const [periodItems, setPeriodItems] = useState<TopItem[]>([]);
  const [dailyLosses, setDailyLosses] = useState<DailyLoss[]>([]);
  const [hourlySales, setHourlySales] = useState<HourlySales[]>([]);
  const [hourlyFrying, setHourlyFrying] = useState<HourlyFrying[]>([]);
  const [cancelled, setCancelled] = useState<CancelledTransaction[]>([]);
  const [dataContoh, setDataContoh] = useState(false);
  const [auxRefresh, setAuxRefresh] = useState(0);
  const requestId = useRef(0);

  const load = useCallback(async () => {
    const id = ++requestId.current;
    const next = rangeDates(days);
    setLoading(true);
    setError('');
    setRange(next);
    try {
      const [dailyResponses, hourlyResponse, cancelledResponse] = await Promise.all([
        Promise.all(next.dates.map((date) => api.get<ApiResponse<DailyReport>>('/reports/daily', { params: { date } }))),
        api.get<ApiResponse<HourlyReport>>('/reports/hourly', { params: { from: next.from, to: next.to } }),
        api.get<ApiResponse<{ pembatalan: CancelledTransaction[]; data_contoh: boolean }>>('/reports/cancellations', { params: { from: next.from, to: next.to } }),
      ]);
      if (id !== requestId.current) return;
      const reports = dailyResponses.map((response) => response.data.data);
      setDailyRows(reports.flatMap((report) => report.penjualan ?? []));
      setDailyLosses(reports.flatMap((report) => report.kerugian ?? []));
      setHourlySales(hourlyResponse.data.data.penjualan_per_jam ?? []);
      setHourlyFrying(hourlyResponse.data.data.penggorengan_per_jam ?? []);
      setPeriodItems(hourlyResponse.data.data.peringkat_produk ?? []);
      setCancelled(cancelledResponse.data.data.pembatalan ?? []);
      setDataContoh(reports.some((report) => report.data_contoh) || hourlyResponse.data.data.data_contoh || cancelledResponse.data.data.data_contoh);
      setUpdatedAt(new Date());
    } catch (requestError) {
      if (id !== requestId.current) return;
      setError(errorMessage(requestError));
    } finally {
      if (id === requestId.current) setLoading(false);
    }
  }, [days]);

  useEffect(() => {
    // Memuat laporan dari effect memulai request dan mengatur status loading.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load();
  }, [load]);

  // Tab aktif selalu di-scroll ke tengah supaya tidak terpotong di layar kecil.
  useEffect(() => {
    document.getElementById(`report-tab-${tab}`)?.scrollIntoView({ inline: 'center', block: 'nearest', behavior: 'smooth' });
  }, [tab]);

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

  const totals = useMemo(
    () =>
      dailyChart.reduce(
        (result, row) => ({
          sales: result.sales + row.amount,
          transactions: result.transactions + row.transactions,
        }),
        { sales: 0, transactions: 0 },
      ),
    [dailyChart],
  );
  const avgOrder = totals.transactions ? totals.sales / totals.transactions : 0;
  const bestDate = useMemo(() => {
    const top = dailyChart.reduce((best, row) => (row.amount > best.amount ? row : best), dailyChart[0] ?? { date: '', amount: 0, transactions: 0 });
    return top.amount > 0 ? top.date : '';
  }, [dailyChart]);

  const hourlySalesTotals = useMemo(() => new Map(hourlySales.map((row) => [Number(row.jam), Number(row.qty)])), [hourlySales]);
  const hourlyFryingTotals = useMemo(() => new Map(hourlyFrying.map((row) => [Number(row.jam), Number(row.qty_goreng)])), [hourlyFrying]);
  const totalItems = hourlySales.reduce((sum, row) => sum + Number(row.qty), 0);
  const labelRange = `${shortDate(range.from)} – ${shortDate(range.to)}`;
  const cancelledTotal = cancelled.reduce((sum, row) => sum + Number(row.total), 0);
  const lossTotals = dailyLosses.reduce(
    (result, row) => ({
      total: result.total + Number(row.total_kerugian),
      cashier: result.cashier + Number(row.kerugian_kasir),
      store: result.store + Number(row.kerugian_toko),
    }),
    { total: 0, cashier: 0, store: 0 },
  );

  const rankedProducts = useMemo(
    () =>
      periodItems
        .slice()
        .sort((a, b) =>
          productRankTab === 'popular'
            ? Number(b.qty) - Number(a.qty) || (a.nama ?? '').localeCompare(b.nama ?? '', 'id')
            : Number(a.qty) - Number(b.qty) || (a.nama ?? '').localeCompare(b.nama ?? '', 'id'),
        ),
    [periodItems, productRankTab],
  );
  const productPageSize = 5;
  const productPageCount = Math.ceil(rankedProducts.length / productPageSize);
  const visibleProducts = rankedProducts.slice(productPage * productPageSize, (productPage + 1) * productPageSize);
  const dayRows = dailyChart.slice().reverse();
  const visibleDayRows = showAllDays ? dayRows : dayRows.slice(0, 7);
  const visibleCancelled = showAllCancelled ? cancelled : cancelled.slice(0, 5);
  const activeTab = tabs.find((item) => item.id === tab) ?? tabs[0];
  const lossBreakdown = (
    <dl className="space-y-1 border-t border-gray-100 pt-3 text-xs">
      <div className="flex items-center justify-between gap-2"><dt className="text-gray-500">Kasir</dt><dd className="font-medium tabular-nums text-gray-700">{moneyCompact(lossTotals.cashier)}</dd></div>
      <div className="flex items-center justify-between gap-2"><dt className="text-gray-500">Toko</dt><dd className="font-medium tabular-nums text-gray-700">{moneyCompact(lossTotals.store)}</dd></div>
    </dl>
  );
  const usesSalesData = tab === 'sales' || tab === 'products';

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

  const twoColumns = 'grid items-start gap-5 @min-[1100px]:grid-cols-[minmax(0,1fr)_380px]';

  return (
    <section className="@container mx-auto w-full min-w-0 max-w-[1440px] space-y-5 pb-6 text-gray-900">
      <header className="flex flex-col gap-4 @min-[700px]:flex-row @min-[700px]:items-end @min-[700px]:justify-between">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-xl font-bold tracking-tight sm:text-2xl">Laporan</h1>
            {dataContoh && (
              <span className="inline-flex rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-800">Data contoh</span>
            )}
          </div>
          <p className="mt-1 text-xs leading-relaxed text-gray-500 sm:text-sm">
            Pantau penjualan & operasional · <span className="font-medium text-gray-700">{labelRange}</span>
            {usesSalesData && updatedAt && !loading && (
              <span className="block text-gray-600 sm:inline">
                {' '}
                · diperbarui {updatedAt.toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit' })}
              </span>
            )}
          </p>
        </div>

        <div className="flex w-full items-center gap-2.5 @min-[700px]:w-auto">
          <div
            role="group"
            aria-label="Periode laporan"
            className="flex flex-1 gap-1 rounded-xl border border-gray-200 bg-white p-1 text-sm shadow-[0_1px_2px_rgba(0,0,0,0.02)] @min-[700px]:flex-none"
          >
            {[7, 30].map((value) => (
              <button
                key={value}
                type="button"
                aria-pressed={days === value}
                onClick={() => {
                  setDays(value);
                  setShowAllDays(false);
                }}
                className={`flex-1 whitespace-nowrap rounded-lg px-4 py-1.5 transition-colors ${
                  days === value ? 'bg-brand-soft font-semibold text-brand' : 'text-gray-500 hover:text-gray-900'
                } ${focusRing}`}
              >
                {value} hari
              </button>
            ))}
          </div>
          <button
            type="button"
            onClick={() => (usesSalesData ? void load() : setAuxRefresh((key) => key + 1))}
            disabled={!activeTab.ready || (usesSalesData && loading)}
            aria-label="Perbarui laporan"
            title="Perbarui laporan"
            className={iconButton}
          >
            <RefreshCw size={17} className={loading ? 'animate-spin' : ''} />
          </button>
          <button
            type="button"
            onClick={exportCsv}
            disabled={!usesSalesData || loading || !!error || totals.transactions === 0}
            aria-label="Unduh CSV"
            className="inline-flex h-10 shrink-0 items-center justify-center gap-2 whitespace-nowrap rounded-xl bg-[#A0251B] px-3.5 text-sm font-semibold text-white transition-opacity hover:opacity-95 disabled:opacity-45 sm:px-4"
          >
            <Download size={17} />
            <span className="hidden sm:inline">Unduh CSV</span>
          </button>
        </div>
      </header>

      <div className="grid grid-cols-2 gap-2.5 sm:gap-3.5 @min-[920px]:grid-cols-4">
        <MetricCard
          label="Omzet"
          value={money(totals.sales)}
          compact={moneyCompact(totals.sales)}
          note={`${days} hari terakhir`}
          icon={BarChart3}
          tone="brand"
          loading={loading}
          unavailable={!!error}
        />
        <MetricCard
          label="Transaksi"
          value={number(totals.transactions)}
          note="Transaksi terkonfirmasi"
          icon={ShoppingBag}
          tone="green"
          loading={loading}
          unavailable={!!error}
        />
        <MetricCard
          label="Rata-rata per transaksi"
          value={money(avgOrder)}
          compact={moneyCompact(avgOrder)}
          note="Omzet ÷ transaksi"
          icon={TrendingUp}
          tone="amber"
          loading={loading}
          unavailable={!!error}
        />
        <MetricCard
          label="Kerugian pembatalan"
          value={money(lossTotals.total)}
          compact={moneyCompact(lossTotals.total)}
          note={`${number(cancelled.length)} pesanan dibatalkan`}
          extra={lossBreakdown}
          icon={Ban}
          tone="gray"
          loading={loading}
          unavailable={!!error}
        />
      </div>

      <div className="relative">
        <div className="-mx-1 overflow-x-auto px-1 pb-1 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
          <div
            role="tablist"
            aria-label="Jenis laporan"
            className="flex w-max min-w-full gap-1.5 rounded-xl border border-gray-200 bg-white p-1 text-sm @min-[900px]:w-fit @min-[900px]:min-w-0"
          >
            {tabs.map(({ id, label, icon: Icon, ready }, index) => (
              <button
                key={id}
                id={`report-tab-${id}`}
                type="button"
                role="tab"
                aria-selected={tab === id}
                aria-controls="report-panel"
                tabIndex={tab === id ? 0 : -1}
                onClick={() => setTab(id)}
                onKeyDown={(event) => onTabKey(event, index)}
                className={`relative inline-flex min-h-10 items-center gap-2 whitespace-nowrap rounded-lg px-3.5 transition-colors sm:px-4 ${
                  tab === id ? 'bg-brand-soft font-semibold text-brand' : 'text-gray-500 hover:bg-gray-50 hover:text-gray-900'
                } ${focusRing}`}
              >
                <Icon size={16} aria-hidden="true" />
                <span>{label}</span>
                {!ready && (
                  <>
                    <span className="hidden rounded-full bg-gray-100 px-1.5 py-0.5 text-[10px] font-medium text-gray-500 @min-[900px]:inline">Segera</span>
                    <span className="h-1.5 w-1.5 rounded-full bg-gray-300 @min-[900px]:hidden" aria-hidden="true" />
                    <span className="sr-only @min-[900px]:hidden">(segera)</span>
                  </>
                )}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div id="report-panel" role="tabpanel" aria-labelledby={`report-tab-${tab}`} aria-busy={usesSalesData && loading} className="space-y-5">
        {!activeTab.ready && (
          <section className={card}>
            <EmptyState
              icon={<activeTab.icon size={20} />}
              title={`Laporan ${activeTab.label.toLowerCase()} sedang disiapkan`}
              text={`${activeTab.hint} Bagian ini akan muncul setelah datanya tersedia, supaya angka yang tampil tidak menyesatkan.`}
            />
          </section>
        )}

        {activeTab.ready && usesSalesData && error && (
          <div
            role="alert"
            className="flex flex-col gap-3 rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-800 sm:flex-row sm:items-center sm:justify-between"
          >
            <p>{error}</p>
            <button type="button" onClick={() => void load()} className="self-start rounded-xl border border-red-200 bg-white px-3.5 py-2 font-semibold hover:bg-red-100">
              Coba lagi
            </button>
          </div>
        )}

        {activeTab.ready && usesSalesData && loading && !error && (
          <>
            <SkeletonCard height="h-72" />
            <div className={twoColumns}>
              <SkeletonCard />
              <SkeletonCard />
            </div>
          </>
        )}

        {!loading && !error && tab === 'sales' && (
          <>
            <section className={card}>
              <CardHeader
                title="Tren omzet harian"
                note="Omzet dari transaksi yang sudah dikonfirmasi."
                aside={
                  <span className="inline-flex shrink-0 items-center gap-1.5 rounded-full bg-brand-soft px-3 py-1 text-xs font-medium text-brand">
                    <span className="h-2 w-2 rounded-full bg-brand" />
                    {labelRange}
                  </span>
                }
              />
              {totals.sales > 0 ? (
                <TrendChart rows={dailyChart} />
              ) : (
                <EmptyState icon={<TrendingUp size={20} />} title="Belum ada transaksi terkonfirmasi" text="Grafik akan muncul setelah ada penjualan pada periode ini." />
              )}
            </section>

            <div className={twoColumns}>
              <section className={card}>
                <CardHeader icon={<Clock3 size={18} className="text-brand" />} title="Aktivitas per jam" note="Penjualan dan penggorengan pada periode yang sama." />
                {hourlySales.length || hourlyFrying.length ? (
                  <HourlyChart sales={hourlySalesTotals} frying={hourlyFryingTotals} />
                ) : (
                  <EmptyState icon={<Clock3 size={20} />} title="Belum ada data per jam" />
                )}
              </section>

              <section className={card}>
                <CardHeader title="Produk terlaris" note={`Pada ${labelRange}`} icon={<ShoppingBag size={18} className="text-brand" />} />
                {periodItems.some((item) => Number(item.qty) > 0) ? (
                  <ProductList items={periodItems.filter((item) => Number(item.qty) > 0)} limit={5} />
                ) : (
                  <EmptyState icon={<ShoppingBag size={20} />} title="Belum ada produk terjual" text="Belum ada penjualan pada periode ini." />
                )}
                <p className="mt-5 border-t border-gray-100 pt-3.5 text-xs text-gray-500">
                  Total potong ayam terjual: <strong className="text-gray-700">{number(totalItems)}</strong>
                </p>
              </section>
            </div>

            <div className={twoColumns}>
              <section className={`${card} !p-0 overflow-hidden`}>
                <div className="p-4 pb-3 sm:p-6 sm:pb-3">
                  <CardHeader
                    title="Rincian per hari"
                    note="Transaksi terkonfirmasi dan omzet tiap hari."
                    aside={<span className="shrink-0 text-xs text-gray-500">{labelRange}</span>}
                  />
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="bg-gray-50 text-xs text-gray-600">
                      <tr>
                        <th className="px-4 py-3 font-medium sm:px-6">Tanggal</th>
                        <th className="px-3 py-3 text-right font-medium">Transaksi</th>
                        <th className="hidden px-3 py-3 text-right font-medium sm:table-cell">Rata-rata</th>
                        <th className="px-4 py-3 text-right font-medium sm:px-6">Omzet</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {visibleDayRows.map((row) => (
                        <tr key={row.date} className={row.amount === 0 ? 'text-gray-600' : 'text-gray-700'}>
                          <td className="px-4 py-3.5 sm:px-6">
                            <span className="whitespace-nowrap">{parseDate(row.date).toLocaleDateString('id-ID', { weekday: 'short', day: 'numeric', month: 'short' })}</span>
                            {row.date === bestDate && (
                              <span className="ml-2 inline-block rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-medium text-amber-700">Tertinggi</span>
                            )}
                          </td>
                          <td className="px-3 py-3.5 text-right tabular-nums">{row.transactions ? number(row.transactions) : '—'}</td>
                          <td className="hidden px-3 py-3.5 text-right tabular-nums sm:table-cell">{row.transactions ? money(row.amount / row.transactions) : '—'}</td>
                          <td className="px-4 py-3.5 text-right font-medium tabular-nums sm:px-6">{row.amount ? money(row.amount) : '—'}</td>
                        </tr>
                      ))}
                    </tbody>
                    <tfoot className="border-t border-gray-200 bg-gray-50 font-semibold text-gray-900">
                      <tr>
                        <td className="px-4 py-3.5 sm:px-6">Total {days} hari</td>
                        <td className="px-3 py-3.5 text-right tabular-nums">{number(totals.transactions)}</td>
                        <td className="hidden px-3 py-3.5 text-right tabular-nums sm:table-cell">{money(avgOrder)}</td>
                        <td className="px-4 py-3.5 text-right tabular-nums sm:px-6">{money(totals.sales)}</td>
                      </tr>
                    </tfoot>
                  </table>
                </div>
                {dayRows.length > 7 && (
                  <button
                    type="button"
                    onClick={() => setShowAllDays((open) => !open)}
                    className={`flex min-h-11 w-full items-center justify-center gap-1.5 border-t border-gray-100 text-sm font-medium text-brand hover:bg-gray-50 ${focusRing}`}
                  >
                    {showAllDays ? 'Tampilkan lebih sedikit' : `Tampilkan semua ${dayRows.length} hari`}
                    <ChevronDown size={16} className={showAllDays ? 'rotate-180' : ''} />
                  </button>
                )}
              </section>

              <section className={card}>
                <CardHeader
                  title="Pesanan dibatalkan"
                  note="Tidak dihitung sebagai omzet."
                  icon={<Ban size={18} className="text-gray-500" />}
                  aside={
                    cancelled.length > 0 ? (
                      <span className="shrink-0 rounded-full bg-gray-100 px-2.5 py-1 text-xs font-medium text-gray-600">{number(cancelled.length)} pesanan</span>
                    ) : undefined
                  }
                />
                {cancelled.length ? (
                  <>
                    <ul className="divide-y divide-gray-100">
                      {visibleCancelled.map((row) => (
                        <li key={row.transaction_id} className="flex items-center justify-between gap-3 py-3 first:pt-0">
                          <div className="min-w-0">
                            <p className="truncate text-sm font-medium text-gray-800">{humanize(row.reason_code)}</p>
                            <p className="mt-0.5 text-xs text-gray-500">{shortDate(row.tanggal.slice(0, 10))}</p>
                          </div>
                          <span className="shrink-0 text-sm font-semibold tabular-nums text-gray-700">{money(Number(row.total))}</span>
                        </li>
                      ))}
                    </ul>
                    {cancelled.length > 5 && (
                      <button
                        type="button"
                        onClick={() => setShowAllCancelled((open) => !open)}
                        className={`mt-2 flex min-h-10 w-full items-center justify-center gap-1.5 rounded-xl text-sm font-medium text-brand hover:bg-gray-50 ${focusRing}`}
                      >
                        {showAllCancelled ? 'Tampilkan lebih sedikit' : `Lihat semua ${cancelled.length}`}
                        <ChevronDown size={16} className={showAllCancelled ? 'rotate-180' : ''} />
                      </button>
                    )}
                    <p className="mt-4 border-t border-gray-100 pt-3.5 text-xs text-gray-500">
                      Nilai pesanan yang dibatalkan: <strong className="text-gray-700">{money(cancelledTotal)}</strong>
                    </p>
                  </>
                ) : (
                  <EmptyState icon={<Check size={20} />} title="Tidak ada pembatalan" text="Tidak ada pesanan yang dibatalkan pada periode ini." />
                )}
              </section>
            </div>
          </>
        )}

        {!loading && !error && tab === 'products' && (
          <section className={card}>
            <CardHeader title="Peringkat produk" note={`Penjualan seluruh produk · ${labelRange}`} icon={<ShoppingBag size={18} className="text-brand" />} />
            {rankedProducts.length ? (
              <>
                <div role="tablist" aria-label="Urutan produk" className="mb-5 inline-flex max-w-full gap-1 rounded-xl border border-gray-200 bg-gray-50 p-1">
                  <button
                    type="button"
                    role="tab"
                    aria-selected={productRankTab === 'popular'}
                    onClick={() => {
                      setProductRankTab('popular');
                      setProductPage(0);
                    }}
                    className={`min-h-10 rounded-lg px-3.5 text-sm font-medium transition-colors ${
                      productRankTab === 'popular' ? 'bg-white text-brand shadow-sm' : 'text-gray-600 hover:bg-white/70'
                    } ${focusRing}`}
                  >
                    Paling laris
                  </button>
                  <button
                    type="button"
                    role="tab"
                    aria-selected={productRankTab === 'low'}
                    onClick={() => {
                      setProductRankTab('low');
                      setProductPage(0);
                    }}
                    className={`min-h-10 rounded-lg px-3.5 text-sm font-medium transition-colors ${
                      productRankTab === 'low' ? 'bg-white text-brand shadow-sm' : 'text-gray-600 hover:bg-white/70'
                    } ${focusRing}`}
                  >
                    Kurang diminati
                  </button>
                </div>
                <ProductList items={visibleProducts} />
                {productPageCount > 1 && (
                  <div className="mt-6 flex items-center justify-between border-t border-gray-100 pt-4">
                    <p className="text-xs text-gray-500">
                      Menampilkan {productPage * productPageSize + 1}–{Math.min((productPage + 1) * productPageSize, rankedProducts.length)} dari{' '}
                      {number(rankedProducts.length)} produk
                    </p>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        aria-label="Halaman produk sebelumnya"
                        disabled={productPage === 0}
                        onClick={() => setProductPage((page) => Math.max(0, page - 1))}
                        className={`${iconButton} h-9 w-9`}
                      >
                        <ChevronLeft size={17} />
                      </button>
                      <span className="min-w-12 text-center text-xs tabular-nums text-gray-600">
                        {productPage + 1}/{productPageCount}
                      </span>
                      <button
                        type="button"
                        aria-label="Halaman produk berikutnya"
                        disabled={productPage >= productPageCount - 1}
                        onClick={() => setProductPage((page) => Math.min(productPageCount - 1, page + 1))}
                        className={`${iconButton} h-9 w-9`}
                      >
                        <ChevronRight size={17} />
                      </button>
                    </div>
                  </div>
                )}
              </>
            ) : (
              <EmptyState icon={<ShoppingBag size={20} />} title="Belum ada produk aktif" text="Produk akan muncul di peringkat setelah katalog tersedia." />
            )}
          </section>
        )}

        {tab === 'stock' && <StockReportPanel key={`${range.from}-${range.to}-${auxRefresh}`} from={range.from} to={range.to} refreshKey={auxRefresh} />}
        {tab === 'forecast' && <ForecastPanel refreshKey={auxRefresh} />}
        {tab === 'reviews' && <ReviewsPanel from={range.from} to={range.to} refreshKey={auxRefresh} />}
        {tab === 'assistant' && <AssistantHistoryPanel from={range.from} to={range.to} refreshKey={auxRefresh} />}
      </div>
    </section>
  );
}