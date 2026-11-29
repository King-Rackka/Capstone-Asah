import { beforeEach, describe, expect, it, vi } from 'vitest';

const state = vi.hoisted(() => ({
  admin: {} as any,
}));

vi.mock('../src/lib/supabase.js', () => ({
  supabaseAdmin: () => state.admin,
  supabaseAuth: () => ({}),
}));

import * as usersService from '../src/services/users.service.js';

describe('users.service', () => {
  beforeEach(() => {
    state.admin = {};
  });

  it('createUser membuat akun lalu profil', async () => {
    const deleteUser = vi.fn().mockResolvedValue({ data: {}, error: null });
    state.admin = {
      auth: {
        admin: {
          createUser: vi.fn().mockResolvedValue({ data: { user: { id: 'u9' } }, error: null }),
          deleteUser,
        },
      },
      from: vi.fn().mockReturnValue({
        insert: vi.fn().mockReturnValue({
          select: vi.fn().mockReturnValue({
            single: vi.fn().mockResolvedValue({
              data: { id: 'u9', nama: 'Baru', role: 'kasir', is_active: true },
              error: null,
            }),
          }),
        }),
      }),
    };

    const result = await usersService.createUser({
      email: 'baru@madani.local',
      password: 'passwordku',
      nama: 'Baru',
      role: 'kasir',
    });

    expect(result).toMatchObject({ id: 'u9', email: 'baru@madani.local', role: 'kasir' });
    expect(deleteUser).not.toHaveBeenCalled();
  });

  it('createUser menghapus akun bila profil gagal ditulis', async () => {
    const deleteUser = vi.fn().mockResolvedValue({ data: {}, error: null });
    state.admin = {
      auth: {
        admin: {
          createUser: vi.fn().mockResolvedValue({ data: { user: { id: 'u9' } }, error: null }),
          deleteUser,
        },
      },
      from: vi.fn().mockReturnValue({
        insert: vi.fn().mockReturnValue({
          select: vi.fn().mockReturnValue({
            single: vi.fn().mockResolvedValue({
              data: null,
              error: { code: '23505', message: 'duplicate key' },
            }),
          }),
        }),
      }),
    };

    await expect(
      usersService.createUser({
        email: 'baru@madani.local',
        password: 'passwordku',
        nama: 'Baru',
        role: 'kasir',
      }),
    ).rejects.toMatchObject({ code: '23505' });
    expect(deleteUser).toHaveBeenCalledWith('u9');
  });

  it('updateUser menolak menonaktifkan akun sendiri', async () => {
    await expect(usersService.updateUser('u1', { is_active: false }, 'u1')).rejects.toMatchObject({
      code: 'VALIDATION_ERROR',
    });
  });

  it('updateUser tanpa perubahan ditolak', async () => {
    await expect(usersService.updateUser('u1', {}, 'u2')).rejects.toMatchObject({
      code: 'VALIDATION_ERROR',
    });
  });
});
