import { describe, expect, it } from 'vitest';
import { resolveRequestUrl } from '../api/url.js';

describe('resolveRequestUrl (rewrite Vercel)', () => {
  it('mempertahankan query lain saat original dipakai', () => {
    expect(resolveRequestUrl('/api/index?original=/api/v1/reports/daily&date=2026-12-01'))
      .toBe('/api/v1/reports/daily?date=2026-12-01');
  });

  it('mempertahankan beberapa parameter query', () => {
    expect(resolveRequestUrl('/api/index?original=/api/v1/reports/hourly&from=2026-12-01&to=2026-12-02'))
      .toBe('/api/v1/reports/hourly?from=2026-12-01&to=2026-12-02');
  });

  it('mempertahankan filter lokasi stok', () => {
    expect(resolveRequestUrl('/api/index?original=/api/v1/stock&location=freezer'))
      .toBe('/api/v1/stock?location=freezer');
  });

  it('kembali ke path asli saat tidak ada query lain', () => {
    expect(resolveRequestUrl('/api/index?original=/api/v1/stock')).toBe('/api/v1/stock');
  });

  it('menggabungkan query yang sudah ada di original', () => {
    expect(resolveRequestUrl('/api/index?original=/api/v1/stock%3Flocation%3Dfreezer&limit=5'))
      .toBe('/api/v1/stock?location=freezer&limit=5');
  });

  it('menambahkan prefix /api/v1 saat original tidak ada', () => {
    expect(resolveRequestUrl('/reports/daily?date=2026-12-01'))
      .toBe('/api/v1/reports/daily?date=2026-12-01');
  });
});
