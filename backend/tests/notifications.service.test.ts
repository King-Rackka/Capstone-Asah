import { beforeEach, describe, expect, it, vi } from 'vitest';

const stockSelect = vi.fn();
const currentSession = vi.fn();

vi.mock('../src/lib/supabase.js', () => ({
  supabaseAdmin: () => ({
    from: () => ({ select: () => stockSelect() }),
  }),
}));
vi.mock('../src/services/store.service.js', () => ({
  currentSession: () => currentSession(),
}));

import {
  buildStockNotification,
  buildStoreNotification,
  getNotifications,
  type StoreSnapshot,
} from '../src/services/notifications.service.js';

const stockRows = [
  { location: 'etalase', qty: 0, is_below_min: false },
  { location: 'etalase', qty: 2, is_below_min: true },
  { location: 'freezer', qty: 5, is_below_min: false },
  { location: 'gudang', qty: 0, is_below_min: false },
];

beforeEach(() => {
  stockSelect.mockReset();
  currentSession.mockReset();
});

describe('notifikasi stok (role-aware)', () => {
  it('menghitung habis dan menipis untuk owner', () => {
    const item = buildStockNotification(stockRows, 'owner');
    expect(item).toMatchObject({
      type: 'stock',
      severity: 'critical',
      title: 'Stok perlu perhatian',
      link: '/owner/inventory',
    });
    expect(item?.message).toContain('2 item habis dan 1 item menipis');
  });

  it('membatasi kasir hanya ke etalase', () => {
    const item = buildStockNotification(stockRows, 'kasir');
    expect(item?.message).toContain('1 item habis dan 1 item menipis di etalase');
    expect(item?.link).toBe('/kasir/orders');
  });

  it('staf dapur melihat seluruh stok', () => {
    const item = buildStockNotification(stockRows, 'staf_dapur');
    expect(item?.message).toContain('2 item habis dan 1 item menipis');
    expect(item?.link).toBe('/staf-dapur/inventory');
  });

  it('tetap menampilkan stok habis walau threshold kosong', () => {
    const item = buildStockNotification([{ location: 'freezer', qty: 0, is_below_min: false }], 'owner');
    expect(item?.severity).toBe('critical');
    expect(item?.message).toContain('1 item habis');
    expect(item?.message).not.toContain('menipis');
  });

  it('tidak membuat notifikasi bila stok aman', () => {
    expect(buildStockNotification([{ location: 'freezer', qty: 5, is_below_min: false }], 'owner')).toBeNull();
  });
});

describe('notifikasi sesi toko', () => {
  const session = {
    id: 'sesi-1',
    business_date: '2026-12-18',
    status: 'open' as const,
    opened_at: '2026-12-18T00:30:00Z',
    closed_at: null,
  };

  it('memberi tahu sesi tertunda beserta waktu buka', () => {
    const store: StoreSnapshot = {
      business_date: '2026-12-18',
      sesi: { ...session, business_date: '2026-12-17' },
      sesi_tertunda: true,
    };
    const item = buildStoreNotification(store, 'owner');
    expect(item?.title).toBe('Sesi toko tertunda');
    expect(item?.severity).toBe('warning');
    expect(item?.message).toContain('17 Desember 2026');
    expect(item?.message).toMatch(/07[.:]30 WIB/);
  });

  it('memberi tahu saat toko belum dibuka', () => {
    const item = buildStoreNotification({ business_date: '2026-12-18', sesi: null }, 'kasir');
    expect(item?.title).toBe('Toko belum dibuka');
    expect(item?.message).toContain('18 Desember 2026');
    expect(item?.link).toBe('/kasir/orders');
  });

  it('menampilkan waktu buka saat toko sedang buka', () => {
    const item = buildStoreNotification({ business_date: '2026-12-18', sesi: session }, 'owner');
    expect(item?.title).toBe('Toko sedang buka');
    expect(item?.message).toContain('dibuka');
    expect(item?.message).toContain('belum ditutup');
  });

  it('menampilkan waktu buka dan tutup saat sesi sudah tutup', () => {
    const item = buildStoreNotification({
      business_date: '2026-12-18',
      sesi: { ...session, status: 'closed', closed_at: '2026-12-18T13:00:00Z' },
    }, 'owner');
    expect(item?.title).toBe('Toko sudah tutup');
    expect(item?.message).toMatch(/dibuka .*07[.:]30 WIB/);
    expect(item?.message).toMatch(/ditutup .*20[.:]00 WIB/);
  });

  it('tidak mengirim notifikasi sesi ke staf dapur', () => {
    expect(buildStoreNotification({ business_date: '2026-12-18', sesi: session }, 'staf_dapur')).toBeNull();
  });
});

describe('getNotifications', () => {
  it('menggabungkan notifikasi stok dan sesi lalu mengurutkan berdasarkan severity', async () => {
    stockSelect.mockReturnValue({ data: stockRows, error: null });
    currentSession.mockResolvedValue({ business_date: '2026-12-18', sesi: null, sesi_tertunda: false });

    const result = await getNotifications('owner');

    expect(result.items.map((item) => item.type)).toEqual(['stock', 'store']);
    expect(result.items[0].severity).toBe('critical');
    expect(result.items[1].title).toBe('Toko belum dibuka');
  });

  it('staf dapur tidak memanggil endpoint sesi toko', async () => {
    stockSelect.mockReturnValue({ data: stockRows, error: null });

    const result = await getNotifications('staf_dapur');

    expect(currentSession).not.toHaveBeenCalled();
    expect(result.items).toHaveLength(1);
    expect(result.items[0].type).toBe('stock');
  });

  it('meneruskan error query stok', async () => {
    stockSelect.mockReturnValue({ data: null, error: new Error('db down') });
    currentSession.mockResolvedValue({ business_date: '2026-12-18', sesi: null, sesi_tertunda: false });

    await expect(getNotifications('owner')).rejects.toThrow('db down');
  });
});
