import { afterEach, describe, expect, it } from 'vitest';
import { resetEnvCache } from '../src/config/env.js';
import { aiFetch } from '../src/lib/aiClient.js';
import { AppError } from '../src/lib/errors.js';

describe('aiFetch konfigurasi', () => {
  afterEach(() => {
    delete process.env.AI_SERVICE_URL;
    delete process.env.AI_SERVICE_TOKEN;
    resetEnvCache();
  });

  it('membalas 503 saat AI service belum dikonfigurasi', async () => {
    delete process.env.AI_SERVICE_URL;
    delete process.env.AI_SERVICE_TOKEN;
    resetEnvCache();

    const error = await aiFetch('/chat', { text: 'cek stok' }).catch((e: unknown) => e);

    expect(error).toBeInstanceOf(AppError);
    expect((error as AppError).code).toBe('AI_UNAVAILABLE');
    expect((error as AppError).status).toBe(503);
  });
});
