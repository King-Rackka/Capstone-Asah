import { useState } from 'react';
import { MoreVertical, Search } from 'lucide-react';
import Pagination from '../../components/ui/Pagination';
import { formatRupiah, getOrderStatus, ORDER_STATUS_LABELS, wibDate } from './orders.utils';
import type { TransactionHistoryItem, OrderDisplayStatus } from './types/orders.types';
// Konsumen selalu import dari file ini sendiri; tidak diekspor agar fast refresh tetap sah.
const statusColor: Record<OrderDisplayStatus, string> = {
  pending: 'bg-brand-soft text-brand',
  failed: 'bg-amber-50 text-amber-800',
  confirmed: 'bg-green-50 text-green-700',
  cancelled: 'bg-red-50 text-red-700',
  unknown: 'bg-gray-100 text-gray-600'
};
const VOID_CLOSED_HINT = 'Sesi tanggal transaksi ini sudah ditutup — pembatalan hanya melalui laporan owner.';
type Props = {
  rows: TransactionHistoryItem[];
  history: TransactionHistoryItem[];
  names: Map<string, string>;
  filter: OrderDisplayStatus | 'all';
  search: string;
  page: number;
  size: number;
  disabled: boolean;
  owner: boolean;
  activeBusinessDate: string;
  onFilter: (v: OrderDisplayStatus | 'all') => void;
  onSearch: (v: string) => void;
  onPage: (v: number) => void;
  onSize: (v: number) => void;
  onDetail: (t: TransactionHistoryItem) => void;
  onPay: (t: TransactionHistoryItem) => void;
  onVoid: (t: TransactionHistoryItem, ojol: boolean) => void;
  onLoss: (t: TransactionHistoryItem) => void;
};
export default function TransactionHistory(p: Props) {
  const [menu, setMenu] = useState<string | null>(null);
  const button = 'rounded-lg border border-gray-200 px-3 py-2 text-xs font-medium disabled:opacity-50';
  const time = (t: TransactionHistoryItem) => new Date(t.created_at).toLocaleTimeString('id-ID', { timeZone: 'Asia/Jakarta', hour: '2-digit', minute: '2-digit' });
  const items = (t: TransactionHistoryItem) => t.transaction_items.filter(i => !i.parent_item_id).map(i => `${p.names.get(i.product_id) ?? i.product_id.slice(0, 8)} × ${i.qty}`).join(', ');
  function actions(t: TransactionHistoryItem) {
    const s = getOrderStatus(t); const payable = s === 'pending' || s === 'failed'; const cancellable = t.status === 'draft' || t.status === 'confirmed'; const sessionClosed = cancellable && wibDate(new Date(t.created_at)) !== p.activeBusinessDate; const loss = p.owner && t.status === 'cancelled' && t.loss_bearer === 'kasir' && Number(t.loss_amount) > 0 && !t.loss_settled_at; const extra = cancellable || loss || payable; return <div className="relative flex items-center gap-2">
      <button
        type="button"
        disabled={p.disabled && payable}
        onClick={() => {
          setMenu(null); if (payable)
            p.onPay(t);
          else
            p.onDetail(t);
        }}
        className={`${button} flex-1 whitespace-nowrap ${payable ? 'bg-brand text-white' : 'bg-white'}`}
      >
        {s === 'failed' ? 'Ganti tunai' : s === 'pending' ? 'Konfirmasi bayar' : 'Detail'}
      </button>
      {extra
        && <>
          <button
            type="button"
            aria-label="Aksi lainnya"
            aria-expanded={menu === t.id}
            onClick={() => setMenu(menu === t.id ? null : t.id)}
            className={button}
          >
            <MoreVertical size={16} />
          </button>
          {menu === t.id
            && <>
              <button
                type="button"
                aria-label="Tutup menu aksi"
                className="fixed inset-0 z-20 cursor-default"
                onClick={() => setMenu(null)}
              />
              <div className="absolute right-0 top-full z-30 mt-1 w-48 rounded-lg border border-gray-200 bg-white p-1 shadow-lg">
                {payable
                  && <button
                    className="block w-full rounded p-2 text-left text-xs hover:bg-gray-50"
                    onClick={() => {
                      setMenu(null);
                      p.onDetail(t);
                    }}
                  >Detail transaksi</button>}
                {cancellable
                  && <button
                    disabled={p.disabled || sessionClosed}
                    title={sessionClosed ? VOID_CLOSED_HINT : undefined}
                    className="block w-full rounded p-2 text-left text-xs text-red-700 hover:bg-red-50 disabled:opacity-50"
                    onClick={() => {
                      setMenu(null);
                      p.onVoid(t, t.channel === 'ojol');
                    }}
                  >
                    {t.channel === 'ojol' ? 'Batalkan pesanan Ojol' : 'Batalkan transaksi'}
                  </button>}
                {loss
                  && <button
                    disabled={p.disabled}
                    className="block w-full rounded p-2 text-left text-xs hover:bg-gray-50 disabled:opacity-50"
                    onClick={() => {
                      setMenu(null);
                      p.onLoss(t);
                    }}
                  >Lunasi kerugian</button>}
              </div>
            </>}
        </>}
    </div>;
  }
  const shown = p.history.slice((p.page - 1) * p.size, p.page * p.size);
  const badge = (t: TransactionHistoryItem) => <span className={`inline-block rounded-full px-2 py-1 text-xs ${statusColor[getOrderStatus(t)]}`}>
    {ORDER_STATUS_LABELS[getOrderStatus(t)]}
  </span>;
  return <div className="@container space-y-3">
    <header className="flex flex-wrap items-center justify-between gap-2">
      <div>
        <p className="text-xs font-bold uppercase text-brand">Daftar pesanan</p>
        <h2 className="font-bold">Pantau transaksi hari ini</h2>
      </div>
      <label className="flex w-full items-center gap-2 rounded-lg border border-gray-200 px-3 py-2 @min-[600px]:w-auto">
        <Search
          size={16}
          className="text-gray-400"
        />
        <input
          aria-label="Cari transaksi"
          value={p.search}
          onChange={e => {
            setMenu(null);
            p.onSearch(e.target.value);
          }}
          placeholder="Cari ID / menu"
          className="min-w-0 w-full text-sm outline-none"
        />
      </label>
    </header>
    <div className="flex gap-2 overflow-x-auto">
      {(['all', 'pending', 'failed', 'confirmed', 'cancelled', 'unknown'] as const).filter(s => s !== 'unknown' || p.filter === s || p.rows.some(t => getOrderStatus(t) === s)).map(s => <button
        key={s}
        type="button"
        onClick={() => {
          setMenu(null);
          p.onFilter(s);
        }}
        className={`shrink-0 rounded-lg border px-3 py-2 text-xs ${p.filter === s ? 'border-brand bg-brand text-white' : 'border-gray-200'}`}
      >{s === 'all' ? 'Semua' : s === 'failed' ? 'Gagal' : ORDER_STATUS_LABELS[s]} <span className="block @min-[600px]:inline">
          {s === 'all' ? p.rows.length : p.rows.filter(t => getOrderStatus(t) === s).length}
        </span></button>)}
    </div>
    <div className="hidden @min-[850px]:block">
      <table className="w-full table-fixed text-left text-sm">
        <thead className="bg-gray-50 text-xs text-gray-500">
          <tr>
            {['ID', 'Waktu', 'Item', 'Total', 'Bayar', 'Status', 'Aksi'].map((s, i) => <th
              key={s}
              className={`p-2 ${['w-[10%]', 'w-[8%]', 'w-[25%]', 'w-[13%]', 'w-[8%]', 'w-[15%]', 'w-[21%]'][i]}`}
            >
              {s}
            </th>)}
          </tr>
        </thead>
        <tbody>
          {shown.map(t => <tr
            key={t.id}
            className="border-b border-gray-100"
          >
            <td
              className="p-2 font-mono text-xs"
              title={t.id}
            >
              {t.id.slice(0, 8)}
            </td>
            <td className="p-2">
              {time(t)}
            </td>
            <td className="p-2">
              <p
                className="truncate"
                title={items(t)}
              >
                {items(t)}
              </p>
            </td>
            <td className="p-2 font-semibold">
              {formatRupiah(Number(t.total))}
            </td>
            <td className="p-2">
              {t.payment_method === 'qr' ? 'QRIS' : 'Tunai'}
            </td>
            <td className="p-2">
              {badge(t)}
            </td>
            <td className="p-2">
              {actions(t)}
            </td>
          </tr>)}
        </tbody>
      </table>
    </div>
    <div className="space-y-3 @min-[850px]:hidden">
      {shown.map(t => <article
        key={t.id}
        className="space-y-3 rounded-xl border border-gray-200 p-3"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-xs">
            <strong>#{t.id.slice(0, 8)}</strong>
            <span className="text-gray-500">
              {time(t)}
            </span>
          </div>
          {badge(t)}
        </div>
        <p className="line-clamp-2 text-sm">
          {items(t)}
        </p>
        <div className="flex justify-between text-sm">
          <strong>
            {formatRupiah(Number(t.total))}
          </strong>
          <span className="text-gray-500">
            {t.payment_method === 'qr' ? 'QRIS' : 'Tunai'}
          </span>
        </div>
        <div className="border-t border-gray-200 pt-3">
          {actions(t)}
        </div>
      </article>)}
    </div>
    {!shown.length && <p className="py-5 text-center text-sm text-gray-500">Belum ada transaksi yang cocok.</p>}
    <Pagination
      page={p.page}
      total={p.history.length}
      size={p.size}
      onPage={v => {
        setMenu(null);
        p.onPage(v);
      }}
      onSize={v => {
        setMenu(null);
        p.onSize(v);
      }}
    />
  </div>;
}
