import { afterEach, describe, expect, it, vi } from 'vitest';
import { resetEnvCache } from '../src/config/env.js';
import { AppError } from '../src/lib/errors.js';
import { verifyInternalToken } from '../src/middleware/internalToken.js';

const TOKEN = 't'.repeat(32);

function request(authorization?: string) {
  return {
    headers: authorization ? { authorization } : {},
  } as unknown as Parameters<typeof verifyInternalToken>[0];
}

function call(authorization?: string) {
  const next = vi.fn();
  verifyInternalToken(
    request(authorization),
    {} as Parameters<typeof verifyInternalToken>[1],
    next,
  );
  return next;
}

describe('verifyInternalToken', () => {
  afterEach(() => {
    delete process.env.INTERNAL_SERVICE_TOKEN;
    resetEnvCache();
  });

  it('membalas 503 saat token server belum diset', () => {
    delete process.env.INTERNAL_SERVICE_TOKEN;
    resetEnvCache();

    const next = call(`Bearer ${TOKEN}`);
    const error = next.mock.calls[0]![0] as AppError;

    expect(error).toBeInstanceOf(AppError);
    expect(error.code).toBe('AI_UNAVAILABLE');
    expect(error.status).toBe(503);
  });

  it('membalas 401 tanpa token', () => {
    process.env.INTERNAL_SERVICE_TOKEN = TOKEN;
    resetEnvCache();

    const next = call();
    const error = next.mock.calls[0]![0] as AppError;

    expect(error.code).toBe('UNAUTHORIZED');
    expect(error.status).toBe(401);
  });

  it('membalas 401 saat token salah', () => {
    process.env.INTERNAL_SERVICE_TOKEN = TOKEN;
    resetEnvCache();

    const next = call('Bearer salah');
    const error = next.mock.calls[0]![0] as AppError;

    expect(error.code).toBe('UNAUTHORIZED');
    expect(error.status).toBe(401);
  });

  it('meneruskan request dengan token benar', () => {
    process.env.INTERNAL_SERVICE_TOKEN = TOKEN;
    resetEnvCache();

    const next = call(`Bearer ${TOKEN}`);

    expect(next).toHaveBeenCalledWith();
  });
});
