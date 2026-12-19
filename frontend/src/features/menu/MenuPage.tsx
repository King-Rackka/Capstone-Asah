
import { useEffect, useState } from 'react';

import {
  Plus,
  PackagePlus,
  X,
  AlertCircle,
  RefreshCw,
  LoaderCircle,
  CheckCircle2,
} from 'lucide-react';

// ==========================================
// COMPONENTS
// ==========================================

import MenuStats from './MenuStats';
import { sortMenu } from './menu.sort';
import type { MenuSort } from './menu.sort';
import MenuFilters from './MenuFilters';
import MenuTable from './MenuTable';
import PackageList from './PackageList';
import MenuModal from './MenuModal';
import PackageModal from './PackageModal';

// ==========================================
// HOOKS & SERVICES
// ==========================================

import { useAuth } from '../../hooks/useAuth';

import {
  getMenuData,
  getMenuError,
  createProduct,
  updateProduct,
  deleteProduct,
  updateThresholds,
  updatePackageRecipe,
} from './services/menu.service';

// ==========================================
// HELPERS & TYPES
// ==========================================

import {
  calculateMenuStatistics,
  getMenuStatus,
} from './types/menu.types';

import type {
  MenuCategory,
  MenuStatus,
  MenuProduct,
  MenuPackage,
} from './types/menu.types';

interface Notice {
  type: 'success' | 'error' | 'info';
  message: string;
}

