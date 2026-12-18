import { beforeEach, describe, expect, it, vi } from 'vitest';

const state = vi.hoisted(() => ({ admin: {} as any }));

vi.mock('../src/lib/supabase.js', () => ({
  supabaseAdmin: () => state.admin,
}));

import * as productsService from '../src/services/products.service.js';
import * as storeService from '../src/services/store.service.js';

function productsAdmin(product: Record<string, unknown> | null, balances: unknown[], updateResult: unknown) {
  const update = vi.fn(() => ({
    eq: () => ({
      select: () => ({
        maybeSingle: async () => ({ data: updateResult, error: null }),
      }),
    }),
  }));
  return {
    update,
    admin: {
      from: (table: string) => {
        if (table === 'products') {
          return {
            select: () => ({
              eq: () => ({
                maybeSingle: async () => ({ data: product, error: null }),
              }),
            }),
            update,
          };
        }
        if (table === 'stock_balances') {
          return {
            select: () => ({
              eq: () => ({
                gt: async () => ({ data: balances, error: null }),
              }),
            }),
          };
        }
        throw new Error(`Unexpected table: ${table}`);
      },
    },
  };
}

beforeEach(() => {
  state.admin = {};
});

describe('penonaktifan produk', () => {
  it('menolak menonaktifkan produk yang masih bersaldo', async () => {
    const { admin, update } = productsAdmin(
      { id: 'p1', nama: 'Paha Atas', unit: 'potong', is_active: true },
      [{ location: 'freezer', qty: 4 }, { location: 'etalase', qty: 2 }],
      null,
    );
    state.admin = admin;

    await expect(productsService.updateProduct('p1', { is_active: false })).rejects.toMatchObject({
      code: 'PRODUCT_HAS_STOCK',
      status: 409,
    });
    await expect(productsService.updateProduct('p1', { is_active: false })).rejects.toThrow(
      'Menu "Paha Atas" masih memiliki stok 6 potong di freezer, etalase',
    );
    expect(update).not.toHaveBeenCalled();
  });

  it('mengizinkan menonaktifkan produk yang saldonya nol', async () => {
    const updated = { id: 'p1', nama: 'Paha Atas', kategori: 'potongan_ayam', unit: 'potong', harga: 10000, is_active: false, track_stock: true };
    const { admin, update } = productsAdmin(
      { id: 'p1', nama: 'Paha Atas', unit: 'potong', is_active: true },
      [],
      updated,
    );
    state.admin = admin;

    await expect(productsService.updateProduct('p1', { is_active: false })).resolves.toEqual(updated);
    expect(update).toHaveBeenCalledTimes(1);
  });

  it('tidak memeriksa saldo bila produk sudah nonaktif', async () => {
    const updated = { id: 'p1', nama: 'Paha Atas Baru', kategori: 'potongan_ayam', unit: 'potong', harga: 10000, is_active: false, track_stock: true };
    const { admin } = productsAdmin(
      { id: 'p1', nama: 'Paha Atas', unit: 'potong', is_active: false },
      [{ location: 'etalase', qty: 2 }],
      updated,
    );
    state.admin = admin;

    await expect(productsService.updateProduct('p1', { nama: 'Paha Atas Baru', is_active: false })).resolves.toEqual(updated);
  });
});

describe('item tutup toko', () => {
  it('memuat ayam nonaktif bersaldo etalase dan menyaring produk lain', async () => {
    state.admin = {
      from: () => ({
        select: () => ({
          eq: () => ({
            gt: async () => ({
              data: [
                { product_id: 'p2', qty: 3, products: { nama: 'Paha Bawah', kategori: 'potongan_ayam', track_stock: true, is_active: false } },
                { product_id: 'p1', qty: 5, products: { nama: 'Dada Atas', kategori: 'potongan_ayam', track_stock: true, is_active: true } },
                { product_id: 'p3', qty: 4, products: { nama: 'Es Teh', kategori: 'minuman', track_stock: true, is_active: true } },
                { product_id: 'p4', qty: 1, products: { nama: 'Tanpa Stok', kategori: 'potongan_ayam', track_stock: false, is_active: true } },
                { product_id: 'p5', qty: 2, products: null },
              ],
              error: null,
            }),
          }),
        }),
      }),
    };

    const items = await storeService.closingItems();

    expect(items).toEqual([
      { product_id: 'p1', nama: 'Dada Atas', qty: 5, is_active: true },
      { product_id: 'p2', nama: 'Paha Bawah', qty: 3, is_active: false },
    ]);
  });
});
