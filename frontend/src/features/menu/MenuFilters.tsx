import { useEffect, useId, useRef, useState } from 'react';
import { Search, ChevronDown, Check } from 'lucide-react';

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
  const [open, setOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const panelId = useId();

  useEffect(() => {
    if (!open) return;
    function handleOutside(event: PointerEvent) {
      if (!dropdownRef.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    function handleEscape(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setOpen(false);
        triggerRef.current?.focus();
      }
    }
    document.addEventListener('pointerdown', handleOutside);
    document.addEventListener('keydown', handleEscape);
    return () => {
      document.removeEventListener('pointerdown', handleOutside);
      document.removeEventListener('keydown', handleEscape);
    };
  }, [open]);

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
        flex min-w-0 flex-col gap-3 sm:flex-row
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

        <div ref={dropdownRef} className="relative w-full min-w-0 sm:w-52 sm:shrink-0">
          <button
            ref={triggerRef}
            type="button"
            aria-label={`Filter status menu: ${status === 'all' ? 'Semua status' : STATUS_LABELS[status]}`}
            aria-expanded={open}
            aria-controls={open ? panelId : undefined}
            onClick={() => setOpen((previous) => !previous)}
            className="flex h-11 w-full items-center justify-between gap-2 rounded-lg border border-gray-200 bg-white px-3 text-left text-sm text-gray-600 focus-visible:outline-2 focus-visible:outline-brand"
          >
            <span className="truncate">{status === 'all' ? 'Semua status' : STATUS_LABELS[status]}</span>
            <ChevronDown size={16} className={`shrink-0 transition-transform ${open ? 'rotate-180' : ''}`} />
          </button>
          {open && (
            <div id={panelId} role="group" aria-label="Pilihan status menu" className="absolute inset-x-0 top-full z-30 mt-1 max-h-64 overflow-y-auto rounded-lg border border-gray-200 bg-white p-1 shadow-lg">
              {statuses.map((item) => (
                <button
                  key={item.value}
                  type="button"
                  aria-pressed={status === item.value}
                  onClick={() => {
                    onStatusChange(item.value);
                    setOpen(false);
                    triggerRef.current?.focus();
                  }}
                  className={`flex min-h-10 w-full items-center justify-between gap-2 rounded-md px-3 py-2 text-left text-sm focus-visible:outline-2 focus-visible:outline-brand ${status === item.value ? 'bg-brand-soft font-medium text-brand' : 'text-gray-700 hover:bg-gray-50'}`}
                >
                  <span>{item.label}</span>
                  {status === item.value && <Check size={16} className="shrink-0" />}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}