import { describe, expect, it } from 'vitest';
import { aggregateTopItems } from '../src/services/reports.service.js';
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
