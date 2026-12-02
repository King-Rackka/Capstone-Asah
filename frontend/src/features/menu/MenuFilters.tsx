import { Search } from 'lucide-react';
import InventorySelect from '../inventory/InventorySelect';
import { sortOptions } from './menu.sort';
import type { MenuSort } from './menu.sort';

import {
  CATEGORY_LABELS,
  STATUS_LABELS,
} from './types/menu.types';

import type {
  MenuCategory,
  MenuStatus,
} from './types/menu.types';

interface MenuFiltersProps {
  category: MenuCategory | 'all';
  search: string;
  sort: MenuSort;
  onSortChange: (value: MenuSort) => void;
  status: MenuStatus | 'all';

  onCategoryChange: (
    value: MenuCategory | 'all'
  ) => void;

  onSearchChange: (value: string) => void;

  onStatusChange: (
    value: MenuStatus | 'all'
  ) => void;
}

export default function MenuFilters({
  category,
  search,
  status,
  sort,
  onSortChange,
  onCategoryChange,
  onSearchChange,
  onStatusChange,
}: MenuFiltersProps) {
  const statuses = [
    { value: 'all' as const, label: 'Semua status' },
    ...Object.entries(STATUS_LABELS).map(([value, label]) => ({
      value: value as MenuStatus,
      label,
    })),
  ];

  const categories = [
    { value: 'all' as const, label: 'Semua' },
    ...Object.entries(CATEGORY_LABELS).map(
      ([value, label]) => ({
        value: value as MenuCategory,
        label,
      }),
    ),
  ];

  return (
    <div className="w-full min-w-0 max-w-full space-y-3">
      {/* Filter kategori */}
      <div className="
        flex w-full min-w-0 max-w-full flex-nowrap gap-2 overflow-x-auto rounded-xl
        border border-gray-200 bg-white p-2
        overscroll-x-contain [scrollbar-width:none]
        [&::-webkit-scrollbar]:hidden
      ">
        {categories.map((item) => (
          <button
            key={item.value}
            type="button"
            aria-pressed={category === item.value}
            onClick={() => onCategoryChange(item.value)}
            className={`
              shrink-0 whitespace-nowrap rounded-lg
              px-3 py-2 text-sm font-medium sm:px-4
              transition-colors
              ${
                category === item.value
                  ? 'bg-brand text-white'
                  : 'text-gray-600 hover:bg-gray-100'
              }
            `}
          >
            {item.label}
          </button>
        ))}
      </div>

      {/* Pencarian dan filter status */}
      <div className="
        flex min-w-0 flex-col gap-3 @min-[640px]:flex-row
      ">
        <div className="relative min-w-0 flex-1">
          <Search
            size={18}
            className="
              absolute left-3 top-1/2
              -translate-y-1/2 text-gray-400
            "
          />

          <input
            type="search"
            aria-label="Cari nama menu"
            value={search}
            onChange={(event) =>
              onSearchChange(event.target.value)
            }
            placeholder="Cari nama menu..."
            className="
              h-11 w-full rounded-lg border
              border-gray-200 bg-white pl-10 pr-3
              text-sm outline-none
              focus:border-brand focus:ring-2
              focus:ring-brand/10
            "
          />
        </div>

        <div className="grid min-w-0 grid-cols-1 gap-3 min-[420px]:grid-cols-2 @min-[640px]:w-[360px] @min-[640px]:shrink-0">
          <InventorySelect label="Filter status menu" value={status} options={statuses}
            onChange={value => onStatusChange(value as MenuStatus | 'all')} />
          <InventorySelect label="Urutkan menu dan paket" value={sort} options={sortOptions}
            onChange={value => onSortChange(value as MenuSort)} />
        </div>
      </div>
    </div>
  );
}