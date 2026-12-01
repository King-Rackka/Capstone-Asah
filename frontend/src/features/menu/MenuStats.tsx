import {
  Utensils,
  CircleCheck,
  TriangleAlert,
  PackageX,
} from 'lucide-react';

import type {
  MenuStatistics,
} from './types/menu.types';

interface MenuStatsProps {
  stats: MenuStatistics;
}

export default function MenuStats({
  stats,
}: MenuStatsProps) {
  const cards = [
    {
      label: 'Total Menu',
      value: stats.total,
      icon: Utensils,
      color: 'text-brand',
      background: 'bg-brand-soft',
    },
    {
      label: 'Tersedia',
      value: stats.available,
      icon: CircleCheck,
      color: 'text-green-700',
      background: 'bg-green-100',
    },
    {
      label: 'Stok Menipis',
      value: stats.lowStock,
      icon: TriangleAlert,
      color: 'text-amber-600',
      background: 'bg-amber-100',
    },
    {
      label: 'Menu Habis',
      value: stats.outOfStock,
      icon: PackageX,
      color: 'text-red-600',
      background: 'bg-red-100',
    },
  ];

  return (
    <div className="
      grid grid-cols-2 gap-3
      @min-[850px]:grid-cols-4
    ">
      {cards.map((card) => (
        <article
          key={card.label}
          className="
            min-w-0 rounded-xl border border-gray-200
            bg-white p-3 sm:p-4
          "
        >
          <div className="
            flex items-center justify-between gap-2
          ">
            <p className="
              text-xs font-medium text-gray-500
              sm:text-sm
            ">
              {card.label}
            </p>

            <div className={`
              flex h-9 w-9 shrink-0 items-center
              justify-center rounded-lg
              ${card.background} ${card.color}
            `}>
              <card.icon size={19} strokeWidth={1.8} />
            </div>
          </div>

          <p className={`
            mt-2 text-2xl font-bold tabular-nums
            sm:text-3xl ${card.color}
          `}>
            {card.value}
          </p>

          <p className="mt-1 text-xs text-gray-400">
            Produk menu
          </p>
        </article>
      ))}
    </div>
  );
}