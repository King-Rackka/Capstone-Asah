import Pagination from '../../components/ui/Pagination';
import InventorySelect from '../../components/ui/Select';
import { LoaderCircle, ArrowRight, ArrowLeftRight } from 'lucide-react';
import { useEffect, useState } from 'react';
import { getMovements, errorMessage } from './services/inventory.service';
import type { Movement } from './types/inventory.types';
import { labels } from './types/inventory.types';
const types: Record<string, string> = {
  masuk: 'Stok masuk',
  goreng: 'Penggorengan',
  jual: 'Penjualan',
  alokasi_perkedel: 'Alokasi perkedel',
  sisa_ke_perkedel: 'Sisa ke perkedel',
  produksi_perkedel: 'Produksi perkedel',
  koreksi: 'Koreksi'
};
const today = () => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jakarta', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
export default function StockMovementTable({ revision }: {
  revision: number;
}) {
  const [page, setPage] = useState(1); const [size, setSize] = useState(5); const [from, setFrom] = useState(today); const [to, setTo] = useState(today); const [type, setType] = useState(''); const [result, setResult] = useState<{
    key: string;
    rows: Movement[];
    error: string;
  } | null>(null); const key = JSON.stringify([from, to, type, revision]); useEffect(
    () => {
      if (!from || !to || from > to)
        return; const c = new AbortController(); getMovements(from, to, type, c.signal).then(rows => {
          if (!c.signal.aborted)
            setResult({ key, rows, error: '' });
        }).catch(e => {
          if (!c.signal.aborted)
            setResult({ key, rows: [], error: errorMessage(e) });
        }); return () => c.abort();
    },
    [from, to, type, key]
  ); const currentPage = Math.min(page, Math.max(1, Math.ceil((result?.rows.length ?? 0) / size))); const shown = result?.rows.slice((currentPage - 1) * size, currentPage * size) ?? []; const field = 'rounded-lg border border-gray-200 bg-white p-2 text-sm'; return <div className="@container min-w-0 space-y-4 rounded-xl border border-gray-200 bg-white p-4">
    <div className="flex flex-wrap gap-3">
      <label className="text-xs">Dari<input
        className={`${field} block`}
        type="date"
        value={from}
        onChange={e => {
          setFrom(e.target.value);
          setPage(1);
        }}
      /></label>
      <label className="text-xs">Sampai<input
        className={`${field} block`}
        type="date"
        value={to}
        onChange={e => {
          setTo(e.target.value);
          setPage(1);
        }}
      /></label>
      <div className="min-w-0 w-full space-y-1 text-xs sm:w-48">Jenis<InventorySelect
        label="Jenis mutasi"
        value={type}
        onChange={v => {
          setType(v);
          setPage(1);
        }}
        options={[{ value: '', label: 'Semua mutasi' }, ...Object.entries(types).map(([value, label]) => ({ value, label }))]}
      /></div>
    </div>
    {
      !from || !to || from > to
        ? <p role="alert">Rentang tanggal tidak valid.</p>
        : result?.key !== key
          ? <div
            role="status"
            className="flex justify-center gap-2 p-8 text-gray-500"
          ><LoaderCircle className="animate-spin text-brand" /> Memuat riwayat…</div>
          : result.error
            ? <p
              role="alert"
              className="text-red-700"
            >
              {result.error}
            </p>
            : <>
              <p className="flex items-center gap-2 text-xs text-gray-500 @min-[900px]:hidden"><ArrowLeftRight size={14} /> Geser tabel untuk melihat data lainnya</p>
              <div
                className="min-w-0 max-w-full overflow-x-auto rounded-xl border border-gray-200"
                tabIndex={0}
                role="region"
                aria-label="Tabel riwayat mutasi, dapat digeser horizontal"
              >
                <table className="w-full min-w-[900px] table-auto text-left text-sm">
                  <thead className="bg-gray-100 text-gray-600">
                    <tr>
                      {['Waktu (WIB)', 'Produk', 'Jenis', 'Asal → Tujuan', 'Jumlah', 'Keterangan', 'Petugas'].map((h, i) => <th
                        className={`whitespace-nowrap px-3 py-3 text-xs font-medium ${i === 4 ? 'w-[8%] text-center' : i === 0 ? 'w-[15%]' : i === 3 ? 'w-[18%]' : ''}`}
                        key={h}
                      >
                        {h}
                      </th>)}
                    </tr>
                  </thead>
                  <tbody>
                    {shown.map(r => <tr
                      key={r.id}
                      className="border-t border-gray-100 align-top hover:bg-gray-50"
                    >
                      <td className="whitespace-nowrap p-3">
                        <MovementTime row={r} />
                      </td>
                      <td className="whitespace-nowrap p-3 font-medium">
                        {productName(r)}
                      </td>
                      <td className="p-3">
                        <MovementBadge row={r} />
                      </td>
                      <td className="p-3">
                        <MovementRoute row={r} />
                      </td>
                      <td className="p-3 text-center font-semibold tabular-nums">
                        {r.qty}
                      </td>
                      <td className="min-w-[140px] max-w-[240px] break-words p-3 text-gray-600">
                        {description(r)}
                      </td>
                      <td className="whitespace-nowrap p-3">
                        {actor(r)}
                      </td>
                    </tr>)}
                  </tbody>
                </table>
              </div>
              {!result.rows.length && <p className="text-center text-sm text-gray-500">Belum ada mutasi pada periode ini.</p>}
              <Pagination
                page={currentPage}
                total={result.rows.length}
                size={size}
                onPage={setPage}
                onSize={n => {
                  setSize(n);
                  setPage(1);
                }}
              />
              <p className="text-xs text-gray-500">{result.rows.length} mutasi · API menampilkan maksimal 200 catatan. Persempit tanggal jika diperlukan.</p>
            </>
    }
  </div>;
}
function productName(r: Movement) {
  return (Array.isArray(r.products) ? r.products[0]?.nama : r.products?.nama) ?? 'Produk tidak tersedia';
}
function actor(r: Movement) {
  return r.petugas_nama?.trim() || 'Nama tidak tersedia';
}
function description(r: Movement) {
  return [r.reason, r.note].filter(Boolean).join(' · ') || '—';
}
function MovementTime({ row: r }: {
  row: Movement;
}) {
  const d = new Date(r.created_at); return <>
    <span className="block">
      {d.toLocaleDateString('id-ID', { timeZone: 'Asia/Jakarta', day: '2-digit', month: 'short', year: 'numeric' })}
    </span>
    <span className="block text-xs text-gray-500">{d.toLocaleTimeString('id-ID', { timeZone: 'Asia/Jakarta', hour: '2-digit', minute: '2-digit', second: '2-digit' })} WIB</span>
  </>;
}
function MovementRoute({ row: r }: {
  row: Movement;
}) {
  return <div className="flex items-center gap-1 whitespace-nowrap text-xs">
    <span>
      {r.from_location ? labels[r.from_location] : '—'}
    </span>
    <ArrowRight
      size={13}
      className="shrink-0 text-gray-400"
    />
    <span>
      {r.to_location ? labels[r.to_location] : '—'}
    </span>
  </div>;
}
function MovementBadge({ row: r }: {
  row: Movement;
}) {
  const color = r.type === 'masuk' || r.type === 'produksi_perkedel'
    ? 'bg-green-50 text-green-700'
    : r.type === 'goreng'
      ? 'bg-amber-50 text-amber-700'
      : r.type === 'jual' ? 'bg-blue-50 text-blue-700' : 'bg-brand-soft text-brand'; return <span className={`inline-block whitespace-nowrap rounded-md px-2 py-1 text-xs font-medium ${color}`}>
        {types[r.type] ?? r.type}
      </span>;
}
