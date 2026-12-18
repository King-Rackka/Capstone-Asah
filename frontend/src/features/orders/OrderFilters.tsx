import { Search } from 'lucide-react';
import Select from '../../components/ui/Select';
import { PRODUCT_CATEGORY_LABELS } from '../menu/types/menu.types';
import type { ProductCategory } from '../menu/types/menu.types';
export type CatalogCategory = 'all' | ProductCategory;
export type CatalogSort = 'asc' | 'desc' | 'priceAsc' | 'priceDesc';
export default function OrderFilters({ search, category, sort, onSearch, onCategory, onSort }: {
  search: string;
  category: CatalogCategory;
  sort: CatalogSort;
  onSearch: (v: string) => void;
  onCategory: (v: CatalogCategory) => void;
  onSort: (v: CatalogSort) => void;
}) {
  const categories = [['all', 'Semua'], ...Object.entries(PRODUCT_CATEGORY_LABELS)];
  return <div className="space-y-3">
    <div className="flex flex-wrap gap-2">
      <label className="flex h-11 min-w-[150px] flex-1 items-center gap-2 rounded-lg border border-gray-200 px-3">
        <Search
          size={16}
          className="text-gray-400"
        />
        <input
          aria-label="Cari menu"
          placeholder="Cari menu"
          value={search}
          onChange={e => onSearch(e.target.value)}
          className="w-full min-w-0 text-sm outline-none"
        />
      </label>
      <div className="w-[150px]">
        <Select
          label="Urutkan menu"
          value={sort}
          onChange={v => onSort(v as CatalogSort)}
          options={[{ value: 'asc', label: 'Nama A–Z' }, { value: 'desc', label: 'Nama Z–A' }, { value: 'priceAsc', label: 'Harga terendah' }, { value: 'priceDesc', label: 'Harga tertinggi' }]}
        />
      </div>
    </div>
    <div className="flex gap-2 overflow-x-auto pb-1">
      {categories.map(([value, label]) => <button
        type="button"
        key={value}
        onClick={() => onCategory(value as CatalogCategory)}
        className={`min-h-11 shrink-0 rounded-lg border px-3 py-2 text-xs font-semibold ${category === value ? 'border-brand bg-brand text-white' : 'border-gray-200 bg-white text-gray-600'}`}
      >
        {label}
      </button>)}
    </div>
  </div>;
}
