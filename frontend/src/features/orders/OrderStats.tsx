import { Clock, CheckCircle2, XCircle, AlertCircle } from 'lucide-react';
import { getOrderStatus, ORDER_STATUS_LABELS } from './orders.utils';
import type { TransactionHistoryItem, OrderDisplayStatus } from './types/orders.types';
export default function OrderStats({ rows, onFilter, active, unavailable }: {
  rows: TransactionHistoryItem[];
  active: OrderDisplayStatus | 'all';
  unavailable: boolean;
  onFilter: (status: OrderDisplayStatus) => void;
}) {
  const cards = [{ status: 'pending', Icon: Clock, color: 'bg-brand-soft text-brand' }, { status: 'failed', Icon: AlertCircle, color: 'bg-amber-100 text-amber-700' }, { status: 'confirmed', Icon: CheckCircle2, color: 'bg-green-100 text-green-700' }, { status: 'cancelled', Icon: XCircle, color: 'bg-red-100 text-red-700' }] as const;
  return <div className="grid grid-cols-2 gap-3 @min-[850px]:grid-cols-4">
    {cards.map(({ status, Icon, color }) => <button
      type="button"
      key={status}
      onClick={() => onFilter(status)}
      className={`rounded-xl border bg-white p-4 text-left ${active === status ? 'border-brand' : 'border-gray-200 hover:border-gray-300'}`}
      aria-pressed={active === status}
    >
      <div className="flex items-center justify-between gap-1">
        <span className="text-xs text-gray-500">
          {ORDER_STATUS_LABELS[status]}
        </span>
        <span className={`flex h-9 w-9 items-center justify-center rounded-lg ${color}`}>
          <Icon
            size={19}
            strokeWidth={1.8}
          />
        </span>
      </div>
      <p className={`mt-2 text-2xl font-bold tabular-nums sm:text-3xl ${color.split(' ')[1]}`}>
        {unavailable ? '—' : rows.filter(row => getOrderStatus(row) === status).length}
      </p>
      <p className="text-xs text-gray-500">Pilih untuk menyaring daftar</p>
    </button>)}
  </div>;
}
