import { useState } from 'react';
import Pagination from '../../components/ui/Pagination';

import {
  Package,
  Pencil,
  PackageOpen,
} from 'lucide-react';

import { formatRupiah } from './types/menu.types';

import type {
  MenuPackage,
} from './types/menu.types';

interface PackageListProps {
  packages: MenuPackage[];
  onEdit: (item: MenuPackage) => void;
}

export default function PackageList({
  packages,
  onEdit,
}: PackageListProps) {
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(3);
  const currentPage = Math.min(page, Math.max(1, Math.ceil(packages.length / size)));
  const visiblePackages = packages.slice((currentPage - 1) * size, currentPage * size);
  return (
    <section className="
      min-w-0 self-start overflow-hidden
      rounded-xl border border-gray-200 bg-white
    ">
      {/* Header */}
      <div className="
        flex items-center justify-between gap-3
        border-b border-gray-100 px-4 py-4
      ">
        <h2 className="font-semibold text-gray-900">
          Daftar Paket
        </h2>

        <span className="text-xs text-gray-500">
          {packages.length} paket
        </span>
      </div>

      {/* Package list */}
      <div className="space-y-3 p-3">
        {packages.length === 0 ? (
          <div className="
            flex flex-col items-center
            px-4 py-12 text-center
          ">
            <PackageOpen
              size={38}
              className="mb-3 text-gray-300"
            />

            <p className="text-sm font-medium text-gray-600">
              Belum ada paket
            </p>
          </div>
        ) : (
          visiblePackages.map((item) => {
            const hasInactiveComponent =
              item.items.some(
                (component) =>
                  !component.product.is_active,
              );

            const allUntracked =
              item.items.length > 0 &&
              item.items.every(
                (component) =>
                  !component.product.track_stock,
              );

            const isAvailable =
              item.items.length > 0 &&
              item.is_active &&
              !hasInactiveComponent &&
              (allUntracked ||
                (item.kapasitas !== null &&
                  item.kapasitas > 0));

            const statusLabel = !item.is_active
              ? 'Nonaktif'
              : hasInactiveComponent
                ? 'Tidak tersedia'
                : item.items.length === 0
                  ? 'Belum ada komponen'
                  : allUntracked
                    ? 'Tersedia'
                    : item.kapasitas === null
                      ? 'Stok belum diketahui'
                      : item.kapasitas > 0
                        ? `${item.kapasitas} paket tersedia`
                        : 'Habis';

            return (
              <article
                key={item.id}
                className="
                  rounded-xl border border-gray-200
                  p-3 transition-colors
                  hover:border-brand/30
                "
              >
                <div className="
                  flex items-start gap-3
                ">
                  {/* Icon */}
                  <div className="
                    flex h-10 w-10 shrink-0
                    items-center justify-center
                    rounded-lg bg-brand-soft text-brand
                  ">
                    <Package
                      size={21}
                      strokeWidth={1.8}
                    />
                  </div>

                  {/* Name and components */}
                  <div className="min-w-0 flex-1">
                    <h3 className="
                      break-words text-sm font-semibold
                      text-gray-800
                    ">
                      {item.nama}
                    </h3>

                    <p className="
                      mt-1 text-xs leading-relaxed
                      text-gray-500
                    ">
                      {item.items
                        .map(
                          (component) =>
                            `${component.qty}× ${component.product.nama}`,
                        )
                        .join(' + ')}
                    </p>
                  </div>

                  {/* Edit button */}
                  <button
                    type="button"
                    onClick={() => onEdit(item)}
                    aria-label={`Edit ${item.nama}`}
                    className="
                      flex h-11 w-11 shrink-0
                      items-center justify-center
                      rounded-lg border border-gray-200
                      text-brand hover:bg-brand-soft
                    "
                  >
                    <Pencil size={14} />
                  </button>
                </div>

                {/* Price and availability */}
                <div className="
                  mt-3 flex flex-wrap items-center
                  justify-between gap-2
                  border-t border-gray-100 pt-3
                ">
                  <p className="
                    text-sm font-bold text-brand
                  ">
                    {formatRupiah(item.harga)}
                  </p>

                  <span
                    className={`
                      rounded-full px-2 py-1
                      text-[11px] font-medium
                      ${
                        !item.is_active
                          ? 'bg-gray-100 text-gray-500'
                          : isAvailable
                            ? 'bg-green-50 text-green-700'
                            : item.kapasitas === null &&
                                !hasInactiveComponent
                              ? 'bg-gray-100 text-gray-500'
                              : 'bg-red-50 text-red-600'
                      }
                    `}
                  >
                    {statusLabel}
                  </span>
                </div>
              </article>
            );
          })
        )}
      </div>
      {packages.length > 0 && <Pagination page={currentPage} total={packages.length}
        size={size} onPage={setPage} sizeOptions={[3, 5, 10]}
        onSize={n => { setSize(n); setPage(1); }} />}
    </section>
  );
}