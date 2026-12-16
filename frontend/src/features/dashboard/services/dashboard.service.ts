import api from '../../../services/api';
import type { ApiResponse } from '../../auth/types/auth.types';
import { errorMessage } from '../../inventory/services/inventory.service';
import type { Stock } from '../../inventory/types/inventory.types';
import type { StoreCurrent, TransactionHistoryItem } from '../../orders/types/orders.types';

export interface DailySalesRow {
  tanggal: string;
  jumlah_transaksi: number;
  total_omzet: number | string;
  is_dummy: boolean;
}

export interface TopItem {
  product_id: string;
  nama: string | null;
  qty: number;
}

export interface LossRow {
  tanggal: string;
  reason_code: string;
  jumlah_void: number;
  total_kerugian: number | string;
  kerugian_kasir: number | string;
  kerugian_toko: number | string;
  is_dummy: boolean;
}

export interface DailyReport {
  tanggal: string;
  penjualan: DailySalesRow[];
  item_terlaris: TopItem[];
  kerugian: LossRow[];
  data_contoh: boolean;
}

export interface ProductionBalance {
  alokasi_perkedel: number;
  sisa_ke_perkedel: number;
  since: string;
}

export interface ProductionAllocations {
  date: string;
  alokasi_perkedel: number;
  sisa_ke_perkedel: number;
}

export interface DashboardData {
  store: StoreCurrent | null;
  report: DailyReport | null;
  transactions: TransactionHistoryItem[] | null;
  stock: Stock[] | null;
  balance: ProductionBalance | null;
  allocations: ProductionAllocations | null;
  errors: string[];
}

interface Settled<T> {
  value: T | null;
  error: string | null;
}

function settle<T>(label: string, promise: Promise<T>): Promise<Settled<T>> {
  return promise.then(
    (value) => ({ value, error: null }),
    (error: unknown) => ({ value: null, error: `${label}: ${errorMessage(error)}` }),
  );
}

function errors(...items: Array<Settled<unknown>>): string[] {
  return items.flatMap((item) => item.error ? [item.error] : []);
}

function ensureData(
  store: Settled<StoreCurrent>,
  report: Settled<DailyReport>,
  transactions: Settled<TransactionHistoryItem[]>,
  stock: Settled<Stock[]>,
  balance: Settled<ProductionBalance>,
  allocations: Settled<ProductionAllocations>,
): DashboardData {
  return {
    store: store.value,
    report: report.value,
    transactions: transactions.value,
    stock: stock.value,
    balance: balance.value,
    allocations: allocations.value,
    errors: errors(store, report, transactions, stock, balance, allocations),
  };
}

function empty<T>(): Settled<T> {
  return { value: null, error: null };
}

export async function loadOwnerDashboard(date: string, signal?: AbortSignal): Promise<DashboardData> {
  const [store, report, stock] = await Promise.all([
    settle('Status toko', api.get<ApiResponse<StoreCurrent>>('/store/current', { signal }).then((r) => r.data.data)),
    settle('Laporan hari ini', api.get<ApiResponse<DailyReport>>('/reports/daily', { params: { date }, signal }).then((r) => r.data.data)),
    settle('Stok', api.get<ApiResponse<Stock[]>>('/stock', { signal }).then((r) => r.data.data)),
  ]);
  return ensureData(store, report, empty<TransactionHistoryItem[]>(), stock, empty<ProductionBalance>(), empty<ProductionAllocations>());
}

export async function loadKasirDashboard(date: string, signal?: AbortSignal): Promise<DashboardData> {
  const [store, transactions, stock] = await Promise.all([
    settle('Status toko', api.get<ApiResponse<StoreCurrent>>('/store/current', { signal }).then((r) => r.data.data)),
    settle('Transaksi hari ini', api.get<ApiResponse<TransactionHistoryItem[]>>('/transactions', { params: { date }, signal }).then((r) => r.data.data)),
    settle('Stok etalase', api.get<ApiResponse<Stock[]>>('/stock', { params: { location: 'etalase' }, signal }).then((r) => r.data.data)),
  ]);
  return ensureData(store, empty<DailyReport>(), transactions, stock, empty<ProductionBalance>(), empty<ProductionAllocations>());
}

export async function loadKitchenDashboard(signal?: AbortSignal): Promise<DashboardData> {
  const [stock, balance, allocations] = await Promise.all([
    settle('Stok', api.get<ApiResponse<Stock[]>>('/stock', { signal }).then((r) => r.data.data)),
    settle('Bahan perkedel', api.get<ApiResponse<ProductionBalance>>('/stock/production-balance', { signal }).then((r) => r.data.data)),
    settle('Alokasi perkedel', api.get<ApiResponse<ProductionAllocations>>('/stock/production-allocations', { signal }).then((r) => r.data.data)),
  ]);
  return ensureData(empty<StoreCurrent>(), empty<DailyReport>(), empty<TransactionHistoryItem[]>(), stock, balance, allocations);
}
