import { describe, expect, it } from 'vitest';
import {
  assertKasirHanyaHariIni,
  wibRange,
  wibToday,
} from '../src/utils/wib.js';
import { AppError } from '../src/lib/errors.js';

describe('utils/wib', () => {
  it('wibToday mengembalikan format YYYY-MM-DD', () => {
    expect(wibToday()).toMatch(/^\d{4}-\d{2}-\d{2}$/);
  });

  it('wibRange mengonversi tanggal WIB ke rentang UTC', () => {
    const { startUtc, endUtc } = wibRange('2026-11-29');
    expect(startUtc).toBe('2026-11-28T17:00:00.000Z');
    expect(endUtc).toBe('2026-11-29T16:59:59.999Z');
  });

  it('wibRange menolak tanggal tidak valid', () => {
    expect(() => wibRange('2026-13-40')).toThrow(AppError);
    expect(() => wibRange('bukan-tanggal')).toThrow(AppError);
  });

  it('kasir hanya boleh melihat hari ini; owner bebas', () => {
    const today = '2026-11-29';
    const kemarin = '2026-11-28';

    expect(() => assertKasirHanyaHariIni('kasir', today, today)).not.toThrow();
    expect(() => assertKasirHanyaHariIni('kasir', kemarin, today)).toThrow(AppError);
    expect(() => assertKasirHanyaHariIni('owner', kemarin, today)).not.toThrow();
  });
});
