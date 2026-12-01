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
import { resetAll } from '../src/lib/loginThrottle.js';

// Email uji unik agar throttle antar-test tidak saling pengaruhi.
let counter = 0;
function uniqueEmail(): string {
  return `test-${++counter}@madani.local`;
}

function mockAuthSuccess(userId: string) {
  state.auth = {
    auth: {
      signInWithPassword: vi.fn().mockResolvedValue({
        data: {
          user: { id: userId },
          session: { access_token: 'at', refresh_token: 'rt', expires_in: 3600 },
        },
        error: null,
      }),
      refreshSession: vi.fn(),
    },
  };
  state.admin = {
    from: vi.fn().mockReturnValue({
      select: vi.fn().mockReturnValue({
        eq: vi.fn().mockReturnValue({
          maybeSingle: vi.fn().mockResolvedValue({
            data: { id: userId, nama: 'Uji', role: 'kasir', is_active: true },
            error: null,
          }),
        }),
      }),
    }),
  };
}

function mockAuthFailure() {
  state.auth = {
    auth: {
      signInWithPassword: vi.fn().mockResolvedValue({
        data: { user: null, session: null },
        error: { message: 'Invalid login credentials' },
      }),
      refreshSession: vi.fn(),
    },
  };
  state.admin = {};
}

describe('A07: brute-force login per-akun', () => {
  beforeEach(() => {
    resetAll();
  });

  it('login gagal <5 kali tidak mengunci akun', async () => {
    const email = uniqueEmail();
    mockAuthFailure();

    for (let i = 0; i < 4; i++) {
      await expect(authService.login(email, 'passwordsalah')).rejects.toMatchObject({
        code: 'UNAUTHORIZED',
      });
    }
  });

  it('login gagal ke-5 mengunci akun (RATE_LIMITED)', async () => {
    const email = uniqueEmail();
    mockAuthFailure();

    for (let i = 0; i < 5; i++) {
      await expect(authService.login(email, 'passwordsalah')).rejects.toMatchObject({
        code: 'UNAUTHORIZED',
      });
    }

    // percobaan ke-6 → terkunci sebelum mencapai Supabase Auth
    await expect(authService.login(email, 'passwordbenar')).rejects.toMatchObject({
      code: 'RATE_LIMITED',
    });
  });

  it('sukses login menghapus counter — brute-force tidak terbawa', async () => {
    const email = uniqueEmail();

    // 4 kali gagal
    mockAuthFailure();
    for (let i = 0; i < 4; i++) {
      await expect(authService.login(email, 'passwordsalah')).rejects.toMatchObject({
        code: 'UNAUTHORIZED',
      });
    }

    // login sukses → counter reset
    mockAuthSuccess('u1');
    const result = await authService.login(email, 'passwordbenar');
    expect(result.user.id).toBe('u1');

    // 4 kali gagal lagi → belum terkunci (counter baru dimulai dari 0 setelah sukses)
    mockAuthFailure();
    for (let i = 0; i < 4; i++) {
      await expect(authService.login(email, 'passwordsalah')).rejects.toMatchObject({
        code: 'UNAUTHORIZED',
      });
    }
  });
});
