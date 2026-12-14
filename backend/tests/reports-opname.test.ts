import { describe, expect, it } from 'vitest';
import { aggregateHourlyFrying, aggregateHourlySales, aggregateProductSales, aggregateTopItems, hasDummyRows, readAllPages } from '../src/services/reports.service.js';

describe('penanda data contoh laporan', () => {
  it('aktif hanya jika baris laporan benar-benar memuat is_dummy true', () => {
    expect(hasDummyRows([])).toBe(false);
    expect(hasDummyRows([{ is_dummy: false }, { is_dummy: false }])).toBe(false);
    expect(hasDummyRows([{ is_dummy: false }, { is_dummy: true }])).toBe(true);
  });
});

describe('agregasi laporan per jam', () => {
  const chickenIds = new Set(['ayam-1', 'ayam-2']);

  it('menjumlahkan qty dan omzet per jam hanya untuk kategori potongan ayam', () => {
    const result = aggregateHourlySales([
      { tanggal: '2026-12-14', jam: 11, product_id: 'ayam-1', qty: 3, omzet: 45000 },
      { tanggal: '2026-12-14', jam: 11, product_id: 'ayam-2', qty: 2, omzet: 30000 },
      { tanggal: '2026-12-14', jam: 12, product_id: 'minuman', qty: 4, omzet: 20000 },
      { tanggal: '2026-12-14', jam: 10, product_id: 'ayam-1', qty: 1, omzet: 15000 },
    ], chickenIds);
    expect(result).toEqual([
      { jam: 10, qty: 1, omzet: 15000 },
      { jam: 11, qty: 5, omzet: 75000 },
    ]);
  });

  it('menjumlahkan penggorengan per jam dan mengecualikan produk non-ayam', () => {
    const result = aggregateHourlyFrying([
      { tanggal: '2026-12-14', jam: 11, product_id: 'ayam-1', qty_goreng: 6 },
      { tanggal: '2026-12-14', jam: 11, product_id: 'ayam-2', qty_goreng: 4 },
      { tanggal: '2026-12-14', jam: 12, product_id: 'minuman', qty_goreng: 20 },
    ], chickenIds);
    expect(result).toEqual([{ jam: 11, qty_goreng: 10 }]);
  });
});

describe('pagination laporan', () => {
  it('membaca halaman berikutnya saat view melewati batas 1.000 baris', async () => {
    const ranges: [number, number][] = [];
    const result = await readAllPages<number>(async (start, end) => {
      ranges.push([start, end]);
      return {
        data: start === 0 ? Array.from({ length: 1000 }, (_, index) => index) : [1000],
        error: null,
      };
    });
    expect(ranges).toEqual([[0, 999], [1000, 1999]]);
    expect(result).toHaveLength(1001);
    expect(result.at(-1)).toBe(1000);
  });
});
import { computeOpnameAccuracy } from '../src/services/opname.service.js';

describe('aggregateTopItems', () => {
  it('menjumlahkan per produk, mengurutkan, dan membatasi jumlah', () => {
    const names = new Map([
      ['p1', 'Dada Atas'],
      ['p2', 'Paha Atas'],
      ['p3', 'Sayap'],
    ]);
    const rows = [
      { product_id: 'p1', qty: 5, omzet: 60000 },
      { product_id: 'p2', qty: 9, omzet: 99000 },
      { product_id: 'p1', qty: 7, omzet: 84000 },
      { product_id: 'p3', qty: 3, omzet: 30000 },
    ];
    const result = aggregateTopItems(rows, names, 2);
    expect(result).toEqual([
      { product_id: 'p1', nama: 'Dada Atas', qty: 12 },
      { product_id: 'p2', nama: 'Paha Atas', qty: 9 },
    ]);
  });
});

describe('aggregateProductSales', () => {
  it('mengurutkan produk sepanjang rentang dan tetap menyertakan produk tanpa penjualan', () => {
    const result = aggregateProductSales([
      { product_id: 'p1', qty: 2, omzet: 20000 },
      { product_id: 'p1', qty: 3, omzet: 30000 },
      { product_id: 'p2', qty: 1, omzet: 10000 },
    ], [
      { id: 'p1', nama: 'Dada' },
      { id: 'p2', nama: 'Paha' },
      { id: 'p3', nama: 'Sayap' },
    ]);
    expect(result).toEqual([
      { product_id: 'p1', nama: 'Dada', qty: 5 },
      { product_id: 'p2', nama: 'Paha', qty: 1 },
      { product_id: 'p3', nama: 'Sayap', qty: 0 },
    ]);
  });
});

describe('computeOpnameAccuracy', () => {
  it('akurasi per kategori sesuai rumus 1 - Σ|diff|/Σsystem', () => {
    const result = computeOpnameAccuracy([
      { product_id: 'a', location: 'etalase', system_qty: 400, physical_qty: 388, kategori: 'potongan_ayam' },
      { product_id: 'b', location: 'etalase', system_qty: 100, physical_qty: 100, kategori: 'potongan_ayam' },
      { product_id: 'c', location: 'gudang', system_qty: 10, physical_qty: 8, kategori: 'nasi' },
    ]);
    expect(result['potongan_ayam']).toBe(0.976);
    expect(result['nasi']).toBe(0.8);
  });

  it('item belum diisi tidak ikut dihitung; pembagi nol menghasilkan null', () => {
    const result = computeOpnameAccuracy([
      { product_id: 'a', location: 'etalase', system_qty: 400, physical_qty: null, kategori: 'potongan_ayam' },
      { product_id: 'b', location: 'gudang', system_qty: 0, physical_qty: 0, kategori: 'perkedel' },
    ]);
    expect(result['potongan_ayam']).toBeUndefined();
    expect(result['perkedel']).toBeNull();
  });
});
