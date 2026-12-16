import { afterEach, describe, expect, it } from 'vitest';
import { getEnv, resetEnvCache } from '../src/config/env.js';

describe('config/env', () => {
  afterEach(() => {
    resetEnvCache();
  });

  it('memakai nilai default yang aman', () => {
    const env = getEnv();
    expect(env.PORT).toBe(3000);
    expect(env.INCLUDE_DUMMY_DATA).toBe(false);
    expect(env.CORS_ORIGIN).toBe('http://localhost:5173');
    expect(env.NODE_ENV).toBe('test');
  });

  it('memberi default kosong untuk token service opsional', () => {
    const saved = {
      ai: process.env.AI_SERVICE_TOKEN,
      internal: process.env.INTERNAL_SERVICE_TOKEN,
    };
    delete process.env.AI_SERVICE_TOKEN;
    delete process.env.INTERNAL_SERVICE_TOKEN;
    resetEnvCache();

    try {
      const env = getEnv();
      expect(env.AI_SERVICE_TOKEN).toBe('');
      expect(env.INTERNAL_SERVICE_TOKEN).toBe('');
    } finally {
      if (saved.ai === undefined) delete process.env.AI_SERVICE_TOKEN;
      else process.env.AI_SERVICE_TOKEN = saved.ai;
      if (saved.internal === undefined) delete process.env.INTERNAL_SERVICE_TOKEN;
      else process.env.INTERNAL_SERVICE_TOKEN = saved.internal;
      resetEnvCache();
    }
  });

  it('menolak env tanpa kredensial Supabase', () => {
    const saved = {
      url: process.env.SUPABASE_URL,
      anon: process.env.SUPABASE_ANON_KEY,
      service: process.env.SUPABASE_SERVICE_KEY,
    };
    delete process.env.SUPABASE_URL;
    delete process.env.SUPABASE_ANON_KEY;
    delete process.env.SUPABASE_SERVICE_KEY;
    resetEnvCache();

    expect(() => getEnv()).toThrow(/ENV tidak valid/);

    process.env.SUPABASE_URL = saved.url;
    process.env.SUPABASE_ANON_KEY = saved.anon;
    process.env.SUPABASE_SERVICE_KEY = saved.service;
  });
});
