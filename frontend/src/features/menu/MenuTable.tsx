import { useState } from 'react';
import Pagination from '../../components/ui/Pagination';

import {
  Pencil,
  SearchX,
} from 'lucide-react';

import {
  CATEGORY_LABELS,
  STATUS_LABELS,
  LOCATION_LABELS,
  formatRupiah,
  getMenuStatus,
} from './types/menu.types';

import type {
  MenuProduct,
  MenuStatus,
} from './types/menu.types';

interface MenuTableProps {
  products: MenuProduct[];
  onEdit: (product: MenuProduct) => void;
}


const STATUS_STYLES: Record<MenuStatus, string> = {
  available: 'bg-green-50 text-green-700',
  low_stock: 'bg-amber-50 text-amber-700',
  out_of_stock: 'bg-red-50 text-red-600',
  inactive: 'bg-gray-100 text-gray-500',
  unknown: 'bg-gray-100 text-gray-500',
};

function StatusBadge({
  product,
}: {
  product: MenuProduct;
}) {
  const status = getMenuStatus(product);

  return (
    <span
      className={`
        inline-flex whitespace-nowrap rounded-full
        px-2.5 py-1 text-xs font-medium
        ${STATUS_STYLES[status]}
      `}
    >
      {STATUS_LABELS[status]}
    </span>
  );
}

export default function MenuTable({
  products,
  onEdit,
}: MenuTableProps) {
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(5);

  const totalPages = Math.max(
    1,
    Math.ceil(products.length / size),
  );

  const currentPage = Math.min(page, totalPages);

  const startIndex =
    (currentPage - 1) * size;

  const visibleProducts = products.slice(
    startIndex,
    startIndex + size,
  );

  return (
    <section className="
      min-w-0 self-start overflow-hidden rounded-xl
      border border-gray-200 bg-white
    ">
      {/* Header */}
      <div className="
        flex items-center justify-between
        gap-3 border-b border-gray-100
        px-4 py-4
      ">
        <h2 className="font-semibold text-gray-900">
          Daftar Menu
        </h2>

        <span className="text-xs text-gray-500">
          {products.length} produk
        </span>
      </div>

      {/* Empty state */}
      {products.length === 0 ? (
        <div className="
          flex flex-col items-center
          justify-center px-4 py-16
          text-center
        ">
          <SearchX
            size={38}
            className="mb-3 text-gray-300"
          />

          <p className="font-medium text-gray-700">
            Menu tidak ditemukan
          </p>

          <p className="mt-1 text-sm text-gray-600">
            Coba ubah kata kunci atau filter.
          </p>
        </div>
      ) : (
        <>
          {/* Desktop table */}
          <div className="
            hidden overflow-x-auto
            @min-[640px]:block
          ">
            <table className="
              w-full min-w-[620px]
              text-left text-sm
            ">
              <thead className="
                bg-gray-50 text-xs text-gray-500
              ">
                <tr>
                  <th className="px-3 py-3 font-medium">
                    No
                  </th>

                  <th className="px-3 py-3 font-medium">
                    Nama Menu
                  </th>

                  <th className="px-3 py-3 font-medium">
                    Kategori
                  </th>

                  <th className="px-3 py-3 font-medium">
                    Harga
                  </th>

                  <th className="px-3 py-3 font-medium">
                    Stok Jual
                  </th>

                  <th className="px-3 py-3 font-medium">
                    Status
                  </th>

                  <th className="
                    px-3 py-3 text-center font-medium
                  ">
                    Aksi
                  </th>
                </tr>
              </thead>

              <tbody className="divide-y divide-gray-100">
                {visibleProducts.map((product, index) => (
                  <tr
                    key={product.id}
                    className="
                      transition-colors hover:bg-gray-50
                    "
                  >
                    <td className="px-3 py-4 text-gray-500">
                      {startIndex + index + 1}
                    </td>

                    <td className="
                      px-3 py-4 font-semibold text-gray-800
                    ">
                      {product.nama}
                    </td>

                    <td className="px-3 py-4 text-gray-600">
                      {CATEGORY_LABELS[product.kategori]}
                    </td>

                    <td className="
                      whitespace-nowrap px-3 py-4
                      font-medium text-gray-800
                    ">
                      {formatRupiah(product.harga)}
                    </td>

                    <td className="px-3 py-4">
                      <p className="font-medium text-gray-800">
                        {product.track_stock
                          ? product.stok ?? '—'
                          : '—'}
                      </p>

                      {product.lokasi && (
                        <p className="mt-0.5 text-xs text-gray-600">
                          {LOCATION_LABELS[product.lokasi]}
                        </p>
                      )}
                    </td>

                    <td className="px-3 py-4">
                      <StatusBadge product={product} />
                    </td>

                    <td className="px-3 py-4 text-center">
                      <button
                        type="button"
                        onClick={() => onEdit(product)}
                        aria-label={`Edit ${product.nama}`}
                        title={`Edit ${product.nama}`}
                        className="
                          inline-flex h-11 w-11
                          items-center justify-center
                          rounded-lg border border-gray-200
                          text-brand transition-colors
                          hover:bg-brand-soft
                        "
                      >
                        <Pencil size={15} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Mobile cards */}
          <div className="
            divide-y divide-gray-100
            @min-[640px]:hidden
          ">
            {visibleProducts.map((product) => (
              <article
                key={product.id}
                className="space-y-3 p-4"
              >
                <div className="
                  flex items-start justify-between gap-3
                ">
                  <div className="min-w-0">
                    <h3 className="
                      break-words font-semibold text-gray-800
                    ">
                      {product.nama}
                    </h3>

                    <p className="mt-1 text-xs text-gray-500">
                      {CATEGORY_LABELS[product.kategori]}
                    </p>
                  </div>

                  <button
                    type="button"
                    onClick={() => onEdit(product)}
                    aria-label={`Edit ${product.nama}`}
                    className="
                      flex h-10 w-10 shrink-0
                      items-center justify-center
                      rounded-lg border border-gray-200
                      text-brand
                    "
                  >
                    <Pencil size={16} />
                  </button>
                </div>

                <div className="
                  flex flex-wrap items-end
                  justify-between gap-3
                ">
                  <div>
                    <p className="text-xs text-gray-600">
                      Harga
                    </p>

                    <p className="font-semibold text-brand">
                      {formatRupiah(product.harga)}
                    </p>
                  </div>

                  <div>
                    <p className="text-xs text-gray-600">
                      Stok Jual
                    </p>

                    <p className="font-medium text-gray-700">
                      {product.track_stock
                        ? product.stok ?? '—'
                        : '—'}
                    </p>
                  </div>

                  <StatusBadge product={product} />
                </div>
              </article>
            ))}
          </div>

          <Pagination page={currentPage} total={products.length} size={size}
            onPage={setPage} onSize={n => { setSize(n); setPage(1); }} />
        </>
      )}
    </section>
  );
}