import { useEffect, useState } from 'react';
import {
  ChartNoAxesColumn,
  Clock,
  Package,
  ReceiptText,
  RefreshCw,
  ShoppingCart,
  TrendingDown,
  Wallet,
  Warehouse,
} from 'lucide-react';

import { useAuth } from '../../hooks/useAuth';
import { ROLE_LABELS } from '../../types/users.types';
import { errorMessage } from '../inventory/services/inventory.service';
import type { Stock } from '../inventory/types/inventory.types';
import { formatRupiah, getOrderStatus, ORDER_STATUS_LABELS, wibDate } from '../orders/orders.utils';
import type { TransactionHistoryItem } from '../orders/types/orders.types';

import {
  DashboardSkeleton,
  EmptyState,
  ErrorNotice,
  KpiCard,
  QuickActions,
  SectionCard,
  StockAlertList,
  StoreActivityHint,
  TopItemList,
  WelcomeHero,
} from './components/DashboardWidgets';
import {
  loadKasirDashboard,
  loadKitchenDashboard,
  loadOwnerDashboard,
  type DashboardData,
} from './services/dashboard.service';

const qtyFormat = new Intl.NumberFormat('id-ID');

const roleDescriptions = {
  owner: 'Ringkasan penjualan dan kondisi stok untuk mengambil keputusan hari ini.',
  kasir: 'Ringkasan pesanan dan stok etalase agar layanan berjalan lancar.',
  staf_dapur: 'Ringkasan stok dan bahan baku untuk menyiapkan produksi hari ini.',
} as const;

function numberValue(value: number | string | null | undefined): number {
  const result = Number(value ?? 0);
  return Number.isFinite(result) ? result : 0;
}

function lowStock(stock: Stock[] | null): Stock[] {
  return (stock ?? [])
    .filter((item) => item.qty === 0 || item.is_below_min)
    .sort((a, b) => a.qty - b.qty || a.nama.localeCompare(b.nama, 'id'));
}

function sumBy<T>(rows: T[] | null | undefined, value: (row: T) => number): number {
  return (rows ?? []).reduce((total, row) => total + value(row), 0);
}

