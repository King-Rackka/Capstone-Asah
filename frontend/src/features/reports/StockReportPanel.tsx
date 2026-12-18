import { useEffect, useId, useRef, useState } from 'react';
import type { KeyboardEvent } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  History,
  Info,
  MapPin,
  Package,
  Search,
  X,
} from 'lucide-react';

import { getInventory, getMovements } from '../inventory/services/inventory.service';
import { labels, status } from '../inventory/types/inventory.types';
import type { Stock, Movement, Product } from '../inventory/types/inventory.types';

/* Karakter khusus ditulis sebagai escape Unicode supaya tidak rusak
   walaupun file tersimpan dengan encoding yang salah. */
const ELLIPSIS = '\u2026';
const DASH = '\u2014';

const PAGE_SIZE = 5;

const kinds: Record<string, string> = {
  masuk: 'Stok masuk',
  goreng: 'Penggorengan',
  jual: 'Penjualan',
  koreksi: 'Koreksi',
  alokasi_perkedel: 'Alokasi perkedel',
  sisa_ke_perkedel: 'Sisa untuk perkedel',
  produksi_perkedel: 'Produksi perkedel',
};

const statusStyle: Record<string, string> = {
  Aman: 'bg-green-50 text-green-700',
  Menipis: 'bg-amber-50 text-amber-700',
  Habis: 'bg-red-50 text-red-700',
  'Belum diatur': 'bg-gray-100 text-gray-600',
};

const movementName = (row: Movement) =>
  (Array.isArray(row.products) ? row.products[0]?.nama : row.products?.nama) ??
  'Produk tidak tersedia';

const card = 'min-w-0 rounded-2xl border border-gray-200 bg-white p-4 @lg:p-6';

/* =========================================
   DROPDOWN CUSTOM
   ========================================= */

interface Option {
  value: string;
  label: string;
}

