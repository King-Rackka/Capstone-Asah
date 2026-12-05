import DeleteConfirmModal from './DeleteConfirmModal';
import { useRef, useState } from 'react';
import type { FormEvent } from 'react';
import {
  X,
  Plus,
  Minus,
  Trash2,
} from 'lucide-react';

import { formatRupiah } from './types/menu.types';

import type {
  MenuProduct,
  MenuPackage,
  PackageComponent,
} from './types/menu.types';

interface PackageModalProps {
  item: MenuPackage | null;
  products: MenuProduct[];
  packages: MenuPackage[];
  onClose: () => void;
  onSave: (item: MenuPackage) => Promise<void>;
  onDelete: (item: MenuPackage) => Promise<void>;
}

interface ComponentInput {
  productId: string;
  qty: number;
}

const inputClass = `
  h-11 w-full rounded-lg border border-gray-200
  bg-white px-3 text-sm outline-none
  focus:border-brand focus:ring-2 focus:ring-brand/10
`;

export default function PackageModal({
  item,
  products,
  packages,
  onClose,
  onSave,
  onDelete,
}: PackageModalProps) {
  const [nama, setNama] = useState(item?.nama ?? '');

  const [harga, setHarga] = useState(
    item ? String(item.harga) : '',
  );

  const [isActive, setIsActive] = useState(
    item?.is_active ?? true,
  );

  const [components, setComponents] =
    useState<ComponentInput[]>(
      item?.items.map((component) => ({
        productId: component.component_product_id,
        qty: component.qty,
      })) ?? [],
    );

  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const lock = useRef(false);
  function close() { if (!lock.current) onClose(); }
  async function handleDelete() {
    if (!item || lock.current) return;
    lock.current = true;
    setBusy(true);
    setError('');
    try { await onDelete(item); }
    catch (err) { setError(err instanceof Error ? err.message : 'Gagal menghapus paket.'); setConfirmDelete(false); }
    finally { lock.current = false; setBusy(false); }
  }

  const availableProducts = products.filter(
    (product) => product.is_active,
  );

  const normalPrice = components.reduce(
    (total, component) => {
      const product = products.find(
        (p) => p.id === component.productId,
      );

      return total +
        (product?.harga ?? 0) * component.qty;
    },
    0,
  );

  const savings = normalPrice - Number(harga || 0);

  function calculateCapacity(): number | null {
    if (components.length === 0) return null;

    const limits: number[] = [];
    let unknown = false;

    for (const component of components) {
      const product = products.find(
        (p) => p.id === component.productId,
      );

      if (!product || !product.is_active) return 0;

      if (!product.track_stock) continue;

      if (product.stok === null) {
        unknown = true;
        continue;
      }

      const limit = Math.floor(
        product.stok / component.qty,
      );

      if (limit <= 0) return 0;

      limits.push(limit);
    }

    if (unknown || limits.length === 0) return null;

    return Math.min(...limits);
  }

  const capacity = calculateCapacity();

  function addComponent() {
    const nextProduct = availableProducts.find(
      (product) =>
        !components.some(
          (c) => c.productId === product.id,
        ),
    );

    if (!nextProduct) return;

    setComponents((previous) => [
      ...previous,
      {
        productId: nextProduct.id,
        qty: 1,
      },
    ]);
  }

  function updateComponent(
    index: number,
    patch: Partial<ComponentInput>,
  ) {
    setComponents((previous) =>
      previous.map((component, i) =>
        i === index
          ? { ...component, ...patch }
          : component,
      ),
    );
  }

  function removeComponent(index: number) {
    setComponents((previous) =>
      previous.filter((_, i) => i !== index),
    );
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (lock.current || confirmDelete) return;
    setError('');

    const cleanName = nama.trim();
    const price = Number(harga);

    if (!cleanName || cleanName.length > 80) {
      setError('Nama paket wajib diisi (maksimal 80 karakter).');
      return;
    }

    if (
      harga.trim() === '' ||
      !Number.isFinite(price) ||
      price < 0 || price > 9999999999.99
    ) {
      setError('Harga paket tidak valid.');
      return;
    }

    if (components.length === 0) {
      setError('Paket harus memiliki komponen.');
      return;
    }

    const ids = components.map((c) => c.productId);

    if (new Set(ids).size !== ids.length) {
      setError('Komponen paket tidak boleh duplikat.');
      return;
    }

    if (
      components.some(
        (c) =>
          !Number.isInteger(c.qty) ||
          c.qty <= 0 || c.qty > 99 ||
          !products.some(
            (p) =>
              p.id === c.productId &&
              p.is_active,
          ),
      )
    ) {
      setError('Komponen atau jumlah paket tidak valid.');
      return;
    }

    const duplicate = [...products, ...packages].some(
      (p) =>
        p.id !== item?.id &&
        p.is_active &&
        isActive &&
        p.nama.toLowerCase() === cleanName.toLowerCase(),
    );

    if (duplicate) {
      setError('Nama produk aktif sudah digunakan.');
      return;
    }

    const id = item?.id ?? '';
    const timestamp = new Date().toISOString();

    const packageItems: PackageComponent[] =
      components.map((component) => ({
        paket_product_id: id,
        component_product_id: component.productId,
        qty: component.qty,
        product: products.find(
          (p) => p.id === component.productId,
        )!,
      }));

    lock.current = true;
    setBusy(true);
    try {
    await onSave({
      id,
      nama: cleanName,
      kategori: 'paket',
      unit: 'paket',
      harga: price,
      is_active: isActive,
      track_stock: false,
      items: packageItems,
      kapasitas: capacity,
      created_at: item?.created_at ?? timestamp,
      updated_at: timestamp,
    });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Gagal menyimpan paket.');
    } finally { lock.current = false; setBusy(false); }
  }

  return (
    <>
    <div
      onClick={close}
      className="
        fixed inset-0 z-[100] flex items-center
        justify-center bg-black/40 p-3
        backdrop-blur-[2px] sm:p-5
      "
    >
      <section
        inert={confirmDelete}
        role="dialog"
        aria-modal="true"
        aria-labelledby="package-modal-title"
        onClick={(e) => e.stopPropagation()}
        className="
          flex max-h-[92dvh] w-full max-w-xl
          flex-col overflow-hidden rounded-2xl
          bg-white shadow-xl
        "
      >
        {/* Header */}
        <header className="
          flex shrink-0 items-start justify-between
          gap-3 border-b border-gray-100 p-4 sm:p-5
        ">
          <div>
            <h2
              id="package-modal-title"
              className="text-lg font-bold text-gray-900"
            >
              {item ? 'Edit Paket' : 'Tambah Paket'}
            </h2>

            <p className="mt-1 text-xs text-gray-500">
              Buat kombinasi menu dalam satu paket.
            </p>
          </div>

          <button
            type="button"
            onClick={close}
            disabled={busy || confirmDelete}
            aria-label="Tutup modal"
            className="
              rounded-lg p-2 text-gray-400
              hover:bg-gray-100
            "
          >
            <X size={20} />
          </button>
        </header>

        <form
          onSubmit={handleSubmit}
          className="flex min-h-0 flex-1 flex-col"
        >
          <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain p-4 sm:p-5">
          <fieldset disabled={busy || confirmDelete} className="min-w-0 space-y-4">
            {error && (
              <div
                role="alert"
                className="
                  rounded-lg bg-red-50 p-3
                  text-sm text-red-600
                "
              >
                {error}
              </div>
            )}

            {/* Nama paket */}
            <label className="block space-y-1.5">
              <span className="text-sm font-medium">
                Nama Paket *
              </span>

              <input
                required
                maxLength={80}
                autoFocus
                value={nama}
                onChange={(e) => setNama(e.target.value)}
                placeholder="Contoh: Paket Hemat"
                className={inputClass}
              />
            </label>

            {/* Harga paket */}
            <label className="block space-y-1.5">
              <span className="text-sm font-medium">
                Harga Jual Paket (Rp) *
              </span>

              <input
                required
                type="number"
                min="0"
                step="0.01"
                max="9999999999.99"
                value={harga}
                onChange={(e) => setHarga(e.target.value)}
                placeholder="15000"
                className={inputClass}
              />
            </label>

            {/* Komposisi */}
            <div className="space-y-3">
              <h3 className="text-sm font-semibold">
                Komposisi Paket
              </h3>

              {components.length === 0 && (
                <div className="
                  rounded-lg border border-dashed
                  border-gray-300 p-5 text-center
                  text-sm text-gray-400
                ">
                  Belum ada komponen paket.
                </div>
              )}

              {components.map((component, index) => {
                const selectedProduct = products.find(
                  (p) => p.id === component.productId,
                );

                const options = products.filter(
                  (p) =>
                    p.id === component.productId ||
                    (
                      p.is_active &&
                      !components.some(
                        (c, i) =>
                          i !== index &&
                          c.productId === p.id,
                      )
                    ),
                );

                return (
                  <div
                    key={component.productId}
                    className="
                      space-y-3 rounded-xl
                      border border-gray-200 p-3
                    "
                  >
                    <div className="flex items-center gap-2">
                      <select
                        aria-label={`Komponen ${index + 1}`}
                        value={component.productId}
                        onChange={(e) =>
                          updateComponent(index, {
                            productId: e.target.value,
                          })
                        }
                        className={`${inputClass} min-w-0 flex-1`}
                      >
                        {!selectedProduct && <option value={component.productId} disabled>Komponen nonaktif — ganti atau hapus</option>}
                        {options.map((p) => (
                          <option key={p.id} value={p.id}>
                            {p.nama} — {formatRupiah(p.harga)}
                            {!p.is_active ? ' (Nonaktif)' : ''}
                          </option>
                        ))}
                      </select>

                      <button
                        type="button"
                        aria-label="Hapus komponen"
                        onClick={() => removeComponent(index)}
                        className="
                          flex h-10 w-10 shrink-0
                          items-center justify-center
                          rounded-lg bg-red-50 text-red-600
                        "
                      >
                        <Trash2 size={17} />
                      </button>
                    </div>

                    <div className="
                      flex flex-wrap items-center
                      justify-between gap-2
                    ">
                      <span className="text-xs text-gray-500">
                        Jumlah
                      </span>

                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          aria-label="Kurangi jumlah"
                          disabled={component.qty <= 1}
                          onClick={() =>
                            updateComponent(index, {
                              qty: component.qty - 1,
                            })
                          }
                          className="
                            flex h-8 w-8 items-center
                            justify-center rounded-lg
                            border border-gray-200
                            disabled:opacity-40
                          "
                        >
                          <Minus size={15} />
                        </button>

                        <span className="
                          w-8 text-center text-sm font-semibold
                        ">
                          {component.qty}
                        </span>

                        <button
                          type="button"
                          aria-label="Tambah jumlah"
                           disabled={component.qty >= 99}
                          onClick={() =>
                            updateComponent(index, {
                              qty: component.qty + 1,
                            })
                          }
                          className="
                            flex h-8 w-8 items-center
                            justify-center rounded-lg
                            border border-gray-200
                          "
                        >
                          <Plus size={15} />
                        </button>
                      </div>
                    </div>

                    <p className="text-xs text-gray-500">
                      Subtotal:{' '}
                      {formatRupiah(
                        (selectedProduct?.harga ?? 0) *
                          component.qty,
                      )}
                    </p>
                  </div>
                );
              })}

              <button
                type="button"
                onClick={addComponent}
                disabled={!availableProducts.some(
                  (p) =>
                    !components.some(
                      (c) => c.productId === p.id,
                    ),
                )}
                className="
                  flex w-full items-center justify-center
                  gap-2 rounded-lg border border-dashed
                  border-brand/40 py-3 text-sm
                  font-semibold text-brand
                  hover:bg-brand-soft disabled:opacity-40
                "
              >
                <Plus size={17} />
                Tambah Komponen
              </button>
            </div>

            {/* Ringkasan */}
            <div className="
              space-y-3 rounded-xl bg-gray-50 p-4
              text-sm
            ">
              <div className="flex justify-between gap-2">
                <span className="text-gray-500">
                  Harga Normal
                </span>
                <span className="font-semibold">
                  {formatRupiah(normalPrice)}
                </span>
              </div>

              <div className="flex justify-between gap-2">
                <span className="text-gray-500">
                  Harga Paket
                </span>
                <span className="font-semibold">
                  {formatRupiah(Number(harga || 0))}
                </span>
              </div>

              <div className="
                flex justify-between gap-2
                border-t border-gray-200 pt-3
              ">
                <span className="text-gray-500">
                  Penghematan
                </span>

                <span className={
                  savings >= 0
                    ? 'font-semibold text-green-700'
                    : 'font-semibold text-red-600'
                }>
                  {formatRupiah(savings)}
                </span>
              </div>

              <div className="flex justify-between gap-2">
                <span className="text-gray-500">
                  Kapasitas Paket
                </span>

                <span className="font-semibold text-brand">
                  {capacity === null
                    ? '—'
                    : `${capacity} paket`}
                </span>
              </div>
            </div>

            {/* Status */}
            <label className="
              flex items-center justify-between gap-3
              rounded-xl border border-gray-200 p-3
            ">
              <div>
                <p className="text-sm font-semibold">
                  Status Aktif
                </p>

                <p className="mt-1 text-xs text-gray-500">
                  Tampilkan paket dalam katalog usaha.
                </p>
              </div>

              <input
                type="checkbox"
                disabled={!item || busy}
                checked={isActive}
                onChange={(e) =>
                  setIsActive(e.target.checked)
                }
                className="h-5 w-5 accent-brand"
              />
            </label>
          </fieldset>
          </div>

          {/* Footer */}
          <footer className="
            flex shrink-0 flex-wrap justify-end gap-2 bg-white
            border-t border-gray-100 p-4 sm:p-5
          ">
            {item && <button type="button" disabled={busy || confirmDelete} onClick={() => setConfirmDelete(true)}
              className="mr-auto rounded-lg px-3 py-2 text-sm font-semibold text-red-600 hover:bg-red-50 disabled:opacity-50">Hapus</button>}
            <button
              type="button"
              disabled={busy || confirmDelete}
              onClick={close}
              className="
                rounded-lg border border-gray-200
                px-5 py-2.5 text-sm font-medium
                text-gray-600 hover:bg-gray-50
              "
            >
              Batal
            </button>

            <button
              type="submit"
              disabled={busy || confirmDelete}
              className="
                rounded-lg bg-brand px-5 py-2.5
                text-sm font-semibold text-white
                hover:bg-brand-dark
              "
            >
              {busy ? 'Memproses...' : item ? 'Simpan Perubahan' : 'Simpan Paket'}
            </button>
          </footer>
        </form>
      </section>
    </div>
    {confirmDelete && item && (
      <DeleteConfirmModal
        name={item.nama}
        kind="paket"
        busy={busy}
        onCancel={() => setConfirmDelete(false)}
        onConfirm={() => void handleDelete()}
      />
    )}
    </>
  );
}