export default function MenuPage() {
  const { accessToken } = useAuth();

  // ==========================================
  // DATA STATE
  // ==========================================

  const [products, setProducts] =
    useState<MenuProduct[]>([]);

  const [packages, setPackages] =
    useState<MenuPackage[]>([]);

  const [loading, setLoading] = useState(true);

  const [fetchError, setFetchError] = useState('');

  const [reloadKey, setReloadKey] = useState(0);

  // ==========================================
  // FILTER STATE
  // ==========================================

  const [category, setCategory] =
    useState<MenuCategory | 'all'>('all');

  const [search, setSearch] = useState('');
  const [sort, setSort] = useState<MenuSort>('name_asc');

  const [status, setStatus] =
    useState<MenuStatus | 'all'>('all');

  // ==========================================
  // MODAL STATE
  // ==========================================

  const [showMenuModal, setShowMenuModal] =
    useState(false);

  const [editingProduct, setEditingProduct] =
    useState<MenuProduct | null>(null);

  const [showPackageModal, setShowPackageModal] = useState(false);
  const [editingPackage, setEditingPackage] = useState<MenuPackage | null>(null);

  const [notice, setNotice] =
    useState<Notice | null>(null);

  // ==========================================
  // FETCH MENU DATA
  // ==========================================

  useEffect(() => {
    const controller = new AbortController();

    async function loadMenu() {
      try {
        if (!accessToken) {
          throw new Error(
            'Sesi login tidak tersedia.',
          );
        }

        const data = await getMenuData(
          accessToken,
          controller.signal,
          true,
        );

        if (controller.signal.aborted) return;

        setProducts(data.products);
        setPackages(data.packages);
        setFetchError('');
      } catch (error) {
        if (controller.signal.aborted) return;

        setFetchError(getMenuError(error));
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    void loadMenu();

    return () => {
      controller.abort();
    };
  }, [accessToken, reloadKey]);

  // ==========================================
  // RELOAD DATA
  // ==========================================

  function handleReload() {
    setLoading(true);
    setFetchError('');

    setReloadKey(
      (previous) => previous + 1,
    );
  }

  // ==========================================
  // MODAL HANDLERS
  // ==========================================

  function handleAddMenu() {
    setEditingProduct(null);
    setShowMenuModal(true);
    setNotice(null);
  }

  function handleEditMenu(product: MenuProduct) {
    setEditingProduct(product);
    setShowMenuModal(true);
    setNotice(null);
  }

  function handleCloseMenuModal() {
    setShowMenuModal(false);
    setEditingProduct(null);
  }

  // ==========================================
  // CREATE & UPDATE MENU
  // ==========================================

  async function handleSaveMenu(
    product: MenuProduct,
  ): Promise<void> {
    if (!accessToken) {
      throw new Error(
        'Sesi login tidak tersedia.',
      );
    }

    const isEditing = Boolean(editingProduct);

    let productId = editingProduct?.id ?? '';

    // Simpan produk terlebih dahulu.

    try {
      if (isEditing) {
        await updateProduct(
          productId,
          {
            nama: product.nama,
            unit: product.unit,
            harga: product.harga,
            is_active: product.is_active,
          },
          accessToken,
        );
      } else {
        const created = await createProduct(
          {
            nama: product.nama,
            kategori: product.kategori,
            unit: product.unit,
            harga: product.harga,
            track_stock: product.track_stock,
          },
          accessToken,
        );

        productId = created.id;
      }
    } catch (error) {
      throw new Error(getMenuError(error), { cause: error });
    }

    // Simpan minimum stok secara terpisah.
    // Produk sudah tersimpan pada tahap ini.

    try {
      if (
        product.track_stock &&
        product.lokasi
      ) {
        await updateThresholds(
          [
            {
              product_id: productId,
              location: product.lokasi,
              min_stock: product.min_stock,
            },
          ],
          accessToken,
        );
      }
    } catch (error) {
      handleCloseMenuModal();

      setNotice({
        type: 'error',
        message:
          `Menu "${product.nama}" sudah tersimpan, ` +
          'tetapi minimum stok gagal diperbarui. ' +
          getMenuError(error) +
          ' Jangan membuat ulang menu tersebut.',
      });

      handleReload();
      return;
    }

    // Reset filter ketika menambah menu.

    if (!isEditing) {
      setCategory('all');
      setSearch('');
      setStatus('all');
    }

    handleCloseMenuModal();

    setNotice({
      type: 'success',
      message: !product.is_active
        ? `Menu "${product.nama}" berhasil dinonaktifkan.`
        : isEditing
          ? `Menu "${product.nama}" berhasil diperbarui.`
          : `Menu "${product.nama}" berhasil ditambahkan.`,
    });

    handleReload();
  }

  // ==========================================
  // DELETE MENU
  // ==========================================

  async function handleDeleteMenu(
    product: MenuProduct,
  ): Promise<void> {
    if (!accessToken) {
      throw new Error(
        'Sesi login tidak tersedia.',
      );
    }

    try {
      await deleteProduct(
        product.id,
        accessToken,
      );
    } catch (error) {
      throw new Error(getMenuError(error), { cause: error });
    }

    handleCloseMenuModal();

    setNotice({
      type: 'success',
      message:
        `Menu "${product.nama}" berhasil dihapus.`,
    });

    handleReload();
  }

  // ==========================================
  // PACKAGE HANDLER (TAHAP BERIKUTNYA)
  // ==========================================

  function handleAddPackage() {
    setEditingPackage(null);
    setShowPackageModal(true);
    setNotice(null);
  }

  function handleEditPackage(item: MenuPackage) {
    setEditingPackage(item);
    setShowPackageModal(true);
    setNotice(null);
  }

  function handleClosePackageModal() {
    setShowPackageModal(false);
    setEditingPackage(null);
  }

  async function handleSavePackage(item: MenuPackage): Promise<void> {
    if (!accessToken) throw new Error('Sesi login tidak tersedia.');
    const existing = editingPackage;
    let id = existing?.id ?? '';
    try {
      if (existing) {
        await updateProduct(id, { nama: item.nama, harga: item.harga }, accessToken);
      } else {
        const created = await createProduct({ nama: item.nama, harga: item.harga,
          kategori: 'paket', unit: 'paket', track_stock: false }, accessToken);
        id = created.id;
      }
    } catch (error) {
      throw new Error(getMenuError(error), { cause: error });
    }
    try {
      await updatePackageRecipe(id, item.items.map(component => ({
        product_id: component.component_product_id, qty: component.qty,
      })), accessToken);
      if (existing && item.is_active !== existing.is_active) {
        await updateProduct(id, { is_active: item.is_active }, accessToken);
      }
    } catch (error) {
      handleClosePackageModal();
      setNotice({ type: 'error', message: `Data dasar paket "${item.nama}" sudah tersimpan, tetapi penyimpanan komposisi atau status belum tuntas. ${getMenuError(error)} Periksa paket yang ada dan edit kembali; jangan membuat duplikat.` });
      handleReload();
      return;
    }
    handleClosePackageModal();
    setNotice({ type: 'success', message: `Paket "${item.nama}" berhasil ${!item.is_active ? 'dinonaktifkan' : existing ? 'diperbarui' : 'ditambahkan'}.` });
    handleReload();
  }

  async function handleDeletePackage(item: MenuPackage): Promise<void> {
    if (!accessToken) throw new Error('Sesi login tidak tersedia.');
    try { await deleteProduct(item.id, accessToken); }
    catch (error) { throw new Error(getMenuError(error), { cause: error }); }
    handleClosePackageModal();
    setNotice({ type: 'success', message: `Paket "${item.nama}" berhasil dihapus.` });
    handleReload();
  }

  // ==========================================
  // STATISTICS & FILTER
  // ==========================================

  const statistics =
    calculateMenuStatistics(products);

  const filteredProducts = products.filter(
    (product) => {
      const matchesCategory =
        category === 'all' ||
        product.kategori === category;

      const matchesSearch = product.nama
        .toLowerCase()
        .includes(search.trim().toLowerCase());

      const matchesStatus =
        status === 'all' ||
        getMenuStatus(product) === status;

      return (
        matchesCategory &&
        matchesSearch &&
        matchesStatus
      );
    },
  );

  // ==========================================
  // LOADING
  // ==========================================

  if (loading) {
    return (
      <div
        role="status"
        className="
          flex min-h-[400px] flex-col
          items-center justify-center gap-3
          text-center
        "
      >
        <LoaderCircle
          size={36}
          className="animate-spin text-brand"
        />

        <p className="text-sm font-medium text-gray-600">
          Memuat data menu makanan...
        </p>

        <p className="text-xs text-gray-400">
          Mengambil data produk dan persediaan.
        </p>
      </div>
    );
  }

  // ==========================================
  // ERROR STATE
  // ==========================================

  if (fetchError) {
    return (
      <div
        role="alert"
        className="
          flex min-h-[400px] flex-col
          items-center justify-center
          gap-3 px-4 text-center
        "
      >
        <AlertCircle
          size={40}
          className="text-red-500"
        />

        <h2 className="text-lg font-semibold text-gray-800">
          Gagal Memuat Menu
        </h2>

        <p className="max-w-md text-sm text-gray-500">
          {fetchError}
        </p>

        {notice && (
          <p className="max-w-md text-sm text-gray-700">
            {notice.message}
          </p>
        )}

        <button
          type="button"
          onClick={handleReload}
          className="
            inline-flex items-center gap-2
            rounded-lg bg-brand px-4 py-2.5
            text-sm font-semibold text-white
            hover:bg-brand-dark
          "
        >
          <RefreshCw size={16} />
          Coba Lagi
        </button>
      </div>
    );
  }

  // ==========================================
  // RENDER PAGE
  // ==========================================

  return (
    <section className="
      @container min-w-0 space-y-4
      sm:space-y-5
    ">
      {/* Header */}

      <div className="
        flex flex-col gap-4
        @min-[760px]:flex-row
        @min-[760px]:items-center
        @min-[760px]:justify-between
      ">
        <div>
          <h1 className="
            text-xl font-bold text-gray-900
            sm:text-2xl
          ">
            Menu Makanan
          </h1>

          <p className="
            mt-1 text-xs text-gray-500 sm:text-sm
          ">
            Kelola daftar menu, harga,
            dan paket makanan usaha.
          </p>
        </div>

        <div className="
          flex flex-wrap items-center gap-2
        ">
          <button
            type="button"
            onClick={handleReload}
            aria-label="Muat ulang data menu"
            title="Muat ulang data"
            className="
              flex h-10 w-10 shrink-0
              items-center justify-center
              rounded-lg border border-gray-200
              bg-white text-gray-600
              hover:bg-gray-50
            "
          >
            <RefreshCw size={17} />
          </button>

          <button
            type="button"
            onClick={handleAddMenu}
            className="
              inline-flex h-10 items-center
              justify-center gap-2 rounded-lg
              bg-brand px-4 text-sm
              font-semibold text-white
              hover:bg-brand-dark
            "
          >
            <Plus size={17} />
            Tambah Menu
          </button>

          <button
            type="button"
            onClick={handleAddPackage}
            className="
              inline-flex h-10 items-center
              justify-center gap-2 rounded-lg
              border border-brand bg-white
              px-4 text-sm font-semibold
              text-brand
              disabled:cursor-not-allowed
              disabled:opacity-50
            "
          >
            <PackagePlus size={17} />
            Tambah Paket
          </button>
        </div>
      </div>

      {/* Notification */}

      {notice && (
        <div
          role={
            notice.type === 'error'
              ? 'alert'
              : 'status'
          }
          className={`
            flex items-start justify-between
            gap-3 rounded-lg border px-4 py-3
            text-sm
            ${
              notice.type === 'success'
                ? 'border-green-200 bg-green-50 text-green-700'
                : notice.type === 'error'
                  ? 'border-red-200 bg-red-50 text-red-700'
                  : 'border-blue-200 bg-blue-50 text-blue-700'
            }
          `}
        >
          <div className="flex items-start gap-2">
            {notice.type === 'success' ? (
              <CheckCircle2
                size={17}
                className="mt-0.5 shrink-0"
              />
            ) : (
              <AlertCircle
                size={17}
                className="mt-0.5 shrink-0"
              />
            )}

            <p>{notice.message}</p>
          </div>

          <button
            type="button"
            onClick={() => setNotice(null)}
            aria-label="Tutup pemberitahuan"
            className="shrink-0 rounded p-1 hover:bg-black/5"
          >
            <X size={16} />
          </button>
        </div>
      )}

      {/* Statistics */}

      <MenuStats stats={statistics} />

      {/* Filters */}

      <MenuFilters
        category={category}
        search={search}
        status={status}
        sort={sort}
        onSortChange={setSort}
        onCategoryChange={setCategory}
        onSearchChange={setSearch}
        onStatusChange={setStatus}
      />

      {/* Menu & package */}

      <div className="
        grid min-w-0 grid-cols-1 items-start gap-4
        @min-[1100px]:grid-cols-[minmax(0,2.1fr)_minmax(0,1fr)]
        sm:gap-5
      ">
        <MenuTable
          key={JSON.stringify({
            category,
            search,
            status,
            reloadKey,
            sort,
          })}
          products={sortMenu(filteredProducts, sort)}
          onEdit={handleEditMenu}
        />

        <PackageList
          key={sort}
          packages={sortMenu(packages, sort)}
          onEdit={handleEditPackage}
        />
      </div>

      {showPackageModal && (
        <PackageModal item={editingPackage} products={products} packages={packages}
          onClose={handleClosePackageModal} onSave={handleSavePackage} onDelete={handleDeletePackage} />
      )}

      {/* Menu modal */}

      {showMenuModal && (
        <MenuModal
          product={editingProduct}
          products={products}
          onClose={handleCloseMenuModal}
          onSave={handleSaveMenu}
          onDelete={handleDeleteMenu}
        />
      )}
    </section>
  );
}