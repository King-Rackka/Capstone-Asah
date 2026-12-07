import { describe, expect, it } from 'vitest';
import { correctionsBatchSchema, perkedelProductionSchema } from '../src/routes/stock.js';

const clientRef = '1618d59f-f85a-4ef0-bf4d-7e32b128bdff';
const productId = 'f3192e04-3b2d-45d0-adf2-c819fb233759';

describe('FS-06 perkedel-production', () => {
  const production = { client_ref: clientRef, items: [{ product_id: productId, qty: 10 }] };

  it.each([[600, 399], [1, 0], [0, 1]])('menerima bahan %i + %i', (used_cut, used_left) => {
    const { error } = perkedelProductionSchema.validate({ ...production, used_cut, used_left });
    expect(error).toBeUndefined();
  });

  it('menolak total bahan 1000', () => {
    const { error } = perkedelProductionSchema.validate({ ...production, used_cut: 600, used_left: 400 });
    expect(error?.details[0]?.message).toBe('total bahan maksimal 999');
  });

  it('menolak produksi tanpa bahan', () => {
    const { error } = perkedelProductionSchema.validate({ ...production, used_cut: 0, used_left: 0 });
    expect(error?.details[0]?.message).toBe('total bahan minimal 1');
  });
});

describe('FS-06 corrections-batch', () => {
  const item = { product_id: productId, location: 'freezer', expected_qty: 10, actual_qty: 8 };
  const batch = { client_ref: clientRef, reason: 'Hasil hitung fisik', items: [item] };

  it('menerima beberapa baris koreksi', () => {
    const { error } = correctionsBatchSchema.validate({
      ...batch,
      items: [item, { ...item, location: 'etalase', expected_qty: 3, actual_qty: 2 }],
    });
    expect(error).toBeUndefined();
  });

  it.each([-1, 1.5, 10000])('menolak actual_qty=%s', (actual_qty) => {
    const { error } = correctionsBatchSchema.validate({ ...batch, items: [{ ...item, actual_qty }] });
    expect(error?.details[0]?.path).toEqual(['items', 0, 'actual_qty']);
  });

  it('menolak batch kosong', () => {
    const { error } = correctionsBatchSchema.validate({ ...batch, items: [] });
    expect(error?.details[0]?.path).toEqual(['items']);
  });

  it('menolak alasan yang hanya berisi spasi', () => {
    const { error } = correctionsBatchSchema.validate({ ...batch, reason: '     ' });
    expect(error?.details[0]?.path).toEqual(['reason']);
  });
});
