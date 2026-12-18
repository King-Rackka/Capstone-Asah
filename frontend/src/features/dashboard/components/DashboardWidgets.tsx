import type { ReactNode } from 'react';
import type { LucideIcon } from 'lucide-react';
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Clock,
  Package,
  RefreshCw,
  Store,
} from 'lucide-react';
import { Link } from 'react-router-dom';

import type { Stock } from '../../inventory/types/inventory.types';
import { labels as locationLabels } from '../../inventory/types/inventory.types';
import type { StoreCurrent } from '../../orders/types/orders.types';

import logo from '../../../assets/images/madani-logo.png';

type Tone = 'brand' | 'amber' | 'green' | 'gray' | 'red';

const toneClasses: Record<Tone, string> = {
  brand: 'bg-brand-soft text-brand',
  amber: 'bg-amber-100 text-amber-700',
  green: 'bg-green-100 text-green-700',
  gray: 'bg-gray-100 text-gray-600',
  red: 'bg-red-100 text-red-700',
};

const numberFormat = new Intl.NumberFormat('id-ID');

function storeState(store: StoreCurrent | null) {
  if (!store) return { label: 'Belum diketahui', className: 'bg-white/15 text-white' };
  if (store.sesi_tertunda) return { label: 'Sesi tertunda', className: 'bg-amber-100 text-amber-900' };
  if (store.sesi?.status === 'open') return { label: 'Toko buka', className: 'bg-green-100 text-green-800' };
  if (store.sesi) return { label: 'Toko tutup', className: 'bg-white/15 text-white' };
  return { label: 'Belum buka', className: 'bg-white/15 text-white' };
}

