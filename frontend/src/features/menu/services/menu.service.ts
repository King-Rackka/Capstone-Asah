
import api from '../../../services/api';
import { isAxiosError } from 'axios';

import type {
  ApiResponse,
  ApiProduct,
  ApiStock,
  ProductsResponse,
  MenuData,
  MenuProduct,
  MenuPackage,
  MenuCategory,
  MenuUnit,
  StockLocation,
  CreateProductRequest,
  UpdateProductRequest,
  ProductMutationResponse,
  ThresholdRequest,
  PackageRecipeItem,
} from '../types/menu.types';

// ==========================================
// AUTH CONFIG
// ==========================================

function authConfig(accessToken: string) {
  return {
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  };
}

// ==========================================
// ERROR HANDLER
// ==========================================

export function getMenuError(error: unknown): string {
  if (isAxiosError(error)) {
    if (error.response?.status === 401) {
      return error.response.data?.error?.message ?? 'Autentikasi gagal. Silakan login kembali.';
    }

    if (error.response?.status === 403) {
      return 'Kamu tidak memiliki izin melakukan tindakan ini.';
    }

    if (!error.response) {
      return 'Tidak dapat terhubung ke server. Periksa koneksi dan muat ulang data sebelum mencoba lagi.';
    }

    return (
      error.response.data?.error?.message ??
      'Terjadi kesalahan pada server.'
    );
  }

  if (error instanceof Error) {
    return error.message;
  }

  return 'Terjadi kesalahan yang tidak diketahui.';
}

// ==========================================
// MAP MENU PRODUCT
// ==========================================

function mapMenuProduct(
  product: ApiProduct,
  stocks: ApiStock[],
): MenuProduct {
  const lokasi: StockLocation | null =
    !product.track_stock
      ? null
      : product.kategori === 'potongan_ayam'
        ? 'etalase'
        : 'gudang';

  const stock = stocks.find(
    (item) =>
      item.product_id === product.id &&
      item.location === lokasi,
  );

  return {
    id: product.id,
    nama: product.nama,
    kategori: product.kategori as MenuCategory,
    unit: product.unit as MenuUnit,
    harga: Number(product.harga),
    is_active: product.is_active,
    track_stock: product.track_stock,

    stok: product.track_stock
      ? stock?.qty ?? null
      : null,

    min_stock: lokasi
      ? product.ambang_minimum?.[lokasi] ?? null
      : null,

    lokasi,
  };
}

// ==========================================
// GET MENU DATA
// ==========================================

export async function getMenuData(
  accessToken: string,
  signal?: AbortSignal,
  includeInactive = false,
): Promise<MenuData> {
  const stockConfig = {
    ...authConfig(accessToken),
    signal,
  };
  const productsConfig = includeInactive
    ? { ...stockConfig, params: { include_inactive: 'true' } }
    : stockConfig;

  const [productsResponse, stockResponse] =
    await Promise.all([
      api.get<ApiResponse<ProductsResponse>>(
        '/products',
        productsConfig,
      ),

      api.get<ApiResponse<ApiStock[]>>(
        '/stock',
        stockConfig,
      ),
    ]);

  const data = productsResponse.data.data;
  const stocks = stockResponse.data.data;

  const products: MenuProduct[] = data.products
    .filter((product) => product.kategori !== 'paket')
    .map((product) => mapMenuProduct(product, stocks));

  const productMap = new Map(
    products.map((product) => [
      product.id,
      product,
    ]),
  );

  const packages: MenuPackage[] = data.products
    .filter((product) => product.kategori === 'paket')
    .map((product) => {
      const detail = data.paket.find(
        (item) => item.product_id === product.id,
      );

      return {
        id: product.id,
        nama: product.nama,
        kategori: 'paket',
        unit: 'paket',
        harga: Number(product.harga),
        is_active: product.is_active,
        track_stock: product.track_stock,

        kapasitas:
          detail?.ketersediaan?.available ?? null,

        items: (detail?.komposisi ?? []).map(
          (component) => ({
            paket_product_id: product.id,

            component_product_id:
              component.product_id,

            qty: component.qty,

            product:
              productMap.get(component.product_id) ??
              {
                id: component.product_id,
                nama:
                  component.nama ??
                  'Komponen tidak aktif',
                kategori: 'lainnya',
                unit: 'buah',
                harga: 0,
                is_active: false,
                track_stock: false,
                stok: null,
                min_stock: null,
                lokasi: null,
              },
          }),
        ),
      };
    });

  return {
    products,
    packages,
  };
}

// ==========================================
// CREATE PRODUCT
// ==========================================

export async function createProduct(
  payload: CreateProductRequest,
  accessToken: string,
): Promise<ProductMutationResponse> {
  const response = await api.post<
    ApiResponse<ProductMutationResponse>
  >(
    '/products',
    payload,
    authConfig(accessToken),
  );

  return response.data.data;
}

// ==========================================
// UPDATE PRODUCT
// ==========================================

export async function updateProduct(
  id: string,
  payload: UpdateProductRequest,
  accessToken: string,
): Promise<ProductMutationResponse> {
  const response = await api.put<
    ApiResponse<ProductMutationResponse>
  >(
    `/products/${id}`,
    payload,
    authConfig(accessToken),
  );

  return response.data.data;
}

// ==========================================
// DELETE PRODUCT
// ==========================================

export async function deleteProduct(
  id: string,
  accessToken: string,
): Promise<void> {
  await api.delete(
    `/products/${id}`,
    authConfig(accessToken),
  );
}

// ==========================================
// UPDATE STOCK THRESHOLDS
// ==========================================

export async function updateThresholds(
  items: ThresholdRequest[],
  accessToken: string,
): Promise<void> {
  await api.put(
    '/stock/thresholds',
    { items },
    authConfig(accessToken),
  );
}
export async function updatePackageRecipe(id: string, items: PackageRecipeItem[], accessToken: string): Promise<void> {
  await api.put(`/paket/${id}/items`, { items }, authConfig(accessToken));
}
