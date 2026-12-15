import { beforeEach, describe, expect, it, vi } from 'vitest';

const state = vi.hoisted(() => ({ admin: {} as any }));

vi.mock('../src/lib/supabase.js', () => ({
  supabaseAdmin: () => state.admin,
}));

import { fillOpname } from '../src/services/opname.service.js';

const sessionId = '00000000-0000-4000-8000-000000000001';
const actorId = '00000000-0000-4000-8000-000000000002';
const items = [
  {
    product_id: '00000000-0000-4000-8000-000000000003',
    location: 'gudang',
    physical_qty: 5,
  },
];

describe('fillOpname', () => {
  beforeEach(() => {
    state.admin = {};
  });

  it('mengirim batch valid ke RPC dan mengembalikan jumlah item', async () => {
    const rpc = vi.fn().mockResolvedValue({ data: 1, error: null });
    state.admin = { rpc };

    await expect(fillOpname(sessionId, items, actorId)).resolves.toEqual({
      diisi: 1,
    });

    expect(rpc).toHaveBeenCalledWith('fn_fill_opname_batch', {
      p_session_id: sessionId,
      p_actor: actorId,
      p_items: items,
    });
  });

  it('meneruskan error jika batch tidak valid', async () => {
    const error = {
      code: 'P0001',
      message: 'VALIDATION_ERROR: data jumlah fisik tidak valid',
    };
    state.admin = {
      rpc: vi.fn().mockResolvedValue({ data: null, error }),
    };

    await expect(fillOpname(sessionId, items, actorId))
      .rejects.toMatchObject({ code: 'P0001' });
  });

  it('meneruskan error OPNAME_LOCKED jika sesi sudah terkunci', async () => {
    const error = {
      code: 'P0001',
      message: 'OPNAME_LOCKED: sesi opname sudah terkunci',
    };
    state.admin = {
      rpc: vi.fn().mockResolvedValue({ data: null, error }),
    };

    await expect(fillOpname(sessionId, items, actorId))
      .rejects.toMatchObject({ code: 'P0001', message: expect.stringContaining('OPNAME_LOCKED') });
  });
});