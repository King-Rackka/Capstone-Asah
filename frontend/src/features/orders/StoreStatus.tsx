import { Store } from 'lucide-react';
import type { StoreCurrent } from './types/orders.types';
export default function StoreStatus({ data, onAction, disabled }: {
  data: StoreCurrent | null;
  onAction: () => void;
  disabled: boolean;
}) {
  const open = data?.sesi?.status === 'open';
  const overdue = !!data?.sesi_tertunda;
  return <div className="space-y-3 rounded-xl border border-gray-200 bg-white p-3">
    <div className="flex items-center justify-between gap-2">
      <div className="flex min-w-0 items-center gap-2 sm:gap-3">
        <Store
          size={20}
          className="shrink-0 text-brand"
        />
        <div className="min-w-0">
          <p className="text-xs font-semibold sm:text-sm">Operasional toko</p>
          <p className="text-[10px] text-gray-500 sm:text-xs">
            {data?.business_date ?? '—'}
          </p>
        </div>
      </div>
      <div className="flex shrink-0 items-center gap-1.5 sm:gap-2">
        <span
          className={`whitespace-nowrap rounded-full px-2 py-1 text-[10px] font-semibold sm:text-xs ${overdue ? 'bg-amber-100 text-amber-800' : open ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-600'}`}
        >
          {overdue
            ? 'Sesi tertunda'
            : !data ? 'Belum diketahui' : open ? 'Toko buka' : data.sesi ? 'Toko tutup' : 'Belum buka'}
        </span>
        {data && !overdue
          && <button
            type="button"
            disabled={disabled}
            onClick={onAction}
            className="whitespace-nowrap rounded-lg bg-brand px-2 py-2 text-[10px] font-semibold text-white disabled:opacity-50 sm:px-3 sm:text-xs"
          >
            {open ? 'Tutup toko' : data.sesi ? 'Buka ulang' : 'Buka toko'}
          </button>}
      </div>
    </div>
    {overdue
      && <>
        <div className="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
          <p className="font-semibold">Sesi sebelumnya belum ditutup</p>
          <p>Sesi tanggal {data?.sesi?.business_date} masih terbuka. Selesaikan transaksi draft pada daftar pesanan dan periksa stok fisik sebelum menutup sesi.</p>
        </div>
        <button
          type="button"
          disabled={disabled}
          onClick={onAction}
          className="w-full rounded-lg bg-brand p-2 text-sm font-semibold text-white disabled:opacity-50"
        >Selesaikan sesi sebelumnya</button>
      </>}
  </div>;
}
