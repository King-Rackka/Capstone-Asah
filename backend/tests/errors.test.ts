import { describe, expect, it } from 'vitest';
import { AppError } from '../src/lib/errors.js';

describe('AppError', () => {
  it('memetakan kode kontrak ke status HTTP', () => {
    expect(new AppError('VALIDATION_ERROR', 'x').status).toBe(400);
    expect(new AppError('UNAUTHORIZED', 'x').status).toBe(401);
    expect(new AppError('FORBIDDEN', 'x').status).toBe(403);
    expect(new AppError('NOT_FOUND', 'x').status).toBe(404);
    expect(new AppError('STOCK_INSUFFICIENT', 'x').status).toBe(409);
    expect(new AppError('TOTAL_MISMATCH', 'x').status).toBe(409);
    expect(new AppError('STORE_CLOSED', 'x').status).toBe(409);
    expect(new AppError('PRODUCT_HAS_HISTORY', 'x').status).toBe(409);
    expect(new AppError('AI_ERROR', 'x').status).toBe(502);
    expect(new AppError('AI_UNAVAILABLE', 'x').status).toBe(503);
    expect(new AppError('INTERNAL_ERROR', 'x').status).toBe(500);
  });
});
