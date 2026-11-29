import { describe, expect, it } from 'vitest';
import { toAppError } from '../src/lib/pgError.js';

describe('toAppError', () => {
  it('memetakan P0001 berprefix kode kontrak', () => {
    const err = toAppError({
      code: 'P0001',
      message: 'STOCK_INSUFFICIENT: stok Dada Atas di etalase sisa 1, butuh 2',
    });
    expect(err.code).toBe('STOCK_INSUFFICIENT');
    expect(err.status).toBe(409);
    expect(err.message).toBe('stok Dada Atas di etalase sisa 1, butuh 2');
  });

  it('mengenali semua kode kontrak yang dipancarkan fungsi Postgres', () => {
    for (const code of ['TOTAL_MISMATCH', 'STORE_CLOSED', 'STORE_ALREADY_CLOSED', 'OPNAME_LOCKED']) {
      const err = toAppError({ code: 'P0001', message: `${code}: detail` });
      expect(err.code).toBe(code);
    }
  });

  it('P0001 dengan prefix tak dikenal menjadi 500', () => {
    const err = toAppError({ code: 'P0001', message: 'hal aneh terjadi' });
    expect(err.code).toBe('INTERNAL_ERROR');
    expect(err.status).toBe(500);
  });

  it('kode constraint Postgres menjadi VALIDATION_ERROR', () => {
    expect(toAppError({ code: '23505', message: 'duplicate key' }).code).toBe('VALIDATION_ERROR');
    expect(toAppError({ code: '23503', message: 'fk' }).status).toBe(400);
    expect(toAppError({ code: '22P02', message: 'invalid input' }).status).toBe(400);
  });

  it('error tak dikenal menjadi INTERNAL_ERROR', () => {
    const err = toAppError(new Error('boom'));
    expect(err.code).toBe('INTERNAL_ERROR');
    expect(err.status).toBe(500);
  });
});
