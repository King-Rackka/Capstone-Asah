import type { AuthRole } from '../middleware/auth.js';
import { supabaseAdmin } from '../lib/supabase.js';
import * as storeService from './store.service.js';

export type NotificationSeverity = 'critical' | 'warning' | 'info';
export type NotificationType = 'stock' | 'store';

export interface NotificationItem {
  id: string;
  type: NotificationType;
  severity: NotificationSeverity;
  title: string;
  message: string;
  link: string;
}

interface StockRow {
  location: string;
  qty: number;
  is_below_min: boolean;
}

export interface StoreSessionSnapshot {
  id: string;
  business_date: string;
  status: 'open' | 'closed';
  opened_at: string;
  closed_at: string | null;
}

export interface StoreSnapshot {
  business_date: string;
  sesi: StoreSessionSnapshot | null;
  sesi_tertunda?: boolean;
}

const ROLE_PATHS: Record<AuthRole, { inventory: string; orders: string }> = {
  owner: { inventory: '/owner/inventory', orders: '/owner/orders' },
  kasir: { inventory: '/kasir/orders', orders: '/kasir/orders' },
  staf_dapur: { inventory: '/staf-dapur/inventory', orders: '/staf-dapur/dashboard' },
};

const SEVERITY_RANK: Record<NotificationSeverity, number> = {
  critical: 0,
  warning: 1,
  info: 2,
};

function dateLabel(value: string): string {
  const instant = value.length === 10 ? new Date(`${value}T00:00:00+07:00`) : new Date(value);
  return new Intl.DateTimeFormat('id-ID', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    timeZone: 'Asia/Jakarta',
  }).format(instant);
}

function timeLabel(value: string): string {
  return new Intl.DateTimeFormat('id-ID', {
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'Asia/Jakarta',
  }).format(new Date(value));
}

export function buildStockNotification(rows: readonly StockRow[], role: AuthRole): NotificationItem | null {
  const scoped = role === 'kasir' ? rows.filter((row) => row.location === 'etalase') : rows;
  const habis = scoped.filter((row) => Number(row.qty) <= 0).length;
  const menipis = scoped.filter((row) => Number(row.qty) > 0 && row.is_below_min === true).length;
  if (habis + menipis === 0) return null;

  const parts: string[] = [];
  if (habis > 0) parts.push(`${habis} item habis`);
  if (menipis > 0) parts.push(`${menipis} item menipis`);
  const scope = role === 'kasir' ? ' di etalase' : '';
  const action = role === 'kasir' ? 'Periksa halaman Pesanan.' : 'Periksa halaman Persediaan.';

  return {
    id: 'stock-attention',
    type: 'stock',
    severity: habis > 0 ? 'critical' : 'warning',
    title: 'Stok perlu perhatian',
    message: `Ada ${parts.join(' dan ')}${scope}. ${action}`,
    link: ROLE_PATHS[role].inventory,
  };
}

export function buildStoreNotification(store: StoreSnapshot | null, role: AuthRole): NotificationItem | null {
  if (!store || role === 'staf_dapur') return null;

  const ordersPath = ROLE_PATHS[role].orders;
  const sesi = store.sesi;

  if (store.sesi_tertunda && sesi) {
    return {
      id: `store-pending-${sesi.id}`,
      type: 'store',
      severity: 'warning',
      title: 'Sesi toko tertunda',
      message: `Sesi tanggal ${dateLabel(sesi.business_date)} masih terbuka: dibuka ${dateLabel(sesi.opened_at)} pukul ${timeLabel(sesi.opened_at)} WIB. Tutup sesi ini sebelum membuka toko hari ini.`,
      link: ordersPath,
    };
  }

  if (!sesi) {
    return {
      id: `store-unopened-${store.business_date}`,
      type: 'store',
      severity: 'info',
      title: 'Toko belum dibuka',
      message: `Belum ada sesi toko untuk tanggal ${dateLabel(store.business_date)}. Buka toko sebelum mencatat transaksi.`,
      link: ordersPath,
    };
  }

  if (sesi.status === 'open') {
    return {
      id: `store-open-${sesi.id}`,
      type: 'store',
      severity: 'info',
      title: 'Toko sedang buka',
      message: `Toko dibuka ${dateLabel(sesi.opened_at)} pukul ${timeLabel(sesi.opened_at)} WIB dan belum ditutup.`,
      link: ordersPath,
    };
  }

  const closedMessage = sesi.closed_at
    ? `Toko dibuka ${dateLabel(sesi.opened_at)} pukul ${timeLabel(sesi.opened_at)} WIB dan ditutup ${dateLabel(sesi.closed_at)} pukul ${timeLabel(sesi.closed_at)} WIB.`
    : `Toko dibuka ${dateLabel(sesi.opened_at)} pukul ${timeLabel(sesi.opened_at)} WIB dan sudah ditutup.`;

  return {
    id: `store-closed-${sesi.id}`,
    type: 'store',
    severity: 'info',
    title: 'Toko sudah tutup',
    message: closedMessage,
    link: ordersPath,
  };
}

export async function getNotifications(role: AuthRole): Promise<{ items: NotificationItem[] }> {
  const [stockResult, store] = await Promise.all([
    Promise.resolve(supabaseAdmin().from('v_stock_current').select('location, qty, is_below_min')),
    role === 'staf_dapur' ? Promise.resolve(null) : storeService.currentSession().then((value) => value as StoreSnapshot),
  ]);

  if (stockResult.error) throw stockResult.error;

  const items = [
    buildStockNotification((stockResult.data ?? []) as StockRow[], role),
    buildStoreNotification(store, role),
  ].filter((item): item is NotificationItem => item !== null);

  items.sort((a, b) => SEVERITY_RANK[a.severity] - SEVERITY_RANK[b.severity]);
  return { items };
}