function Dropdown({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: Option[];
  onChange: (value: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [openUp, setOpenUp] = useState(false);

  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const list = useRef<HTMLUListElement>(null);
  const listId = useId();

  const selectedIndex = Math.max(
    0,
    options.findIndex((option) => option.value === value)
  );
  const selected = options[selectedIndex];

  // Tutup saat klik/tap di luar
  useEffect(() => {
    if (!open) return;

    const handler = (event: MouseEvent | TouchEvent) => {
      if (!root.current?.contains(event.target as Node)) setOpen(false);
    };

    document.addEventListener('mousedown', handler);
    document.addEventListener('touchstart', handler);

    return () => {
      document.removeEventListener('mousedown', handler);
      document.removeEventListener('touchstart', handler);
    };
  }, [open]);

  // Pastikan opsi aktif selalu terlihat
  useEffect(() => {
    if (!open) return;
    (list.current?.children[active] as HTMLElement | undefined)?.scrollIntoView({
      block: 'nearest',
    });
  }, [active, open]);

  const openMenu = () => {
    const rect = root.current?.getBoundingClientRect();
    // Buka ke atas jika ruang di bawah sempit dan ruang di atas cukup
    if (rect) {
      setOpenUp(window.innerHeight - rect.bottom < 280 && rect.top > 280);
    }
    setActive(selectedIndex);
    setOpen(true);
  };

  const choose = (index: number) => {
    onChange(options[index].value);
    setOpen(false);
    trigger.current?.focus();
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    switch (event.key) {
      case 'ArrowDown':
        event.preventDefault();
        if (!open) openMenu();
        else setActive((i) => Math.min(options.length - 1, i + 1));
        break;
      case 'ArrowUp':
        event.preventDefault();
        if (!open) openMenu();
        else setActive((i) => Math.max(0, i - 1));
        break;
      case 'Home':
        if (open) {
          event.preventDefault();
          setActive(0);
        }
        break;
      case 'End':
        if (open) {
          event.preventDefault();
          setActive(options.length - 1);
        }
        break;
      case 'Enter':
      case ' ':
        event.preventDefault();
        if (open) choose(active);
        else openMenu();
        break;
      case 'Escape':
        if (open) {
          event.preventDefault();
          setOpen(false);
        }
        break;
      case 'Tab':
        setOpen(false);
        break;
    }
  };

  return (
    <div ref={root} className="relative min-w-0">
      <button
        ref={trigger}
        type="button"
        role="combobox"
        aria-label={label}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={listId}
        aria-activedescendant={open ? `${listId}-${active}` : undefined}
        onClick={() => (open ? setOpen(false) : openMenu())}
        onKeyDown={handleKeyDown}
        className={`flex h-11 w-full min-w-0 items-center justify-between gap-2
                    rounded-xl border bg-white px-3.5 text-left text-sm
                    outline-none transition-colors
                    ${
                      open
                        ? 'border-[#A0251B] ring-4 ring-[#A0251B]/10'
                        : 'border-gray-200 hover:border-gray-300 focus-visible:border-[#A0251B] focus-visible:ring-4 focus-visible:ring-[#A0251B]/10'
                    }`}
      >
        <span className="truncate">{selected?.label}</span>
        <ChevronDown
          size={18}
          className={`shrink-0 text-gray-400 transition-transform duration-200
                      ${open ? 'rotate-180' : ''}`}
        />
      </button>

      {open && (
        <ul
          ref={list}
          id={listId}
          role="listbox"
          aria-label={label}
          className={`absolute left-0 right-0 z-30 max-h-64 overflow-y-auto
                      rounded-xl border border-gray-200 bg-white p-1.5
                      shadow-xl shadow-black/10
                      ${openUp ? 'bottom-full mb-2' : 'top-full mt-2'}`}
        >
          {options.map((option, index) => {
            const isSelected = option.value === value;
            const isActive = index === active;

            return (
              <li
                key={option.value}
                id={`${listId}-${index}`}
                role="option"
                aria-selected={isSelected}
                onMouseEnter={() => setActive(index)}
                onClick={() => choose(index)}
                className={`flex cursor-pointer items-center justify-between
                            gap-3 rounded-lg px-3 py-2.5 text-sm
                            ${
                              isSelected
                                ? 'bg-[#FBEDEB] font-semibold text-[#A0251B]'
                                : isActive
                                  ? 'bg-gray-50 text-gray-900'
                                  : 'text-gray-700'
                            }`}
              >
                <span className="truncate">{option.label}</span>
                {isSelected && <Check size={17} className="shrink-0" />}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

/* =========================================
   KOMPONEN KECIL
   ========================================= */

function SectionHeader({
  icon,
  title,
  children,
  action,
}: {
  icon: React.ReactNode;
  title: string;
  children?: React.ReactNode;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col gap-4 @lg:flex-row @lg:items-center @lg:justify-between">
      <div className="flex min-w-0 items-center gap-3">
        <div className="shrink-0 rounded-xl bg-[#FBEDEB] p-3 text-[#A0251B]">
          {icon}
        </div>
        <div className="min-w-0">
          <h3 className="text-lg font-semibold leading-tight text-gray-900">
            {title}
          </h3>
          {children}
        </div>
      </div>
      {action && <div className="w-full @lg:w-56">{action}</div>}
    </div>
  );
}

function StatTile({
  label,
  value,
  tone,
}: {
  label: string;
  value: number;
  tone: string;
}) {
  return (
    <div className="min-w-0 rounded-xl bg-gray-50 px-3 py-3 @lg:px-4">
      <p className="truncate text-xs text-gray-500">{label}</p>
      <p className={`mt-1 text-xl font-bold tabular-nums @lg:text-2xl ${tone}`}>
        {value}
      </p>
    </div>
  );
}

function Pagination({
  page,
  count,
  change,
}: {
  page: number;
  count: number;
  change: (page: number) => void;
}) {
  if (count === 0) return null;

  const last = Math.max(1, Math.ceil(count / PAGE_SIZE));
  const from = (page - 1) * PAGE_SIZE + 1;
  const to = Math.min(page * PAGE_SIZE, count);

  const button =
    'flex h-10 flex-1 items-center justify-center gap-1 rounded-xl border ' +
    'border-gray-200 px-3 text-sm font-medium transition-colors ' +
    'hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-40 ' +
    '@md:flex-none';

  return (
    <div className="flex flex-col gap-3 border-t border-gray-100 pt-4 @md:flex-row @md:items-center @md:justify-between">
      <p className="text-xs text-gray-500">
        Menampilkan {from}
        {'\u2013'}
        {to} dari {count} data
      </p>

      {last > 1 && (
        <div className="flex items-center gap-2">
          <button
            type="button"
            className={button}
            disabled={page <= 1}
            onClick={() => change(page - 1)}
          >
            <ChevronLeft size={16} />
            Sebelumnya
          </button>

          <span className="hidden px-1 text-xs text-gray-500 @md:block">
            {page}/{last}
          </span>

          <button
            type="button"
            className={button}
            disabled={page >= last}
            onClick={() => change(page + 1)}
          >
            Berikutnya
            <ChevronRight size={16} />
          </button>
        </div>
      )}
    </div>
  );
}

function Skeleton() {
  return (
    <div className="grid gap-3 @2xl:grid-cols-2" role="status" aria-label="Memuat data">
      {[0, 1, 2, 3].map((i) => (
        <div
          key={i}
          className="h-28 animate-pulse rounded-xl border border-gray-100 bg-gray-50"
        />
      ))}
    </div>
  );
}

function EmptyState({ children }: { children: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-dashed border-gray-200 px-4 py-10 text-center text-sm text-gray-500">
      {children}
    </div>
  );
}

function ErrorState({ children }: { children: React.ReactNode }) {
  return (
    <p
      role="alert"
      className="flex items-start gap-2 rounded-xl bg-red-50 p-3.5 text-sm text-red-700"
    >
      <AlertTriangle size={18} className="mt-0.5 shrink-0" />
      <span>{children}</span>
    </p>
  );
}

/* =========================================
   PANEL UTAMA
   ========================================= */

export function StockReportPanel({
  from,
  to,
  refreshKey,
}: {
  from: string;
  to: string;
  refreshKey: number;
}) {
  const [inventory, setInventory] = useState<{
    stock: Stock[];
    products: Product[];
  } | null>(null);
  const [movements, setMovements] = useState<Movement[] | null>(null);
  const [stockError, setStockError] = useState(false);
  const [movementError, setMovementError] = useState(false);

  const [query, setQuery] = useState('');
  const [location, setLocation] = useState('');
  const [stockStatus, setStockStatus] = useState('');
  const [kind, setKind] = useState('');
  const [stockPage, setStockPage] = useState(1);
  const [movementPage, setMovementPage] = useState(1);

  useEffect(() => {
    const controller = new AbortController();

    getInventory(controller.signal)
      .then((value) => {
        if (!controller.signal.aborted) {
          setInventory(value);
          setStockError(false);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) setStockError(true);
      });

    getMovements(from, to, kind, controller.signal)
      .then((value) => {
        if (!controller.signal.aborted) {
          setMovements(value);
          setMovementError(false);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) setMovementError(true);
      });

    return () => controller.abort();
  }, [from, to, refreshKey, kind]);

  const resetPages = () => {
    setStockPage(1);
    setMovementPage(1);
  };

  const products = new Map(inventory?.products.map((p) => [p.id, p]));
  const needle = query.toLocaleLowerCase('id');

  // Disaring oleh pencarian + lokasi (dasar untuk ringkasan)
  const base = (inventory?.stock ?? []).filter(
    (row) =>
      products.has(row.product_id) &&
      (!location || row.location === location) &&
      row.nama.toLocaleLowerCase('id').includes(needle)
  );

  // Ditambah filter status untuk daftar
  const rows = base.filter((row) => !stockStatus || status(row) === stockStatus);

  const history = (movements ?? []).filter(
    (row) =>
      (!location ||
        row.from_location === location ||
        row.to_location === location) &&
      movementName(row).toLocaleLowerCase('id').includes(needle)
  );

  const stockLast = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  const movementLast = Math.max(1, Math.ceil(history.length / PAGE_SIZE));
  const sPage = Math.min(stockPage, stockLast);
  const mPage = Math.min(movementPage, movementLast);

  const emptyCount = base.filter((r) => r.qty === 0).length;
  const lowCount = base.filter((r) => r.qty > 0 && r.is_below_min).length;

  const locationOptions: Option[] = [
    { value: '', label: 'Semua lokasi' },
    ...Object.entries(labels).map(([id, label]) => ({
      value: id,
      label: label as string,
    })),
  ];

  const statusOptions: Option[] = [
    { value: '', label: 'Semua status' },
    { value: 'Aman', label: 'Aman' },
    { value: 'Menipis', label: 'Menipis' },
    { value: 'Habis', label: 'Habis' },
    { value: 'Belum diatur', label: 'Belum diatur' },
  ];

  const kindOptions: Option[] = [
    { value: '', label: 'Semua jenis' },
    ...Object.entries(kinds).map(([id, label]) => ({ value: id, label })),
  ];

  return (
    <div className="@container min-w-0 space-y-5">
      {/* Header + filter */}
      <div className={`${card} space-y-4`}>
        <div>
          <h2 className="text-xl font-semibold text-gray-900">Laporan stok</h2>
          <p className="mt-1 text-sm leading-relaxed text-gray-600">
            Saldo menunjukkan kondisi saat dimuat. Periode{' '}
            <span className="font-medium text-gray-800">{from}</span> sampai{' '}
            <span className="font-medium text-gray-800">{to}</span> hanya
            berlaku untuk riwayat mutasi.
          </p>
        </div>

        <div className="grid gap-3 @lg:grid-cols-[1fr_14rem]">
          <div className="relative min-w-0">
            <Search
              size={18}
              className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-gray-400"
            />
            <input
              value={query}
              onChange={(event) => {
                setQuery(event.target.value);
                resetPages();
              }}
              aria-label="Cari produk stok"
              placeholder={`Cari produk${ELLIPSIS}`}
              className="h-11 w-full min-w-0 rounded-xl border border-gray-200
                         bg-white pl-10 pr-10 text-base outline-none
                         transition-colors placeholder:text-gray-400
                         hover:border-gray-300 focus:border-[#A0251B]
                         focus:ring-4 focus:ring-[#A0251B]/10 @lg:text-sm"
            />
            {query && (
              <button
                type="button"
                aria-label="Hapus pencarian"
                onClick={() => {
                  setQuery('');
                  resetPages();
                }}
                className="absolute right-2 top-1/2 flex h-7 w-7 -translate-y-1/2
                           items-center justify-center rounded-lg text-gray-400
                           hover:bg-gray-100 hover:text-gray-600"
              >
                <X size={16} />
              </button>
            )}
          </div>

          <Dropdown
            label="Lokasi stok"
            value={location}
            options={locationOptions}
            onChange={(value) => {
              setLocation(value);
              resetPages();
            }}
          />
        </div>
      </div>

      {/* Saldo saat ini */}
      <section className={`${card} space-y-5`}>
        <SectionHeader
          icon={<Package size={21} />}
          title="Saldo saat ini"
          action={
            <Dropdown
              label="Filter status stok"
              value={stockStatus}
              options={statusOptions}
              onChange={(value) => {
                setStockStatus(value);
                setStockPage(1);
              }}
            />
          }
        >
          <p className="text-xs text-gray-500">Kondisi stok per lokasi</p>
        </SectionHeader>

        {stockError ? (
          <ErrorState>
            Saldo gagal dimuat. Tekan Perbarui laporan untuk mencoba lagi.
          </ErrorState>
        ) : !inventory ? (
          <Skeleton />
        ) : (
          <>
            <div className="grid grid-cols-3 gap-2 @lg:gap-3">
              <StatTile label="Total" value={base.length} tone="text-gray-900" />
              <StatTile label="Habis" value={emptyCount} tone="text-red-600" />
              <StatTile label="Menipis" value={lowCount} tone="text-amber-600" />
            </div>

            {!rows.length ? (
              <EmptyState>Tidak ada stok yang sesuai filter.</EmptyState>
            ) : (
              <div className="grid gap-3 @2xl:grid-cols-2">
                {rows
                  .slice((sPage - 1) * PAGE_SIZE, sPage * PAGE_SIZE)
                  .map((row) => {
                    const state = status(row);

                    return (
                      <article
                        key={`${row.product_id}-${row.location}`}
                        className="flex min-w-0 flex-col gap-3 rounded-xl border border-gray-200 p-4"
                      >
                        <div className="flex items-start justify-between gap-3">
                          <div className="min-w-0">
                            <h4 className="break-words font-semibold text-gray-900">
                              {row.nama}
                            </h4>
                            <p className="mt-1 flex items-center gap-1.5 text-xs text-gray-500">
                              <MapPin size={13} className="shrink-0" />
                              {labels[row.location]}
                            </p>
                          </div>

                          <span
                            className={`shrink-0 whitespace-nowrap rounded-full px-2.5 py-1 text-xs font-medium ${
                              statusStyle[state] ?? 'bg-gray-100 text-gray-600'
                            }`}
                          >
                            {state}
                          </span>
                        </div>

                        <div className="flex items-end justify-between gap-3 border-t border-gray-100 pt-3">
                          <p>
                            <span className="text-2xl font-bold tabular-nums text-gray-900">
                              {row.qty}
                            </span>{' '}
                            <span className="text-sm text-gray-500">
                              {products.get(row.product_id)?.unit}
                            </span>
                          </p>

                          <p className="text-right text-xs text-gray-500">
                            Batas minimum:{' '}
                            <span className="font-medium text-gray-700">
                              {row.min_stock ?? 'Belum diatur'}
                            </span>
                          </p>
                        </div>
                      </article>
                    );
                  })}
              </div>
            )}

            <Pagination page={sPage} count={rows.length} change={setStockPage} />
          </>
        )}
      </section>

      {/* Riwayat mutasi */}
      <section className={`${card} space-y-5`}>
        <SectionHeader
          icon={<History size={21} />}
          title="Riwayat mutasi"
          action={
            <Dropdown
              label="Jenis mutasi"
              value={kind}
              options={kindOptions}
              onChange={(value) => {
                setKind(value);
                setMovements(null);
                setMovementError(false);
                setMovementPage(1);
              }}
            />
          }
        >
          <p className="text-xs text-gray-500">Perpindahan dan perubahan stok</p>
        </SectionHeader>

        <details className="group rounded-xl bg-gray-50 px-4 py-3 text-sm text-gray-600">
          <summary className="flex cursor-pointer list-none items-center gap-2 font-medium text-gray-700">
            <Info size={16} className="shrink-0 text-gray-400" />
            Tentang riwayat ini
            <ChevronDown
              size={16}
              className="ml-auto shrink-0 text-gray-400 transition-transform group-open:rotate-180"
            />
          </summary>
          <p className="mt-2 leading-relaxed">
            Maksimal 200 catatan terbaru per periode dan jenis mutasi.
            Pencarian dan lokasi menyaring catatan yang dimuat, bukan seluruh
            riwayat. Data dapat mencakup catatan simulasi; daftar ini bukan
            rekap total mutasi operasional.
          </p>
        </details>

        {movementError ? (
          <ErrorState>
            Riwayat gagal dimuat. Tekan Perbarui laporan untuk mencoba lagi.
          </ErrorState>
        ) : !movements ? (
          <Skeleton />
        ) : (
          <>
            {movements.length === 200 && (
              <p className="flex items-start gap-2 rounded-xl bg-amber-50 p-3.5 text-sm text-amber-800">
                <AlertTriangle size={18} className="mt-0.5 shrink-0" />
                Batas 200 catatan tercapai. Sebagian riwayat mungkin tidak
                ditampilkan.
              </p>
            )}

            {!history.length ? (
              <EmptyState>Tidak ada mutasi yang sesuai filter.</EmptyState>
            ) : (
              <div className="grid gap-3 @2xl:grid-cols-2">
                {history
                  .slice((mPage - 1) * PAGE_SIZE, mPage * PAGE_SIZE)
                  .map((row) => (
                    <article
                      key={row.id}
                      className="flex min-w-0 flex-col gap-3 rounded-xl border border-gray-200 p-4"
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <h4 className="break-words font-semibold text-gray-900">
                            {movementName(row)}
                          </h4>
                          <p className="mt-1 text-xs text-gray-500">
                            {new Date(row.created_at).toLocaleString('id-ID', {
                              timeZone: 'Asia/Jakarta',
                              day: 'numeric',
                              month: 'short',
                              year: 'numeric',
                              hour: '2-digit',
                              minute: '2-digit',
                            })}{' '}
                            WIB
                          </p>
                        </div>

                        <span className="shrink-0 rounded-full bg-[#FBEDEB] px-2.5 py-1 text-xs font-medium text-[#A0251B]">
                          {kinds[row.type] ?? row.type}
                        </span>
                      </div>

                      <div className="flex flex-wrap items-center gap-x-2 gap-y-1 rounded-lg bg-gray-50 px-3 py-2.5 text-sm">
                        <span className="text-gray-700">
                          {row.from_location ? labels[row.from_location] : DASH}
                        </span>
                        <ArrowRight
                          size={16}
                          className="shrink-0 text-gray-400"
                        />
                        <span className="text-gray-700">
                          {row.to_location ? labels[row.to_location] : DASH}
                        </span>
                        <span className="ml-auto font-semibold tabular-nums text-gray-900">
                          {row.qty} unit
                        </span>
                      </div>

                      {row.reason && (
                        <p className="break-words text-sm text-gray-600">
                          <span className="font-medium text-gray-700">
                            Alasan:
                          </span>{' '}
                          {row.reason}
                        </p>
                      )}
                    </article>
                  ))}
              </div>
            )}

            <Pagination
              page={mPage}
              count={history.length}
              change={setMovementPage}
            />
          </>
        )}
      </section>
    </div>
  );
}
