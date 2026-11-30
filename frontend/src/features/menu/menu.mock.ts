import type {
  MenuProduct,
  MenuPackage,
  MenuCategory,
  MenuUnit,
} from './types/menu.types';

const timestamp = new Date().toISOString();

function createProduct(
  id: string,
  nama: string,
  kategori: MenuCategory,
  unit: MenuUnit,
  harga: number,
  stok: number | null,
  min_stock: number | null = null,
): MenuProduct {
  return {
    id,
    nama,
    kategori,
    unit,
    harga,
    stok,
    min_stock,
    is_active: true,
    track_stock: stok !== null,
    lokasi:
      stok === null
        ? null
        : kategori === 'potongan_ayam'
          ? 'etalase'
          : 'gudang',
    created_at: timestamp,
    updated_at: timestamp,
  };
}

export const MOCK_PRODUCTS: MenuProduct[] = [
  // Potongan ayam
  createProduct('1', 'Dada Atas', 'potongan_ayam', 'potong', 12000, 25, 10),
  createProduct('2', 'Paha Atas', 'potongan_ayam', 'potong', 11000, 18, 10),
  createProduct('3', 'Sayap', 'potongan_ayam', 'potong', 10000, 5, 10),
  createProduct('4', 'Paha Bawah', 'potongan_ayam', 'potong', 10500, 12, 10),
  createProduct('5', 'Dada Bawah', 'potongan_ayam', 'potong', 9000, 0, 10),

  // Nasi dan perkedel
  createProduct('6', 'Nasi', 'nasi', 'porsi', 5000, 40, 10),
  createProduct('7', 'Perkedel', 'perkedel', 'buah', 4000, 8, 10),

  // Menu lainnya
  createProduct('8', 'French Fries', 'lainnya', 'porsi', 8000, 15, 5),
  createProduct('9', 'Nugget', 'lainnya', 'porsi', 7000, 12, 5),
  createProduct('10', 'Sosis', 'lainnya', 'porsi', 7000, 4, 5),
  createProduct('11', 'Saus Hot Lava', 'lainnya', 'porsi', 5000, null),
  createProduct('12', 'Saus Cheese', 'lainnya', 'porsi', 5000, null),

  // Minuman racikan
  createProduct('13', 'Es Teh', 'minuman', 'gelas', 4000, null),
  createProduct('14', 'Es Rasa', 'minuman', 'gelas', 4000, null),
  createProduct('15', 'Kopi 2002', 'minuman', 'gelas', 10000, null),
  createProduct('16', 'Kopi Legend', 'minuman', 'gelas', 12000, null),
  createProduct('17', 'Thai Tea', 'minuman', 'gelas', 9000, null),
  createProduct('18', 'Green Tea', 'minuman', 'gelas', 9000, null),
  createProduct('19', 'Chocolate Original', 'minuman', 'gelas', 9000, null),
  createProduct('20', 'Choco Almond', 'minuman', 'gelas', 9000, null),
  createProduct('21', 'Choco Cheese', 'minuman', 'gelas', 9000, null),
  createProduct('22', 'Choco Hazelnut', 'minuman', 'gelas', 9000, null),
  createProduct('23', 'Hazelnut', 'minuman', 'gelas', 9000, null),
  createProduct('24', 'Bubble Gum', 'minuman', 'gelas', 9000, null),
  createProduct('25', 'Taro', 'minuman', 'gelas', 9000, null),
  createProduct('26', 'Lemon Tea', 'minuman', 'gelas', 9000, null),
  createProduct('27', 'Lychee Tea', 'minuman', 'gelas', 9000, null),
  createProduct('28', 'Lychee Yakult', 'minuman', 'gelas', 10000, null),
  createProduct('29', 'Mango Yakult', 'minuman', 'gelas', 10000, null),

  // Minuman kemasan
  createProduct('30', 'Prima Cup', 'minuman', 'buah', 1000, 30, 10),
  createProduct('31', 'Prima Pet', 'minuman', 'botol', 4000, 20, 10),
  createProduct('32', 'TBL Pet', 'minuman', 'botol', 6000, 7, 10),
  createProduct('33', 'TBL Pack', 'minuman', 'buah', 4000, 15, 5),
  createProduct('34', 'TBL Kaca', 'minuman', 'botol', 4000, 0, 5),
  createProduct('35', 'FT Pet', 'minuman', 'botol', 6000, 12, 5),
  createProduct('36', 'FT Pack', 'minuman', 'buah', 4000, 4, 5),
  createProduct('37', 'FT Kaca', 'minuman', 'botol', 4000, 10, 5),

  // Es krim
  createProduct('38', 'Ice Cream', 'es_krim', 'buah', 4000, 15, 5),
];

// ==========================================
// PACKAGE DATA
// ==========================================

function createPackage(
  id: string,
  nama: string,
  harga: number,
  components: {
    productId: string;
    qty: number;
  }[],
): MenuPackage {
  const items = components.map((component) => {
    const product = MOCK_PRODUCTS.find(
      (item) => item.id === component.productId,
    );

    if (!product) {
      throw new Error(
        `Produk ${component.productId} tidak ditemukan`,
      );
    }

    return {
      paket_product_id: id,
      component_product_id: product.id,
      qty: component.qty,
      product,
    };
  });

  const trackedItems = items.filter(
    (item) => item.product.track_stock,
  );

  const hasInactiveItem = items.some(
    (item) => !item.product.is_active,
  );

  const hasUnknownStock = trackedItems.some(
    (item) => item.product.stok === null,
  );

  const kapasitas = hasInactiveItem
    ? 0
    : hasUnknownStock || trackedItems.length === 0
      ? null
      : Math.min(
          ...trackedItems.map((item) =>
            Math.floor(
              (item.product.stok ?? 0) / item.qty,
            ),
          ),
        );

  return {
    id,
    nama,
    kategori: 'paket',
    unit: 'paket',
    harga,
    is_active: true,
    track_stock: false,
    created_at: timestamp,
    updated_at: timestamp,
    items,
    kapasitas,
  };
}

export const MOCK_PACKAGES: MenuPackage[] = [
  createPackage(
    'P1',
    'Paket Besar Dada Atas',
    16500,
    [
      { productId: '1', qty: 1 },
      { productId: '6', qty: 1 },
    ],
  ),

  createPackage(
    'P2',
    'Paket Besar Paha Atas',
    16500,
    [
      { productId: '2', qty: 1 },
      { productId: '6', qty: 1 },
    ],
  ),

  createPackage(
    'P3',
    'Paket Hemat Paha Bawah',
    14750,
    [
      { productId: '4', qty: 1 },
      { productId: '6', qty: 1 },
    ],
  ),

  createPackage(
    'P4',
    'Paket Hemat Dada Bawah',
    14750,
    [
      { productId: '5', qty: 1 },
      { productId: '6', qty: 1 },
    ],
  ),

  createPackage(
    'P5',
    'Paket Sayap',
    15000,
    [
      { productId: '3', qty: 1 },
      { productId: '6', qty: 1 },
    ],
  ),

  createPackage(
    'P6',
    'Mix Platter',
    18000,
    [
      { productId: '8', qty: 1 },
      { productId: '9', qty: 1 },
      { productId: '10', qty: 1 },
    ],
  ),
];