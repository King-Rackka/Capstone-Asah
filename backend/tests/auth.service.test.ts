import { beforeEach, describe, expect, it, vi } from 'vitest';

const state = vi.hoisted(() => ({
  auth: {} as any,
  admin: {} as any,
}));

vi.mock('../src/lib/supabase.js', () => ({
  supabaseAuth: () => state.auth,
  supabaseAdmin: () => state.admin,
}));

import * as authService from '../src/services/auth.service.js';

function mockProfile(profile: Record<string, unknown> | null) {
  state.auth = {
    auth: { signInWithPassword: vi.fn() },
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

describe('auth.service', () => {
  beforeEach(() => {
    state.auth = {};
    state.admin = {};
  });

  it('login sukses mengembalikan token dan profil', async () => {
    mockProfile({ id: 'u1', nama: 'Owner Uji', role: 'owner', is_active: true });
    state.auth.auth.signInWithPassword.mockResolvedValue({
      data: {
        user: { id: 'u1' },
        session: { access_token: 'at', refresh_token: 'rt', expires_in: 3600 },
      },
      error: null,
    });

    const result = await authService.login('owner@madani.local', 'passwordku');
    expect(result.access_token).toBe('at');
    expect(result.refresh_token).toBe('rt');
    expect(result.token_type).toBe('bearer');
    expect(result.user).toMatchObject({ id: 'u1', nama: 'Owner Uji', role: 'owner' });
  });

  it('login kredensial salah ditolak 401', async () => {
    mockProfile(null);
    state.auth.auth.signInWithPassword.mockResolvedValue({
      data: { user: null, session: null },
      error: { message: 'Invalid login credentials' },
    });

    await expect(authService.login('x@x.local', 'passwordku')).rejects.toMatchObject({
      code: 'UNAUTHORIZED',
    });
  });

  it('login akun nonaktif ditolak 401', async () => {
    mockProfile({ id: 'u1', nama: 'Mantan', role: 'kasir', is_active: false });
    state.auth.auth.signInWithPassword.mockResolvedValue({
      data: { user: { id: 'u1' }, session: { access_token: 'at', refresh_token: 'rt', expires_in: 3600 } },
      error: null,
    });

    await expect(authService.login('x@x.local', 'passwordku')).rejects.toMatchObject({
      code: 'UNAUTHORIZED',
      message: 'Akun dinonaktifkan',
    });
  });

  it('me mengembalikan profil', async () => {
    mockProfile({ id: 'u1', nama: 'Owner Uji', role: 'owner', is_active: true });
    const result = await authService.me('u1');
    expect(result).toMatchObject({ id: 'u1', role: 'owner', is_active: true });
  });

  it('refresh akun nonaktif ditolak 401', async () => {
    state.auth = {
      auth: {
        refreshSession: vi.fn().mockResolvedValue({
          data: {
            session: {
              access_token: 'at',
              refresh_token: 'rt',
              expires_in: 3600,
              user: { id: 'u1' },
            },
          },
          error: null,
        }),
      },
    };
    state.admin = {
      from: vi.fn().mockReturnValue({
        select: vi.fn().mockReturnValue({
          eq: vi.fn().mockReturnValue({
            maybeSingle: vi.fn().mockResolvedValue({
              data: { is_active: false },
              error: null,
            }),
          }),
        }),
      }),
    };

    await expect(authService.refresh('refresh-token-uji')).rejects.toMatchObject({
      code: 'UNAUTHORIZED',
      message: 'Akun dinonaktifkan',
    });
  });

  it('refresh akun aktif sukses', async () => {
    state.auth = {
      auth: {
        refreshSession: vi.fn().mockResolvedValue({
          data: {
            session: {
              access_token: 'at-baru',
              refresh_token: 'rt-baru',
              expires_in: 3600,
              user: { id: 'u1' },
            },
          },
          error: null,
        }),
      },
    };
    state.admin = {
      from: vi.fn().mockReturnValue({
        select: vi.fn().mockReturnValue({
          eq: vi.fn().mockReturnValue({
            maybeSingle: vi.fn().mockResolvedValue({
              data: { is_active: true },
              error: null,
            }),
          }),
        }),
      }),
    };

    const result = await authService.refresh('refresh-token-uji');
    expect(result.access_token).toBe('at-baru');
    expect(result.token_type).toBe('bearer');
  });
});