function OwnerOverview({ data }: { data: DashboardData | null }) {
  const report = data?.report ?? null;
  const stock = data?.stock ?? null;
  const alerts = stock === null ? null : lowStock(stock);
  const omzet = report === null ? null : sumBy(report.penjualan, (row) => numberValue(row.total_omzet));
  const transactions = report === null ? null : sumBy(report.penjualan, (row) => row.jumlah_transaksi);
  const loss = report === null ? null : sumBy(report.kerugian, (row) => numberValue(row.total_kerugian));
  const dataContoh = report?.data_contoh === true
    || (report?.penjualan ?? []).some((row) => row.is_dummy === true)
    || (report?.kerugian ?? []).some((row) => row.is_dummy === true);

  return (
    <>
      {dataContoh && (
        <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
          <span className="inline-flex rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
            Data contoh
          </span>
          <span>Angka ringkasan ini memuat data contoh.</span>
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        <KpiCard
          label="Omzet hari ini"
          value={omzet === null ? '—' : formatRupiah(omzet)}
          hint="Transaksi terkonfirmasi"
          icon={Wallet}
          tone="brand"
        />
        <KpiCard
          label="Transaksi"
          value={transactions === null ? '—' : qtyFormat.format(transactions)}
          hint="Hari operasional ini"
          icon={ReceiptText}
          tone="green"
        />
        <KpiCard
          label="Kerugian"
          value={loss === null ? '—' : formatRupiah(loss)}
          hint="Pembatalan/void tercatat"
          icon={TrendingDown}
          tone={loss && loss > 0 ? 'red' : 'gray'}
        />
        <KpiCard
          label="Stok perlu perhatian"
          value={alerts === null ? '—' : qtyFormat.format(alerts.length)}
          hint="Habis atau di bawah minimum"
          icon={Package}
          tone={alerts && alerts.length > 0 ? 'amber' : 'green'}
        />
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <SectionCard
          title="Perlu perhatian"
          description="Stok habis atau berada di bawah batas minimum."
          actionLabel="Lihat persediaan"
          actionTo="/owner/inventory"
        >
          <StockAlertList
            items={alerts ?? []}
            emptyText={stock === null ? 'Data stok belum tersedia.' : 'Semua stok aman.'}
          />
        </SectionCard>
        <SectionCard
          title="Produk terlaris"
          description="Berdasarkan jumlah terjual hari ini."
        >
          <TopItemList
            items={report?.item_terlaris ?? []}
            emptyText={report === null ? 'Data laporan belum tersedia.' : 'Belum ada penjualan hari ini.'}
          />
        </SectionCard>
      </div>

      <QuickActions
        items={[
          { label: 'Pesanan', description: 'Catat penjualan dan pantau transaksi.', icon: ReceiptText, to: '/owner/orders' },
          { label: 'Persediaan', description: 'Cek stok, mutasi, dan opname.', icon: Package, to: '/owner/inventory' },
          { label: 'Laporan', description: 'Buka ringkasan penjualan dan analisis.', icon: ChartNoAxesColumn, to: '/owner/reports' },
        ]}
      />
    </>
  );
}

function statusBadge(status: ReturnType<typeof getOrderStatus>) {
  const classes = {
    pending: 'bg-amber-100 text-amber-800',
    failed: 'bg-red-100 text-red-700',
    confirmed: 'bg-green-100 text-green-700',
    cancelled: 'bg-gray-100 text-gray-600',
    unknown: 'bg-gray-100 text-gray-600',
  } as const;
  return <span className={`rounded-full px-2 py-1 text-[10px] font-semibold ${classes[status]}`}>{ORDER_STATUS_LABELS[status]}</span>;
}

function KasirOverview({ data }: { data: DashboardData | null }) {
  const transactions = data?.transactions ?? null;
  const stock = data?.stock ?? null;
  const alerts = stock === null ? null : lowStock(stock);
  const confirmed = transactions === null ? null : transactions.filter((row) => row.status === 'confirmed');
  const omzet = confirmed === null ? null : sumBy(confirmed, (row) => numberValue(row.total));
  const attention = transactions === null
    ? null
    : transactions.filter((row) => row.status === 'draft' || (row.status !== 'cancelled' && row.payment_status !== 'paid'));
  const latest = transactions === null
    ? []
    : [...transactions].sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at)).slice(0, 3);

  return (
    <>
      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        <KpiCard
          label="Transaksi selesai"
          value={confirmed === null ? '—' : qtyFormat.format(confirmed.length)}
          hint="Transaksi terkonfirmasi"
          icon={ReceiptText}
          tone="green"
        />
        <KpiCard
          label="Omzet hari ini"
          value={omzet === null ? '—' : formatRupiah(omzet)}
          hint="Dari transaksi selesai"
          icon={Wallet}
          tone="brand"
        />
        <KpiCard
          label="Perlu tindakan"
          value={attention === null ? '—' : qtyFormat.format(attention.length)}
          hint="Draft atau pembayaran belum selesai"
          icon={Clock}
          tone={attention && attention.length > 0 ? 'amber' : 'gray'}
        />
        <KpiCard
          label="Stok etalase perlu perhatian"
          value={alerts === null ? '—' : qtyFormat.format(alerts.length)}
          hint="Habis atau di bawah minimum"
          icon={Package}
          tone={alerts && alerts.length > 0 ? 'amber' : 'green'}
        />
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <SectionCard
          title="Stok etalase perlu dicek"
          description="Habis atau berada di bawah batas minimum."
          actionLabel="Lihat pesanan"
          actionTo="/kasir/orders"
        >
          <StockAlertList
            items={alerts ?? []}
            emptyText={stock === null ? 'Data stok belum tersedia.' : 'Semua stok etalase aman.'}
          />
        </SectionCard>
        <SectionCard
          title="Aktivitas terakhir"
          description="Tiga pesanan terbaru hari ini."
          actionLabel="Lihat pesanan"
          actionTo="/kasir/orders"
        >
          {latest.length === 0 ? (
            <EmptyState
              icon={ReceiptText}
              text={transactions === null ? 'Data pesanan belum tersedia.' : 'Belum ada pesanan hari ini.'}
            />
          ) : (
            <ul className="divide-y divide-gray-100">
              {latest.map((row: TransactionHistoryItem) => {
                const status = getOrderStatus(row);
                return (
                  <li key={row.id} className="flex items-center justify-between gap-3 py-2.5 first:pt-0 last:pb-0">
                    <div className="min-w-0">
                      <p className="text-sm font-semibold tabular-nums text-gray-900">{formatRupiah(numberValue(row.total))}</p>
                      <p className="mt-0.5 text-[11px] text-gray-500">
                        {new Date(row.created_at).toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Jakarta' })} WIB
                      </p>
                    </div>
                    {statusBadge(status)}
                  </li>
                );
              })}
            </ul>
          )}
        </SectionCard>
      </div>

      <QuickActions
        items={[
          { label: 'Buat pesanan', description: 'Buka katalog, keranjang, dan pembayaran.', icon: ShoppingCart, to: '/kasir/orders' },
        ]}
      />
    </>
  );
}

function KitchenOverview({ data }: { data: DashboardData | null }) {
  const stock = data?.stock ?? null;
  const alerts = stock === null ? null : lowStock(stock);
  const freezer = stock === null
    ? null
    : sumBy(stock.filter((item) => item.kategori === 'potongan_ayam' && item.location === 'freezer'), (item) => item.qty);
  const etalase = stock === null
    ? null
    : sumBy(stock.filter((item) => item.kategori === 'potongan_ayam' && item.location === 'etalase'), (item) => item.qty);
  const balance = data?.balance ?? null;
  const allocations = data?.allocations ?? null;
  const material = balance === null
    ? null
    : numberValue(balance.alokasi_perkedel) + numberValue(balance.sisa_ke_perkedel);

  return (
    <>
      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        <KpiCard
          label="Ayam di freezer"
          value={freezer === null ? '—' : `${qtyFormat.format(freezer)} potong`}
          hint="Total semua potongan"
          icon={Warehouse}
          tone="brand"
        />
        <KpiCard
          label="Ayam di etalase"
          value={etalase === null ? '—' : `${qtyFormat.format(etalase)} potong`}
          hint="Siap dijual"
          icon={Package}
          tone="green"
        />
        <KpiCard
          label="Stok perlu perhatian"
          value={alerts === null ? '—' : qtyFormat.format(alerts.length)}
          hint="Habis atau di bawah minimum"
          icon={Package}
          tone={alerts && alerts.length > 0 ? 'amber' : 'green'}
        />
        <KpiCard
          label="Bahan perkedel"
          value={material === null ? '—' : qtyFormat.format(material)}
          hint={balance ? `Potong ${qtyFormat.format(numberValue(balance.alokasi_perkedel))} · sisa ${qtyFormat.format(numberValue(balance.sisa_ke_perkedel))}` : 'Saldo lintas hari'}
          icon={Package}
          tone="gray"
        />
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <SectionCard
          title="Stok perlu dicek"
          description="Habis atau berada di bawah batas minimum."
          actionLabel="Buka persediaan"
          actionTo="/staf-dapur/inventory"
        >
          <StockAlertList
            items={alerts ?? []}
            emptyText={stock === null ? 'Data stok belum tersedia.' : 'Semua stok aman.'}
          />
        </SectionCard>
        <SectionCard
          title="Bahan perkedel"
          description={allocations ? `Bahan masuk hari ini (${allocations.date}).` : 'Bahan masuk hari ini.'}
          actionLabel="Buka persediaan"
          actionTo="/staf-dapur/inventory"
        >
          {balance === null && allocations === null ? (
            <EmptyState icon={Package} text="Data bahan perkedel belum tersedia." />
          ) : (
            <dl className="grid grid-cols-2 gap-3">
              <div className="rounded-xl bg-gray-50 p-3">
                <dt className="text-[11px] text-gray-500">Alokasi hari ini</dt>
                <dd className="mt-1 text-lg font-bold tabular-nums text-gray-900">
                  {allocations ? qtyFormat.format(numberValue(allocations.alokasi_perkedel)) : '—'}
                </dd>
              </div>
              <div className="rounded-xl bg-gray-50 p-3">
                <dt className="text-[11px] text-gray-500">Sisa goreng hari ini</dt>
                <dd className="mt-1 text-lg font-bold tabular-nums text-gray-900">
                  {allocations ? qtyFormat.format(numberValue(allocations.sisa_ke_perkedel)) : '—'}
                </dd>
              </div>
              <div className="col-span-2 rounded-xl bg-gray-50 p-3">
                <dt className="text-[11px] text-gray-500">Saldo bahan lintas hari</dt>
                <dd className="mt-1 text-lg font-bold tabular-nums text-gray-900">
                  {material === null ? '—' : `${qtyFormat.format(material)} potong`}
                </dd>
                {balance?.since && (
                  <p className="mt-1 text-[11px] text-gray-500">
                    Sejak {new Date(balance.since).toLocaleDateString('id-ID', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'Asia/Jakarta' })}
                  </p>
                )}
              </div>
            </dl>
          )}
        </SectionCard>
      </div>

      <QuickActions
        items={[
          { label: 'Buka persediaan', description: 'Catat stok masuk, mutasi goreng, dan bahan perkedel.', icon: Package, to: '/staf-dapur/inventory' },
        ]}
      />
    </>
  );
}

