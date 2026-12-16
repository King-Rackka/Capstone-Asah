import { describe, expect, it, vi } from 'vitest';

const state = vi.hoisted(() => ({ orders: {} as Record<string, string[]> }));

vi.mock('../src/lib/supabase.js', () => ({
  supabaseAdmin: () => ({
    from: (table: string) => {
      const query: Record<string, unknown> = {};
      for (const method of ['select', 'gte', 'lte', 'eq']) {
        query[method] = () => query;
      }
      query.order = (column: string) => {
        (state.orders[table] ??= []).push(column);
        return query;
      };
      query.range = async () => ({ data: [], error: null });
      query.then = (resolve: (value: { data: never[]; error: null }) => unknown) =>
        Promise.resolve({ data: [], error: null }).then(resolve);
      return query;
    },
  }),
}));

import { hourlyReport } from '../src/services/reports.service.js';

describe('urutan pagination laporan per jam', () => {
  it('mengurutkan seluruh kunci view sebelum mengambil halaman', async () => {
    state.orders = {};

    await hourlyReport('2026-11-01', '2026-11-30', true);

    const expected = ['tanggal', 'jam', 'product_id', 'is_dummy'];
    expect(state.orders.v_hourly_sales).toEqual(expected);
    expect(state.orders.v_hourly_frying).toEqual(expected);
  });
});
