import { useState } from 'react';
import {
  Plus,
  PackagePlus,
  X,
  CheckCircle2,
  AlertCircle,
} from 'lucide-react';

// Components
import MenuStats from './MenuStats';
import MenuFilters from './MenuFilters';
import MenuTable from './MenuTable';
import PackageList from './PackageList';
import MenuModal from './MenuModal';
import PackageModal from './PackageModal';

// Mock data
import {
  MOCK_PRODUCTS,
  MOCK_PACKAGES,
} from './menu.mock';

// Helpers
import {
  calculateMenuStatistics,
  getMenuStatus,
} from './types/menu.types';

// Types
import type {
  MenuCategory,
  MenuStatus,
  MenuProduct,
  MenuPackage,
} from './types/menu.types';

interface Notice {
  type: 'success' | 'error';
  message: string;
}

export default function MenuPage() {
  // ==========================================
  // DATA STATE
  // ==========================================

  const [products, setProducts] =
    useState<MenuProduct[]>(MOCK_PRODUCTS);

  const [packages, setPackages] =
    useState<MenuPackage[]>(MOCK_PACKAGES);

  // ==========================================
  // FILTER STATE
  // ==========================================

  const [category, setCategory] =
    useState<MenuCategory | 'all'>('all');

  const [search, setSearch] = useState('');

  const [status, setStatus] =
    useState<MenuStatus | 'all'>('all');

  // ==========================================
  // MODAL STATE
  // ==========================================

  const [showMenuModal, setShowMenuModal] =
    useState(false);

  const [showPackageModal, setShowPackageModal] =
    useState(false);

  const [editingProduct, setEditingProduct] =
    useState<MenuProduct | null>(null);

  const [editingPackage, setEditingPackage] =
    useState<MenuPackage | null>(null);

  // ==========================================
  // NOTIFICATION STATE
  // ==========================================

  const [notice, setNotice] =
    useState<Notice | null>(null);

  // ==========================================
  // STATISTICS
  // ==========================================

  const statistics =
    calculateMenuStatistics(products);

  // ==========================================
  // FILTER PRODUCTS
  // ==========================================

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
  // SYNCHRONIZE PACKAGE COMPONENTS
  // ==========================================

  const synchronizedPackages: MenuPackage[] =
    packages.map((item) => {
      const items = item.items.map((component) => ({
        ...component,

        product:
          products.find(
            (product) =>
              product.id ===
              component.component_product_id,
          ) ?? component.product,
      }));

      const trackedItems = items.filter(
        (component) =>
          component.product.track_stock,
      );

      const hasMissingItem = items.some(
        (component) =>
          !products.some(
            (product) =>
              product.id ===
              component.component_product_id,
          ),
      );

      const hasInactiveItem = items.some(
        (component) =>
          !component.product.is_active,
      );

      const hasUnknownStock = trackedItems.some(
        (component) =>
          component.product.stok === null,
      );

      const hasEmptyStock = trackedItems.some(
        (component) =>
          component.product.stok !== null &&
          component.product.stok < component.qty,
      );

      let kapasitas: number | null = null;

      if (
        hasMissingItem ||
        hasInactiveItem ||
        hasEmptyStock
      ) {
        kapasitas = 0;
      } else if (
        !hasUnknownStock &&
        trackedItems.length > 0
      ) {
        kapasitas = Math.min(
          ...trackedItems.map((component) =>
            Math.floor(
              (component.product.stok ?? 0) /
                component.qty,
            ),
          ),
        );
      }

      return {
        ...item,
        items,
        kapasitas,
      };
    });

  // ==========================================
  // MENU MODAL HANDLERS
  // ==========================================

  function handleAddMenu() {
    setNotice(null);
    setEditingProduct(null);
    setShowMenuModal(true);
  }

  function handleEditMenu(product: MenuProduct) {
    setNotice(null);
    setEditingProduct(product);
    setShowMenuModal(true);
  }

  function handleCloseMenuModal() {
    setShowMenuModal(false);
    setEditingProduct(null);
  }

  // ==========================================
  // SAVE MENU
  // ==========================================

  function handleSaveMenu(product: MenuProduct) {
    const duplicate = [
      ...products,
      ...packages,
    ].some(
      (item) =>
        item.id !== product.id &&
        item.is_active &&
        product.is_active &&
        item.nama.trim().toLowerCase() ===
          product.nama.trim().toLowerCase(),
    );

    if (duplicate) {
      setNotice({
        type: 'error',
        message:
          'Nama tersebut sudah digunakan oleh menu atau paket aktif.',
      });

      return;
    }

    const isEditing = editingProduct !== null;

    setProducts((previous) =>
      isEditing
        ? previous.map((item) =>
            item.id === product.id
              ? product
              : item,
          )
        : [...previous, product],
    );

    handleCloseMenuModal();

    // Reset filter agar menu baru dapat ditemukan.
    if (!isEditing) {
      setCategory('all');
      setSearch('');
      setStatus('all');
    }

    setNotice({
      type: 'success',
      message: isEditing
        ? `Menu "${product.nama}" berhasil diperbarui.`
        : `Menu "${product.nama}" berhasil ditambahkan.`,
    });
  }

  // ==========================================
  // PACKAGE MODAL HANDLERS
  // ==========================================

  function handleAddPackage() {
    setNotice(null);
    setEditingPackage(null);
    setShowPackageModal(true);
  }

  function handleEditPackage(item: MenuPackage) {
    setNotice(null);
    setEditingPackage(item);
    setShowPackageModal(true);
  }

  function handleClosePackageModal() {
    setShowPackageModal(false);
    setEditingPackage(null);
  }

  // ==========================================
  // SAVE PACKAGE
  // ==========================================

  function handleSavePackage(item: MenuPackage) {
    const duplicate = [
      ...products,
      ...packages,
    ].some(
      (product) =>
        product.id !== item.id &&
        product.is_active &&
        item.is_active &&
        product.nama.trim().toLowerCase() ===
          item.nama.trim().toLowerCase(),
    );

    if (duplicate) {
      setNotice({
        type: 'error',
        message:
          'Nama tersebut sudah digunakan oleh menu atau paket aktif.',
      });

      return;
    }

    const isEditing = editingPackage !== null;

    setPackages((previous) =>
      isEditing
        ? previous.map((product) =>
            product.id === item.id
              ? item
              : product,
          )
        : [...previous, item],
    );

    handleClosePackageModal();

    setNotice({
      type: 'success',
      message: isEditing
        ? `Paket "${item.nama}" berhasil diperbarui.`
        : `Paket "${item.nama}" berhasil ditambahkan.`,
    });
  }

  // ==========================================
  // RENDER
  // ==========================================

  return (
    <section
      className="
        @container min-w-0 space-y-4
        sm:space-y-5
      "
    >
      {/* =====================================
          PAGE HEADER
      ====================================== */}

      <div
        className="
          flex flex-col gap-4
          @min-[700px]:flex-row
          @min-[700px]:items-center
          @min-[700px]:justify-between
        "
      >
        {/* Page title */}
        <div className="min-w-0">
          <h1
            className="
              text-xl font-bold text-gray-900
              sm:text-2xl
            "
          >
            Menu Makanan
          </h1>

          <p className="mt-1 text-sm text-gray-500">
            Kelola menu makanan, minuman, dan paket
            usaha.
          </p>
        </div>

        {/* Action buttons */}
        <div
          className="
            grid grid-cols-2 gap-2
            @min-[700px]:flex
            @min-[700px]:shrink-0
          "
        >
          {/* Add menu */}
          <button
            type="button"
            onClick={handleAddMenu}
            className="
              flex min-h-11 items-center
              justify-center gap-2
              rounded-lg bg-brand
              px-3 py-2 text-sm font-semibold
              text-white transition-colors
              hover:bg-brand-dark
              sm:px-4
            "
          >
            <Plus
              size={18}
              className="shrink-0"
            />

            <span>Tambah Menu</span>
          </button>

          {/* Add package */}
          <button
            type="button"
            onClick={handleAddPackage}
            className="
              flex min-h-11 items-center
              justify-center gap-2
              rounded-lg bg-brand-accent
              px-3 py-2 text-sm font-semibold
              text-gray-900 transition-colors
              hover:brightness-95
              sm:px-4
            "
          >
            <PackagePlus
              size={18}
              className="shrink-0"
            />

            <span>Tambah Paket</span>
          </button>
        </div>
      </div>

      {/* =====================================
          DEVELOPMENT NOTICE
      ====================================== */}

      <div
        className="
          rounded-lg border border-amber-200
          bg-amber-50 px-4 py-2.5
          text-xs text-amber-800
        "
      >
        Mode pengembangan — menggunakan data
        simulasi.
      </div>

      {/* =====================================
          NOTIFICATION
      ====================================== */}

      {notice && (
        <div
          role={
            notice.type === 'error'
              ? 'alert'
              : 'status'
          }
          className={`
            flex items-center justify-between
            gap-3 rounded-lg border
            px-4 py-3 text-sm
            ${
              notice.type === 'success'
                ? 'border-green-200 bg-green-50 text-green-800'
                : 'border-red-200 bg-red-50 text-red-800'
            }
          `}
        >
          <div className="flex items-center gap-2">
            {notice.type === 'success' ? (
              <CheckCircle2
                size={18}
                className="shrink-0"
              />
            ) : (
              <AlertCircle
                size={18}
                className="shrink-0"
              />
            )}

            <p>{notice.message}</p>
          </div>

          <button
            type="button"
            aria-label="Tutup pemberitahuan"
            onClick={() => setNotice(null)}
            className="
              shrink-0 rounded-md p-1
              transition-colors
              hover:bg-black/5
            "
          >
            <X size={17} />
          </button>
        </div>
      )}

      {/* =====================================
          MENU STATISTICS
      ====================================== */}

      <MenuStats stats={statistics} />

      {/* =====================================
          MENU FILTERS
      ====================================== */}

      <MenuFilters
        category={category}
        search={search}
        status={status}
        onCategoryChange={setCategory}
        onSearchChange={setSearch}
        onStatusChange={setStatus}
      />

      {/* =====================================
          MAIN CONTENT
      ====================================== */}

      <div
        className="
          grid min-w-0 grid-cols-1
          items-start gap-4
          @min-[1100px]:grid-cols-[minmax(0,2.1fr)_minmax(0,1fr)]
        "
      >
        {/* Menu table */}
        <MenuTable
          key={JSON.stringify([
            category,
            search,
            status,
          ])}
          products={filteredProducts}
          onEdit={handleEditMenu}
        />

        {/* Package list */}
        <PackageList
          packages={synchronizedPackages}
          onEdit={handleEditPackage}
        />
      </div>

      {/* =====================================
          ADD / EDIT MENU MODAL
      ====================================== */}

      {showMenuModal && (
        <MenuModal
          product={editingProduct}
          products={products}
          onSave={handleSaveMenu}
          onClose={handleCloseMenuModal}
        />
      )}

      {/* =====================================
          ADD / EDIT PACKAGE MODAL
      ====================================== */}

      {showPackageModal && (
        <PackageModal
          item={editingPackage}
          products={products}
          packages={synchronizedPackages}
          onSave={handleSavePackage}
          onClose={handleClosePackageModal}
        />
      )}
    </section>
  );
}