export default function DashboardPage() {
  const { user } = useAuth();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [revision, setRevision] = useState(0);
  const [today, setToday] = useState(() => wibDate());
  const role = user?.role;

  useEffect(() => {
    const timer = window.setInterval(() => setToday(wibDate()), 60_000);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    if (!role) return;
    const controller = new AbortController();

    const request = role === 'owner'
      ? loadOwnerDashboard(today, controller.signal)
      : role === 'kasir'
        ? loadKasirDashboard(today, controller.signal)
        : loadKitchenDashboard(controller.signal);

    request
      .then((next) => {
        if (!controller.signal.aborted) setData(next);
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted) setLoadError(errorMessage(error));
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [role, today, revision]);

  if (!user) return null;

  const refresh = () => {
    setLoading(true);
    setLoadError('');
    setRevision((value) => value + 1);
  };
  const errors = loadError ? [loadError] : data?.errors ?? [];
  const store = user.role === 'staf_dapur' ? undefined : data?.store ?? null;
  const ordersPath = user.role === 'owner' ? '/owner/orders' : user.role === 'kasir' ? '/kasir/orders' : undefined;
  const dateLabel = new Intl.DateTimeFormat('id-ID', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    timeZone: 'Asia/Jakarta',
  }).format(new Date());

  if (loading && !data) return <DashboardSkeleton />;

  return (
    <section className="space-y-4">
      <header className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs font-semibold uppercase tracking-wide text-gray-600">Ringkasan hari ini</p>
        <button
          type="button"
          onClick={refresh}
          disabled={loading}
          className="inline-flex min-h-10 items-center gap-2 rounded-lg border border-gray-200 bg-white px-3 py-2 text-xs font-semibold text-gray-700 hover:bg-gray-50 disabled:opacity-50"
        >
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
          Muat ulang
        </button>
      </header>

      <WelcomeHero
        name={user.nama}
        roleLabel={ROLE_LABELS[user.role]}
        dateLabel={dateLabel}
        description={roleDescriptions[user.role]}
        store={store}
        ordersPath={ordersPath}
      />

      {user.role !== 'staf_dapur' && <StoreActivityHint store={data?.store ?? null} />}

      <ErrorNotice errors={errors} onRetry={refresh} />

      {user.role === 'owner' && <OwnerOverview data={data} />}
      {user.role === 'kasir' && <KasirOverview data={data} />}
      {user.role === 'staf_dapur' && <KitchenOverview data={data} />}
    </section>
  );
}
