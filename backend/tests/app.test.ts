import { beforeEach, describe, expect, it, vi } from 'vitest';
import request from 'supertest';

const state = vi.hoisted(() => ({
  auth: {} as Record<string, unknown>,
  admin: {} as Record<string, unknown>,
}));

vi.mock('../src/lib/supabase.js', () => ({
  supabaseAuth: () => state.auth,
  supabaseAdmin: () => state.admin,
}));

import { createApp } from '../src/app.js';

const app = createApp();

function mockProfileSession(profile: Record<string, unknown> | null) {
  state.auth = {
    auth: { getUser: vi.fn().mockResolvedValue({ data: { user: { id: 'u1' } }, error: null }) },
  };
  state.admin = {
    from: vi.fn().mockReturnValue({
      select: vi.fn().mockReturnValue({
        eq: vi.fn().mockReturnValue({
          maybeSingle: vi.fn().mockResolvedValue({ data: profile, error: null }),
        }),
      }),
    }),
  };
}

describe('kontrak API', () => {
  beforeEach(() => {
    state.auth = {};
    state.admin = {};
  });

  it('endpoint tidak dikenal memakai envelope gagal', async () => {
    const res = await request(app).get('/api/v1/tidak-ada');
    expect(res.status).toBe(404);
    expect(res.body.success).toBe(false);
    expect(res.body.error.code).toBe('NOT_FOUND');
  });

  it('health melaporkan status db', async () => {
    state.admin = {
      from: vi.fn().mockReturnValue({
        select: vi.fn().mockResolvedValue({ data: null, count: 0, error: null }),
      }),
    };
    const res = await request(app).get('/api/v1/health');
    expect(res.status).toBe(200);
    expect(res.body).toEqual({ success: true, data: { status: 'ok', db: 'up' } });
  });

  it('auth/me tanpa token ditolak 401', async () => {
    const res = await request(app).get('/api/v1/auth/me');
    expect(res.status).toBe(401);
    expect(res.body.error.code).toBe('UNAUTHORIZED');
  });

  it('users tanpa token ditolak 401', async () => {
    const res = await request(app).get('/api/v1/users');
    expect(res.status).toBe(401);
    expect(res.body.error.code).toBe('UNAUTHORIZED');
  });

  it('login dengan body tidak valid ditolak 400', async () => {
    const res = await request(app)
      .post('/api/v1/auth/login')
      .send({ email: 'bukan-email', password: '1' });
    expect(res.status).toBe(400);
    expect(res.body.error.code).toBe('VALIDATION_ERROR');
    expect(Array.isArray(res.body.error.details)).toBe(true);
  });

  it('email domain lokal seed (@madani.local) lolos validasi', async () => {
    state.auth = {
      auth: {
        signInWithPassword: vi.fn().mockResolvedValue({
          data: { user: null, session: null },
          error: { message: 'Invalid login credentials' },
        }),
      },
    };
    const res = await request(app)
      .post('/api/v1/auth/login')
      .send({ email: 'owner-seed@madani.local', password: 'passwordku' });
    expect(res.status).toBe(401);
    expect(res.body.error.code).toBe('UNAUTHORIZED');
  });

  it('email TLD Indonesia (.co.id) lolos validasi', async () => {
    state.auth = {
      auth: {
        signInWithPassword: vi.fn().mockResolvedValue({
          data: { user: null, session: null },
          error: { message: 'Invalid login credentials' },
        }),
      },
    };
    const res = await request(app)
      .post('/api/v1/auth/login')
      .send({ email: 'kasir@madani.co.id', password: 'passwordku' });
    expect(res.status).toBe(401);
    expect(res.body.error.code).toBe('UNAUTHORIZED');
  });

  it('auth/me dengan token valid mengembalikan profil', async () => {
    mockProfileSession({ id: 'u1', nama: 'Kasir Uji', role: 'kasir', is_active: true });
    const res = await request(app).get('/api/v1/auth/me').set('Authorization', 'Bearer token-uji');
    expect(res.status).toBe(200);
    expect(res.body.data).toMatchObject({ id: 'u1', nama: 'Kasir Uji', role: 'kasir' });
  });

  it('users ditolak 403 untuk role non-owner', async () => {
    mockProfileSession({ id: 'u1', nama: 'Kasir Uji', role: 'kasir', is_active: true });
    const res = await request(app).get('/api/v1/users').set('Authorization', 'Bearer token-uji');
    expect(res.status).toBe(403);
    expect(res.body.error.code).toBe('FORBIDDEN');
  });

  it('akun nonaktif ditolak 401 meski token masih sah', async () => {
    mockProfileSession({ id: 'u1', nama: 'Mantan', role: 'kasir', is_active: false });
    const res = await request(app).get('/api/v1/auth/me').set('Authorization', 'Bearer token-uji');
    expect(res.status).toBe(401);
    expect(res.body.error.message).toBe('Akun dinonaktifkan');
  });
});