export function WelcomeHero({
  name,
  roleLabel,
  dateLabel,
  description,
  store,
  ordersPath,
}: {
  name: string;
  roleLabel: string;
  dateLabel: string;
  description: string;
  store?: StoreCurrent | null;
  ordersPath?: string;
}) {
  const state = store === undefined ? null : storeState(store);

  return (
    <section className="relative overflow-hidden rounded-2xl bg-[#A0251B] p-5 text-white shadow-sm sm:p-7">
      <div className="pointer-events-none absolute -right-20 -top-28 h-72 w-72 rounded-full bg-white/5" />
      <div className="relative flex items-start justify-between gap-4">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-[#F9DB48] px-3 py-1 text-xs font-semibold text-[#A0251B]">
              {roleLabel}
            </span>
            {state && (
              <span className={`rounded-full px-3 py-1 text-xs font-semibold ${state.className}`}>
                {state.label}
              </span>
            )}
          </div>

          <h1 className="mt-3 text-2xl font-bold leading-tight sm:text-3xl">
            Halo, {name}
          </h1>
          <p className="mt-2 max-w-xl text-sm leading-relaxed text-white/80">
            {description}
          </p>
          <p className="mt-3 text-xs font-medium text-white/70">{dateLabel}</p>
        </div>

        <img
          src={logo}
          alt="Madani Fried Chicken"
          className="hidden h-20 w-20 shrink-0 rounded-2xl object-cover sm:block"
        />
      </div>

      {store?.sesi_tertunda && (
        <div className="relative mt-4 flex flex-col gap-2 rounded-xl bg-white/10 p-3 text-xs leading-relaxed text-white sm:flex-row sm:items-center sm:justify-between">
          <p className="flex items-start gap-2">
            <AlertTriangle size={16} className="mt-0.5 shrink-0 text-[#F9DB48]" />
            Sesi tanggal {store.sesi?.business_date ?? '—'} masih terbuka. Selesaikan sebelum membuka hari ini.
          </p>
          {ordersPath && (
            <Link
              to={ordersPath}
              className="inline-flex min-h-10 shrink-0 items-center justify-center gap-1 rounded-lg bg-white px-3 py-2 font-semibold text-[#A0251B]"
            >
              Buka pesanan <ArrowRight size={14} />
            </Link>
          )}
        </div>
      )}
    </section>
  );
}

export function KpiCard({
  label,
  value,
  hint,
  icon: Icon,
  tone = 'brand',
}: {
  label: string;
  value: string;
  hint?: string;
  icon: LucideIcon;
  tone?: Tone;
}) {
  return (
    <article className="rounded-2xl border border-gray-200 bg-white p-4 shadow-sm">
      <div className="flex items-start justify-between gap-2">
        <p className="text-xs font-medium text-gray-500">{label}</p>
        <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${toneClasses[tone]}`}>
          <Icon size={18} strokeWidth={1.8} />
        </span>
      </div>
      <p className="mt-2 text-xl font-bold tabular-nums text-gray-900 sm:text-2xl">{value}</p>
      {hint && <p className="mt-1 text-[11px] leading-relaxed text-gray-500">{hint}</p>}
    </article>
  );
}

export function SectionCard({
  title,
  description,
  actionLabel,
  actionTo,
  children,
}: {
  title: string;
  description?: string;
  actionLabel?: string;
  actionTo?: string;
  children: ReactNode;
}) {
  return (
    <section className="rounded-2xl border border-gray-200 bg-white p-4 shadow-sm sm:p-5">
      <header className="flex items-start justify-between gap-3">
        <div>
          <h2 className="font-bold text-gray-900">{title}</h2>
          {description && <p className="mt-1 text-xs text-gray-500">{description}</p>}
        </div>
        {actionLabel && actionTo && (
          <Link
            to={actionTo}
            className="inline-flex min-h-10 shrink-0 items-center gap-1 rounded-lg px-2 text-xs font-semibold text-brand hover:bg-brand-soft"
          >
            {actionLabel} <ArrowRight size={14} />
          </Link>
        )}
      </header>
      <div className="mt-4">{children}</div>
    </section>
  );
}

export function StockAlertList({
  items,
  limit = 5,
  emptyText = 'Semua stok aman.',
}: {
  items: Stock[];
  limit?: number;
  emptyText?: string;
}) {
  if (items.length === 0) {
    return <EmptyState icon={CheckCircle2} text={emptyText} tone="green" />;
  }

  return (
    <ul className="divide-y divide-gray-100">
      {items.slice(0, limit).map((item) => {
        const empty = item.qty === 0;
        return (
          <li key={`${item.product_id}-${item.location}`} className="flex items-center justify-between gap-3 py-2.5 first:pt-0 last:pb-0">
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-gray-800">{item.nama}</p>
              <p className="mt-0.5 text-[11px] text-gray-500">
                {locationLabels[item.location]}
                {item.min_stock !== null ? ` · minimum ${numberFormat.format(item.min_stock)}` : ''}
              </p>
            </div>
            <div className="flex shrink-0 items-center gap-2">
              <span className="text-sm font-bold tabular-nums text-gray-900">{numberFormat.format(item.qty)}</span>
              <span className={`rounded-full px-2 py-1 text-[10px] font-semibold ${empty ? 'bg-red-100 text-red-700' : 'bg-amber-100 text-amber-800'}`}>
                {empty ? 'Habis' : 'Menipis'}
              </span>
            </div>
          </li>
        );
      })}
    </ul>
  );
}

export function TopItemList({
  items,
  limit = 5,
  emptyText = 'Belum ada penjualan hari ini.',
}: {
  items: Array<{ product_id: string; nama: string | null; qty: number }>;
  limit?: number;
  emptyText?: string;
}) {
  if (items.length === 0) {
    return <EmptyState icon={Package} text={emptyText} />;
  }

  return (
    <ol className="space-y-2.5">
      {items.slice(0, limit).map((item, index) => (
        <li key={item.product_id} className="flex items-center gap-3">
          <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-gray-100 text-xs font-bold text-gray-600">
            {index + 1}
          </span>
          <span className="min-w-0 flex-1 truncate text-sm text-gray-800">{item.nama ?? 'Produk'}</span>
          <span className="shrink-0 text-sm font-bold tabular-nums text-gray-900">{numberFormat.format(item.qty)}</span>
        </li>
      ))}
    </ol>
  );
}

export function QuickActions({
  items,
}: {
  items: Array<{ label: string; description: string; icon: LucideIcon; to: string }>;
}) {
  return (
    <div className={`grid gap-3 ${items.length > 1 ? 'sm:grid-cols-3' : ''}`}>
      {items.map(({ label, description, icon: Icon, to }) => (
        <Link
          key={to}
          to={to}
          className="group flex min-h-[88px] items-start gap-3 rounded-2xl border border-gray-200 bg-white p-4 shadow-sm transition hover:border-brand/30 hover:bg-brand-soft/40 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
        >
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-soft text-brand">
            <Icon size={19} strokeWidth={1.8} />
          </span>
          <span className="min-w-0">
            <span className="flex items-center gap-1 text-sm font-semibold text-gray-900">
              {label}
              <ArrowRight size={14} className="text-gray-400 transition group-hover:translate-x-0.5 group-hover:text-brand" />
            </span>
            <span className="mt-1 block text-xs leading-relaxed text-gray-500">{description}</span>
          </span>
        </Link>
      ))}
    </div>
  );
}

export function EmptyState({
  icon: Icon,
  text,
  tone = 'gray',
}: {
  icon: LucideIcon;
  text: string;
  tone?: Tone;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl bg-gray-50 px-4 py-8 text-center">
      <span className={`flex h-10 w-10 items-center justify-center rounded-full ${toneClasses[tone]}`}>
        <Icon size={19} strokeWidth={1.8} />
      </span>
      <p className="mt-3 text-sm text-gray-500">{text}</p>
    </div>
  );
}

export function ErrorNotice({ errors, onRetry }: { errors: string[]; onRetry: () => void }) {
  if (errors.length === 0) return null;

  return (
    <div role="alert" className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-amber-900">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="flex items-center gap-2 text-sm font-semibold">
            <AlertTriangle size={17} /> Sebagian data gagal dimuat
          </p>
          <ul className="mt-1.5 space-y-0.5 text-xs leading-relaxed">
            {errors.slice(0, 3).map((error) => <li key={error}>{error}</li>)}
          </ul>
        </div>
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex min-h-10 items-center gap-1.5 rounded-lg border border-amber-300 bg-white px-3 py-2 text-xs font-semibold text-amber-900 hover:bg-amber-100"
        >
          <RefreshCw size={14} /> Coba lagi
        </button>
      </div>
    </div>
  );
}

export function DashboardSkeleton() {
  return (
    <div aria-busy="true" aria-label="Memuat dashboard" className="space-y-4">
      <div className="h-40 animate-pulse rounded-2xl bg-gray-200" />
      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        {Array.from({ length: 4 }, (_, index) => (
          <div key={index} className="h-28 animate-pulse rounded-2xl bg-gray-200" />
        ))}
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        <div className="h-64 animate-pulse rounded-2xl bg-gray-200" />
        <div className="h-64 animate-pulse rounded-2xl bg-gray-200" />
      </div>
    </div>
  );
}

export function StoreActivityHint({ store }: { store: StoreCurrent | null }) {
  if (!store) return null;
  if (store.sesi?.status === 'open') {
    return (
      <p className="flex items-center gap-1.5 text-xs text-gray-500">
        <Clock size={14} /> Sesi dibuka {new Date(store.sesi.opened_at).toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Jakarta' })} WIB
      </p>
    );
  }
  return (
    <p className="flex items-center gap-1.5 text-xs text-gray-500">
      <Store size={14} /> Tanggal operasional {new Intl.DateTimeFormat('id-ID', { dateStyle: 'long', timeZone: 'Asia/Jakarta' }).format(new Date(`${store.business_date}T00:00:00+07:00`))}
    </p>
  );
}
