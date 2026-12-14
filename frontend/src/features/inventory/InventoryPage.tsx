import InventorySelect from '../../components/ui/Select';
import { useEffect, useState } from 'react';
import { Plus, Snowflake, Store, AlertTriangle, PackageX, Search, RefreshCw, LoaderCircle, Flame, CookingPot, ClipboardCheck, SlidersHorizontal, Pencil, X } from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';
import { getInventory, errorMessage } from './services/inventory.service';
import { categories, labels, status } from './types/inventory.types';
import type { Stock, Product, Action } from './types/inventory.types';
import Pagination from '../../components/ui/Pagination';
import StockOpnameModal from './StockOpnameModal';
import StockModal from './StockModal';
import StockMovementTable from './StockMovementTable';
const button = 'inline-flex min-h-10 items-center justify-center gap-2 whitespace-nowrap rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50';
const iconButton = 'inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-gray-200 bg-white text-gray-700 hover:bg-gray-50 disabled:opacity-50';
const statusColor: Record<string, string> = {
  Aman: 'bg-green-50 text-green-800',
  Menipis: 'bg-yellow-100 text-yellow-900',
  Habis: 'bg-red-50 text-red-800',
  'Belum diatur': 'bg-gray-100 text-gray-600'
};
export default function InventoryPage() {
  const { user } = useAuth();
  const owner = user?.role === 'owner';
  const canWrite = owner || user?.role === 'staf_dapur';
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(5);
  const [alertPage, setAlertPage] = useState(1);
  const [opname, setOpname] = useState(false);
  const [data, setData] = useState<{
    stock: Stock[];
    products: Product[];
  }>({ stock: [], products: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [revision, setRevision] = useState(0);
  const [tab, setTab] = useState('stock');
  const [cat, setCat] = useState('all');
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState('all');
  const [modal, setModal] = useState<{
    action: Action;
    id?: string;
  } | null>(null);
  function reload() {
    setLoading(true);
    setError('');
    setRevision(v => v + 1);
  }
  useEffect(
    () => {
      const controller = new AbortController(); getInventory(controller.signal).then(d => {
        if (!controller.signal.aborted)
          setData(d);
      }).catch(e => {
        if (!controller.signal.aborted)
          setError(errorMessage(e));
      }).finally(() => {
        if (!controller.signal.aborted)
          setLoading(false);
      }); return () => controller.abort();
    },
    [revision]
  );
  const rows = data.stock.filter(s => data.products.some(p => p.id === s.product_id));
  const getRows = (p: Product) => rows.filter(s => s.product_id === p.id);
  const selling = (p: Product) => getRows(p).find(s => s.location === (p.kategori === 'potongan_ayam' ? 'etalase' : 'gudang'));
  const visible = data.products.filter(p => (cat === 'all' || p.kategori === cat) && p.nama.toLowerCase().includes(search.toLowerCase())
    && (filter === 'all' || getRows(p).some(s => status(s) === filter)));
  const alerts = rows.filter(s => ['Menipis', 'Habis'].includes(status(s))).sort((a, b) => Number(b.qty === 0) - Number(a.qty === 0));
  const currentPage = Math.min(page, Math.max(1, Math.ceil(visible.length / size)));
  const shown = visible.slice((currentPage - 1) * size, currentPage * size);
  const ap = Math.min(alertPage, Math.max(1, Math.ceil(alerts.length / 3)));
  const shownAlerts = alerts.slice((ap - 1) * 3, ap * 3);
  const stats = [{
    label: 'Total Freezer',
    value: rows.filter(s => s.location === 'freezer').reduce((a, s) => a + s.qty, 0),
    unit: 'potong ayam',
    Icon: Snowflake
  }, {
    label: 'Total Etalase',
    value: rows.filter(s => s.location === 'etalase').reduce((a, s) => a + s.qty, 0),
    unit: 'potong ayam',
    Icon: Store
  }, {
    label: 'Stok Menipis',
    value: rows.filter(s => status(s) === 'Menipis').length,
    unit: 'lokasi produk',
    Icon: AlertTriangle
  }, {
    label: 'Stok Habis',
    value: rows.filter(s => status(s) === 'Habis').length,
    unit: 'lokasi produk',
    Icon: PackageX
  }];
  const actionFor = (p: Product): Action => p.kategori === 'perkedel'
    ? 'production'
    : p.kategori === 'potongan_ayam' && getRows(p).some(s => s.location === 'freezer' && s.qty > 0) ? 'fry' : 'in';
  const actionLabel = (a: Action) => a === 'fry' ? 'Goreng' : a === 'production' ? 'Produksi' : 'Stok masuk';
  function open(action: Action, id?: string) {
    setNotice('');
    setModal({ action, id });
  }
  if (loading && !modal && !opname)
    return <div
      role="status"
      className="flex min-h-[400px] flex-col items-center justify-center gap-3 text-center"
    >
      <LoaderCircle
        size={36}
        className="animate-spin text-brand"
      />
      <p className="text-sm text-gray-500">Memuat persediaan...</p>
    </div>;
  return <section className="@container mx-auto w-full min-w-0 max-w-[1440px] space-y-4 text-gray-900">
    <header className="flex flex-wrap items-end justify-between gap-3">
      <div className="min-w-0">
        <h1 className="text-2xl font-bold">Persediaan</h1>
        <p className="mt-1 text-sm text-gray-500">Pantau stok freezer, etalase, dan gudang.</p>
      </div>
      <div className="flex items-center gap-2">
        <button
          aria-label="Muat ulang"
          title="Muat ulang"
          className={iconButton}
          onClick={reload}
        >
          <RefreshCw size={17} />
        </button>
        {canWrite
          && <button
            disabled={loading || !!error}
            onClick={() => open('in')}
            className="inline-flex min-h-10 items-center justify-center gap-2 whitespace-nowrap rounded-lg bg-[#A0251B] px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
          ><Plus size={18} /> Catat Stok Masuk</button>}
      </div>
    </header>
    <div className="grid grid-cols-2 gap-3 @min-[850px]:grid-cols-4">
      {stats.map(({ label, value, unit, Icon }, i) => <div
        key={label}
        className="rounded-xl border border-gray-200 bg-white p-4"
      >
        <div className="flex items-center justify-between gap-1">
          <p className="text-xs text-gray-500">
            {label}
          </p>
          <div
            className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${["bg-brand-soft text-brand", "bg-green-100 text-green-700", "bg-amber-100 text-amber-600", "bg-red-100 text-red-600"][i]}`}
          >
            <Icon
              size={19}
              strokeWidth={1.8}
            />
          </div>
        </div>
        <p
          className={`mt-2 text-2xl font-bold tabular-nums sm:text-3xl ${["text-brand", "text-green-700", "text-amber-600", "text-red-600"][i]}`}
        >
          {loading || error ? '—' : value}
        </p>
        <p className="text-xs text-gray-500">
          {unit}
        </p>
      </div>)}
    </div>
    <div className="flex flex-col gap-3 @min-[900px]:flex-row @min-[900px]:items-center @min-[900px]:justify-between">
      <div className="flex w-full gap-1 rounded-xl border border-gray-200 bg-white p-1 text-sm @min-[900px]:w-auto">
        {['stock', ...(owner ? ['history'] : [])].map(t => <button
          key={t}
          onClick={() => setTab(t)}
          className={`flex-1 whitespace-nowrap rounded-lg px-4 py-2 @min-[900px]:flex-none ${tab === t ? 'bg-brand-soft font-semibold text-brand' : 'text-gray-500'}`}
        >
          {t === 'stock' ? 'Stok saat ini' : 'Riwayat mutasi'}
        </button>)}
      </div>
      <div className="grid grid-cols-2 gap-2 @min-[620px]:flex @min-[620px]:flex-wrap @min-[900px]:justify-end">
        {canWrite
          && <>
            <button
              className={button}
              disabled={loading || !!error}
              onClick={() => open('fry')}
            ><Flame size={16} /> Catat penggorengan</button>
            <button
              className={button}
              disabled={loading || !!error}
              onClick={() => open('production')}
            ><CookingPot size={16} /> Produksi perkedel</button>
          </>}
        {owner
          && <>
            <button
              className={button}
              disabled={loading || !!error}
              onClick={() => open('correction')}
            ><Pencil size={16} /> Koreksi stok</button>
            <button
              className={button}
              disabled={loading || !!error}
              onClick={() => setOpname(true)}
            ><ClipboardCheck size={16} /> Stock Opname</button>
          </>}
      </div>
    </div>
    {notice
      && <div
        role="status"
        className="flex items-center justify-between gap-3 rounded-lg bg-green-50 px-3 py-2 text-sm text-green-800"
      >
        <span>
          {notice}
        </span>
        <button
          type="button"
          aria-label="Tutup notifikasi"
          onClick={() => setNotice('')}
          className="shrink-0 rounded-md p-2 hover:bg-green-100"
        >
          <X size={18} />
        </button>
      </div>}
    {error
      && <p
        role="alert"
        className="rounded-lg bg-red-50 p-3 text-sm text-red-800"
      >{error} <button
        className="underline"
        onClick={reload}
      >Coba lagi</button></p>}
    {
      tab === 'history' && owner
        ? <StockMovementTable revision={revision} />
        : loading
          ? <p
            role="status"
            className="rounded-xl bg-white p-8 text-center text-gray-500"
          >Memuat persediaan…</p>
          : !error
          && <>
            <div className="grid gap-4 @min-[1180px]:grid-cols-[minmax(0,1fr)_320px]">
              <div className="order-2 min-w-0 space-y-3 @min-[1180px]:order-none">
                <div
                  className="flex w-full min-w-0 flex-nowrap gap-2 overflow-x-auto rounded-xl border border-gray-200 bg-white p-2 overscroll-x-contain [scrollbar-width:none] [&::-webkit-scrollbar]:hidden"
                >
                  {['all', ...Object.keys(categories)].map(c => <button
                    key={c}
                    onClick={() => {
                      setCat(c);
                      setPage(1);
                    }}
                    className={`shrink-0 whitespace-nowrap rounded-lg px-3 py-2 text-sm font-medium sm:px-4 ${cat === c ? 'bg-brand text-white' : 'text-gray-600 hover:bg-gray-100'}`}
                  >
                    {c === 'all' ? 'Semua' : categories[c]}
                  </button>)}
                </div>
                <div className="flex flex-col gap-3 @min-[600px]:flex-row">
                  <label className="flex min-w-0 flex-1 items-center gap-2 rounded-lg border border-gray-200 bg-white px-3">
                    <Search
                      size={17}
                      className="text-gray-400"
                    />
                    <input
                      aria-label="Cari produk"
                      className="min-w-0 flex-1 h-11 text-sm outline-none"
                      placeholder="Cari produk..."
                      value={search}
                      onChange={e => {
                        setSearch(e.target.value);
                        setPage(1);
                      }}
                    />
                  </label>
                  <div className="w-full @min-[600px]:w-48">
                    <InventorySelect
                      label="Filter status lokasi"
                      value={filter}
                      onChange={v => {
                        setFilter(v);
                        setPage(1);
                      }}
                      options={['all', 'Aman', 'Menipis', 'Habis', 'Belum diatur'].map(v => ({ value: v, label: v === 'all' ? 'Semua status' : v }))}
                    />
                  </div>
                </div>
                <div className="hidden overflow-x-auto rounded-xl border border-gray-200 bg-white @min-[760px]:block">
                  <table className="w-full text-left text-sm">
                    <thead className="bg-gray-100 text-xs text-gray-600">
                      <tr>
                        {['Item', 'Freezer', 'Etalase', 'Gudang', 'Status jual', 'Aksi'].map(h => <th
                          key={h}
                          className={`whitespace-nowrap p-3 font-medium ${['Freezer', 'Etalase', 'Gudang'].includes(h) ? 'text-right' : ''}`}
                        >
                          {h}
                        </th>)}
                      </tr>
                    </thead>
                    <tbody>
                      {shown.map(p => {
                        const s = selling(p); return <tr
                          key={p.id}
                          className="border-t border-gray-100"
                        >
                          <td className="min-w-[160px] p-3 font-medium">
                            {p.nama}
                            <span className="block text-xs text-gray-500">
                              {p.unit}
                            </span>
                          </td>
                          {(['freezer', 'etalase', 'gudang'] as const).map(l => <td
                            key={l}
                            className="p-3 text-right tabular-nums"
                          >
                            {getRows(p).find(r => r.location === l)?.qty ?? '—'}
                          </td>)}
                          <td className="p-3">
                            <span className={`whitespace-nowrap rounded-full px-2 py-1 text-xs ${s ? statusColor[status(s)] : 'bg-gray-100'}`}>
                              {s ? status(s) : 'Tidak diketahui'}
                            </span>
                          </td>
                          <td className="p-3">
                            <div className="flex items-center gap-1">
                              {canWrite
                                && <button
                                  className={button}
                                  onClick={() => open(actionFor(p), p.id)}
                                >
                                  {actionLabel(actionFor(p))}
                                </button>}
                              {owner
                                && <button
                                  title="Minimum stok"
                                  aria-label={`Minimum stok ${p.nama}`}
                                  className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-lg text-gray-500 hover:bg-gray-100"
                                  onClick={() => open('threshold', p.id)}
                                >
                                  <SlidersHorizontal size={16} />
                                </button>}
                            </div>
                          </td>
                        </tr>;
                      })}
                    </tbody>
                  </table>
                </div>
                <div className="grid gap-3 @min-[560px]:grid-cols-2 @min-[760px]:hidden">
                  {shown.map(p => <article
                    key={p.id}
                    className="rounded-xl border border-gray-200 bg-white p-4"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <h3 className="min-w-0 font-semibold">
                        {p.nama}
                      </h3>
                      <span className={`shrink-0 rounded-full px-2 py-1 text-xs ${selling(p) ? statusColor[status(selling(p)!)] : 'bg-gray-100'}`}>
                        {selling(p) ? status(selling(p)!) : 'Tidak diketahui'}
                      </span>
                    </div>
                    <div className="my-3 flex flex-wrap gap-5">
                      {getRows(p).map(s => <div key={s.location}>
                        <p className="text-xs text-gray-500">
                          {labels[s.location]}
                        </p>
                        <p className="text-lg font-bold">{s.qty} <span className="text-xs font-normal">
                          {p.unit}
                        </span></p>
                      </div>)}
                    </div>
                    <div className="flex items-center justify-end gap-2">
                      {canWrite
                        && <button
                          className={`${button} flex-1 text-brand`}
                          onClick={() => open(actionFor(p), p.id)}
                        >
                          {actionLabel(actionFor(p))}
                        </button>}
                      {owner
                        && <button
                          title="Minimum stok"
                          aria-label={`Minimum stok ${p.nama}`}
                          className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-lg text-gray-500 hover:bg-gray-100"
                          onClick={() => open('threshold', p.id)}
                        >
                          <SlidersHorizontal size={16} />
                        </button>}
                    </div>
                  </article>)}
                </div>
                {!visible.length && <p className="p-5 text-center text-sm text-gray-500">Tidak ada produk yang cocok.</p>}
                <Pagination
                  page={currentPage}
                  total={visible.length}
                  size={size}
                  onPage={setPage}
                  onSize={n => {
                    setSize(n);
                    setPage(1);
                  }}
                />
                <p className="text-xs text-gray-500">Filter status mencakup semua lokasi.</p>
              </div>
              <aside className="order-1 self-start rounded-xl border border-gray-200 bg-white p-4 @min-[1180px]:sticky @min-[1180px]:top-4 @min-[1180px]:order-none">
                <h2 className="font-semibold">Perlu tindakan</h2>
                {!alerts.length && <p className="mt-3 text-sm text-gray-500">Tidak ada stok menipis atau habis.</p>}
                <div className="mt-3 grid gap-2 @min-[640px]:grid-cols-3 @min-[1180px]:grid-cols-1">
                  {shownAlerts.map(s => {
                    const p = data.products.find(p => p.id === s.product_id)!; const a = s.location === 'freezer' ? 'in' : actionFor(p); return <div
                      key={`${s.product_id}-${s.location}`}
                      className={`space-y-2 rounded-lg border p-3 ${s.qty === 0 ? 'border-red-100 bg-red-50/50' : 'border-amber-200 bg-amber-50/60'}`}
                    >
                      <p className="text-sm font-medium">{s.nama} {status(s).toLowerCase()}</p>
                      <p className="text-xs text-gray-500">{labels[s.location]}: {s.qty} {p.unit} · Minimum: {s.min_stock ?? '—'}</p>
                      {canWrite
                        && <button
                          className={button}
                          onClick={() => open(a, p.id)}
                        >
                          {actionLabel(a)}
                        </button>}
                    </div>;
                  })}
                </div>
                <Pagination
                  page={ap}
                  total={alerts.length}
                  size={3}
                  onPage={setAlertPage}
                />
              </aside>
            </div>
          </>
    }
    {opname
      && <StockOpnameModal
        products={data.products}
        onClose={() => setOpname(false)}
        onLocked={reload}
      />}
    {modal
      && <StockModal
        action={modal.action}
        initialId={modal.id}
        products={data.products}
        stock={rows}
        onClose={() => setModal(null)}
        onSaved={() => {
          setModal(null);
          setNotice('Perubahan berhasil disimpan.');
          reload();
        }}
        onUncertain={reload}
      />}
  </section>;
}