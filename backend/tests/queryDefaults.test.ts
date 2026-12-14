import { afterEach, describe, expect, it, vi } from 'vitest';
import { logsQuery } from '../src/routes/chat.js';
import { forecastQuery } from '../src/routes/forecasts.js';
import { salesSummaryQuery } from '../src/routes/internal.js';
import { dailyQuery, rangeQuery } from '../src/routes/reports.js';
import { listQuery } from '../src/routes/reviews.js';
import { movementsQuery } from '../src/routes/stock.js';

// 23:59 WIB 14 Des dan 00:01 WIB 15 Des.
const LATE_NIGHT = '2026-12-14T16:59:00Z';
const AFTER_MIDNIGHT = '2026-12-14T17:01:00Z';

function at(iso: string) {
  vi.useFakeTimers();
  vi.setSystemTime(new Date(iso));
}

afterEach(() => {
  vi.useRealTimers();
});

describe('default tanggal WIB dihitung saat validasi', () => {
  it('reports: daily dan range mengikuti pergantian hari', () => {
    at(LATE_NIGHT);
    expect(dailyQuery.validate({}).value.date).toBe('2026-12-14');
    expect(rangeQuery.validate({}).value.from).toBe('2026-12-14');
    expect(rangeQuery.validate({}).value.to).toBe('2026-12-14');

    at(AFTER_MIDNIGHT);
    expect(dailyQuery.validate({}).value.date).toBe('2026-12-15');
    expect(rangeQuery.validate({}).value.from).toBe('2026-12-15');
    expect(rangeQuery.validate({}).value.to).toBe('2026-12-15');
  });

  it('reviews, stock, dan chat-logs: from/to mengikuti pergantian hari', () => {
    at(LATE_NIGHT);
    expect(listQuery.validate({}).value.from).toBe('2026-12-14');
    expect(movementsQuery.validate({}).value.to).toBe('2026-12-14');
    expect(logsQuery.validate({}).value.from).toBe('2026-12-14');

    at(AFTER_MIDNIGHT);
    expect(listQuery.validate({}).value.from).toBe('2026-12-15');
    expect(movementsQuery.validate({}).value.to).toBe('2026-12-15');
    expect(logsQuery.validate({}).value.from).toBe('2026-12-15');
  });

  it('internal dan forecasts: date mengikuti pergantian hari', () => {
    at(LATE_NIGHT);
    expect(salesSummaryQuery.validate({}).value.date).toBe('2026-12-14');
    expect(forecastQuery.validate({}).value.date).toBe('2026-12-14');

    at(AFTER_MIDNIGHT);
    expect(salesSummaryQuery.validate({}).value.date).toBe('2026-12-15');
    expect(forecastQuery.validate({}).value.date).toBe('2026-12-15');
  });
});
