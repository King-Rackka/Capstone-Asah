
// PRODUCT TYPES
export type ProductCategory =
  | 'potongan_ayam'
  | 'paket'
  | 'nasi'
  | 'perkedel'
  | 'minuman'
  | 'es_krim'
  | 'lainnya';

export type MenuCategory = Exclude<ProductCategory, 'paket'>;

export type ProductUnit =
  | 'potong'
  | 'porsi'
  | 'buah'
  | 'gelas'
  | 'botol'
  | 'paket';

export type MenuUnit = Exclude<ProductUnit, 'paket'>;

export type StockLocation =
  | 'freezer'
  | 'etalase'
  | 'gudang';

// DATABASE TYPES
export interface Product {
  id: string;
  nama: string;
  kategori: ProductCategory;
  unit: ProductUnit;
  harga: number;
  is_active: boolean;
  track_stock: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface PackageItem {
  paket_product_id: string;
  component_product_id: string;
  qty: number;
}

export interface StockBalance {
  product_id: string;
  location: StockLocation;
  qty: number;
}

export interface StockThreshold {
  product_id: string;
  location: StockLocation;
  min_stock: number | null;
  updated_at: string;
}

// FRONTEND TYPES
export interface MenuProduct extends Product {
  kategori: MenuCategory;
  unit: MenuUnit;
  stok: number | null;
  min_stock: number | null;
  lokasi: StockLocation | null;
}

export interface PackageComponent extends PackageItem {
  product: MenuProduct;
}

export interface MenuPackage extends Product {
  kategori: 'paket';
  unit: 'paket';
  items: PackageComponent[];
  kapasitas: number | null;
}

export type MenuStatus =
  | 'available'
  | 'low_stock'
  | 'out_of_stock'
  | 'inactive'
  | 'unknown';

export interface MenuStatistics {
  total: number;
  available: number;
  lowStock: number;
  outOfStock: number;
  inactive: number;
  unknown: number;
}

// API RESPONSE TYPES
export interface ApiResponse<T> {
  success: true;
  data: T;
}

export interface ApiProduct {
  id: string;
  nama: string;
  kategori: ProductCategory;
  unit: ProductUnit;
  harga: number | string;
  is_active: boolean;
  track_stock: boolean;
  ambang_minimum: Partial<
    Record<StockLocation, number | null>
  >;
}

export interface ApiPackageComponent {
  product_id: string;
  nama: string | null;
  qty: number;
}

export interface ApiPackage {
  product_id: string;
  nama: string;
  harga: number | string;
  komposisi: ApiPackageComponent[];

  ketersediaan: {
    available: number | null;
    komponen_penghambat: string | null;
  };
}

export interface ProductsResponse {
  products: ApiProduct[];
  paket: ApiPackage[];
}

export interface ApiStock {
  product_id: string;
  nama: string;
  kategori: ProductCategory;
  location: StockLocation;
  qty: number;
  min_stock: number | null;
  is_below_min: boolean | null;
}

export interface MenuData {
  products: MenuProduct[];
  packages: MenuPackage[];
}

// LABELS
export const CATEGORY_LABELS: Record<MenuCategory, string> = {
  potongan_ayam: 'Ayam',
  nasi: 'Nasi',
  perkedel: 'Perkedel',
  minuman: 'Minuman',
  es_krim: 'Es Krim',
  lainnya: 'Lainnya',
};

export const PRODUCT_CATEGORY_LABELS: Record<
  ProductCategory,
  string
> = {
  ...CATEGORY_LABELS,
  paket: 'Paket',
};

export const UNIT_LABELS: Record<ProductUnit, string> = {
  potong: 'Potong',
  porsi: 'Porsi',
  buah: 'Buah',
  gelas: 'Gelas',
  botol: 'Botol',
  paket: 'Paket',
};

export const LOCATION_LABELS: Record<StockLocation, string> = {
  freezer: 'Freezer',
  etalase: 'Etalase',
  gudang: 'Gudang',
};

export const STATUS_LABELS: Record<MenuStatus, string> = {
  available: 'Tersedia',
  low_stock: 'Stok Menipis',
  out_of_stock: 'Habis',
  inactive: 'Nonaktif',
  unknown: 'Stok Belum Diketahui',
};

// MENU STATUS
export function getMenuStatus(
  product: MenuProduct,
): MenuStatus {
  if (!product.is_active) {
    return 'inactive';
  }

  if (!product.track_stock) {
    return 'available';
  }

  if (product.stok === null) {
    return 'unknown';
  }

  if (product.stok <= 0) {
    return 'out_of_stock';
  }

  if (
    product.min_stock !== null &&
    product.stok <= product.min_stock
  ) {
    return 'low_stock';
  }

  return 'available';
}

// MENU STATISTICS
export function calculateMenuStatistics(
  products: MenuProduct[],
): MenuStatistics {
  const stats: MenuStatistics = {
    total: products.length,
    available: 0,
    lowStock: 0,
    outOfStock: 0,
    inactive: 0,
    unknown: 0,
  };

  for (const product of products) {
    switch (getMenuStatus(product)) {
      case 'available':
        stats.available++;
        break;

      case 'low_stock':
        stats.lowStock++;
        break;

      case 'out_of_stock':
        stats.outOfStock++;
        break;

      case 'inactive':
        stats.inactive++;
        break;

      case 'unknown':
        stats.unknown++;
        break;
    }
  }

  return stats;
}

// CURRENCY FORMATTER
export function formatRupiah(value: number): string {
  return new Intl.NumberFormat('id-ID', {
    style: 'currency',
    currency: 'IDR',
    maximumFractionDigits: 0,
  }).format(value);
}


export interface CreateProductRequest {
  nama: string;
  kategori: ProductCategory;
  unit: ProductUnit;
  harga: number;
  track_stock: boolean;
}

export interface UpdateProductRequest {
  nama?: string;
  kategori?: ProductCategory;
  unit?: ProductUnit;
  harga?: number;
  track_stock?: boolean;
  is_active?: boolean;
}

export interface ProductMutationResponse {
  id: string;
  nama: string;
  kategori: ProductCategory;
  unit: ProductUnit;
  harga: number | string;
  track_stock: boolean;
  is_active?: boolean;
}

export interface ThresholdRequest {
  product_id: string;
  location: StockLocation;
  min_stock: number | null;
}

export interface PackageRecipeItem {
  product_id: string;
  qty: number;
}
