import { Search } from 'lucide-react';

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
  onCategoryChange,
  onSearchChange,
  onStatusChange,
}: MenuFiltersProps) {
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
    <div className="space-y-3">
      {/* Filter kategori */}
      <div className="
        flex gap-2 overflow-x-auto rounded-xl
        border border-gray-200 bg-white p-2
        [scrollbar-width:thin]
      ">
        {categories.map((item) => (
          <button
            key={item.value}
            type="button"
            aria-pressed={category === item.value}
            onClick={() => onCategoryChange(item.value)}
            className={`
              shrink-0 whitespace-nowrap rounded-lg
              px-4 py-2 text-sm font-medium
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
        flex flex-col gap-3 sm:flex-row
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

        <select
          aria-label="Filter status menu"
          value={status}
          onChange={(event) =>
            onStatusChange(
              event.target.value as MenuStatus | 'all',
            )
          }
          className="
            h-11 w-full rounded-lg border
            border-gray-200 bg-white px-3
            text-sm text-gray-600 outline-none
            focus:border-brand sm:w-48
          "
        >
          <option value="all">Semua status</option>

          {Object.entries(STATUS_LABELS).map(
            ([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ),
          )}
        </select>
      </div>
    </div>
  );
}