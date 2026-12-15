import { afterEach, describe, expect, it, vi } from 'vitest';
import { resetEnvCache } from '../src/config/env.js';
import { aiFetch } from '../src/lib/aiClient.js';
import { AppError } from '../src/lib/errors.js';

const TOKEN = 't'.repeat(32);

function configure() {
  process.env.AI_SERVICE_URL = 'https://ai.test';
  process.env.AI_SERVICE_TOKEN = TOKEN;
  resetEnvCache();
}

function reply(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json' },
  });
}

async function call(): Promise<AppError> {
  return (await aiFetch('/chat', { text: 'cek stok' }).catch((error: unknown) => error)) as AppError;
}

afterEach(() => {
  vi.unstubAllGlobals();
  delete process.env.AI_SERVICE_URL;
  delete process.env.AI_SERVICE_TOKEN;
  resetEnvCache();
});

describe('aiFetch memetakan detail.code AI service', () => {
  it('503 CHAT_UNAVAILABLE menjadi AI_UNAVAILABLE', async () => {
    configure();
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(reply(503, {
      detail: { code: 'CHAT_UNAVAILABLE', message: 'Layanan chatbot belum tersedia.' },
    })));

    const error = await call();

    expect(error).toBeInstanceOf(AppError);
    expect(error.code).toBe('AI_UNAVAILABLE');
    expect(error.status).toBe(503);
    expect(error.message).toBe('Layanan chatbot belum tersedia.');
  });

  it('503 BACKEND_UNAVAILABLE menjadi AI_UNAVAILABLE dengan pesan jelas', async () => {
    configure();
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(reply(503, {
      detail: { code: 'BACKEND_UNAVAILABLE', message: 'Data backend belum tersedia.' },
    })));

    const error = await call();

    expect(error.code).toBe('AI_UNAVAILABLE');
    expect(error.status).toBe(503);
    expect(error.message).toBe('Data backend belum tersedia. Silakan coba lagi.');
  });

  it('503 tanpa detail.code tetap AI_ERROR 502 dengan pesan umum', async () => {
    configure();
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(reply(503, {
      detail: { code: 'OTHER', message: 'Service authentication is not configured.' },
    })));

    const error = await call();

    expect(error.code).toBe('AI_ERROR');
    expect(error.status).toBe(502);
    expect(error.message).toBe('AI service gagal memproses permintaan');
  });

  it('500 tetap AI_ERROR 502 dan tidak meneruskan pesan mentah AI service', async () => {
    configure();
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(reply(500, {
      detail: 'Service authentication is not configured.',
    })));

    const error = await call();

    expect(error.code).toBe('AI_ERROR');
    expect(error.status).toBe(502);
    expect(error.message).toBe('AI service gagal memproses permintaan');
    expect(error.message).not.toContain('Service authentication');
  });

  it('422 tetap VALIDATION_ERROR', async () => {
    configure();
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(reply(422, { detail: [] })));

    const error = await call();

    expect(error.code).toBe('VALIDATION_ERROR');
    expect(error.status).toBe(400);
  });

  it('401 AI service menjadi AI_ERROR, bukan 401 user', async () => {
    configure();
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(reply(401, { detail: 'Invalid token' })));

    const error = await call();

    expect(error.code).toBe('AI_ERROR');
    expect(error.status).toBe(502);
  });

  it('200 mengembalikan JSON apa adanya', async () => {
    configure();
    const body = { intent: 'cek_stok_potongan', answer: 'ok' };
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(reply(200, body)));

    await expect(aiFetch('/chat', {})).resolves.toEqual({ status: 200, json: body });
  });

  it('koneksi gagal menjadi AI_UNAVAILABLE', async () => {
    configure();
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('network')));

    const error = await call();

    expect(error.code).toBe('AI_UNAVAILABLE');
    expect(error.status).toBe(503);
  });
});
