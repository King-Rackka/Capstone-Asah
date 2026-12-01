import { describe, expect, it } from 'vitest';
import {
  aggregateSalesSummary,
  buildStockSummaryItems,
} from '../src/services/internal.service.js';

describe('buildStockSummaryItems (spec /internal/stock-summary)', () => {
  const products = [
    { id: 'dada', nama: 'Dada Atas', kategori: 'potongan_ayam', unit: 'potong', track_stock: true },
    { id: 'esteh', nama: 'Es Teh', kategori: 'minuman', unit: 'gelas', track_stock: false },
  ];

  it('track_stock=false dikirim tanpa qty/location/min_stock dan is_below_min false', () => {
    const items = buildStockSummaryItems(products, [
      { product_id: 'dada', location: 'freezer', qty: 10, min_stock: null, is_below_min: false },
      { product_id: 'dada', location: 'etalase', qty: 4, min_stock: 2, is_below_min: false },
    ]);

    const esTeh = items.find((i) => i.product_name === 'Es Teh')!;
    expect(esTeh).toEqual({
      product_id: 'esteh',
      product_name: 'Es Teh',
      kategori: 'minuman',
      location: null,
      qty: null,
      unit: 'gelas',
      min_stock: null,
      is_below_min: false,
      track_stock: false,
    });
  });

  it('produk berstok muncul per lokasi dengan ambang dan is_below_min', () => {
    const items = buildStockSummaryItems(products, [
      { product_id: 'dada', location: 'freezer', qty: 10, min_stock: null, is_below_min: false },
      { product_id: 'dada', location: 'etalase', qty: 2, min_stock: 2, is_below_min: true },
    ]);
    const dada = items.filter((i) => i.product_name === 'Dada Atas');
    expect(dada).toHaveLength(2);
    expect(dada.find((i) => i.location === 'etalase')).toMatchObject({
      qty: 2,
      min_stock: 2,
      is_below_min: true,
      track_stock: true,
    });
  });

  it('produk berstok tanpa baris saldo dikirim sebagai qty 0 (bukan hilang)', () => {
    const items = buildStockSummaryItems(
      [{ id: 'perkedel', nama: 'Perkedel', kategori: 'perkedel', unit: 'buah', track_stock: true }],
      [],
    );
    expect(items).toEqual([
      expect.objectContaining({ product_name: 'Perkedel', location: 'gudang', qty: 0, track_stock: true }),
    ]);
  });

  it('produk kategori paket tidak ikut di items', () => {
    const items = buildStockSummaryItems(
      [{ id: 'pkt', nama: 'Paket Uji', kategori: 'paket', unit: 'paket', track_stock: true }],
      [],
    );
    expect(items).toHaveLength(0);
  });
});

describe('aggregateSalesSummary (spec /internal/sales-summary)', () => {
  it('menjumlahkan omzet dan transaksi; hari tanpa penjualan = 0', () => {
    expect(aggregateSalesSummary([])).toEqual({ total_omzet: 0, jumlah_transaksi: 0 });
    expect(
      aggregateSalesSummary([
        { total_omzet: '38000', jumlah_transaksi: 1 },
        { total_omzet: '8000', jumlah_transaksi: 1 },
      ]),
    ).toEqual({ total_omzet: 46000, jumlah_transaksi: 2 });
  });
});
