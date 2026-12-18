import type { MenuProduct, MenuPackage, StockLocation } from '../../menu/types/menu.types';
export type OrderProduct = MenuProduct | MenuPackage;
export type PaymentMethod = 'tunai' | 'qr';
export type PaymentStatus = 'pending' | 'paid' | 'failed';
export type TransactionStatus = 'draft' | 'confirmed' | 'cancelled';
export type SalesChannel = 'offline' | 'whatsapp' | 'ojol';
export type CancelReason = 'salah_input' | 'pelanggan_batal' | 'ojol_batal' | 'stok_habis' | 'lainnya';
export type Money = number | string;
export interface CartItem {
  product_id: string;
  qty: number;
}
export interface CreateTransactionRequest {
  client_ref: string;
  total_confirm: number;
  channel: SalesChannel;
  payment_method: PaymentMethod;
  items: CartItem[];
  note?: string | null;
}
export interface TransactionItem extends CartItem {
  id: string;
  unit_price: Money;
  subtotal: Money;
  parent_item_id: string | null;
  is_from_paket: boolean;
}
export interface Transaction {
  id: string;
  client_ref: string;
  kasir_id: string;
  channel: SalesChannel;
  payment_method: PaymentMethod;
  payment_status: PaymentStatus;
  status: TransactionStatus;
  total: Money;
  loss_amount: Money;
  loss_bearer: 'kasir' | 'toko' | null;
  loss_settled_at: string | null;
  cancel_reason_code: CancelReason | null;
  cancel_reason: string | null;
  note: string | null;
  created_at: string;
}
export interface TransactionHistoryItem extends Transaction {
  transaction_items: TransactionItem[];
}
export interface CreateTransactionResult {
  transaction: Transaction;
  items: TransactionItem[];
  deduplicated: boolean;
  low_stock: {
    product_id: string;
    nama: string;
    location: StockLocation;
    qty: number;
    min_stock: number;
  }[];
  available_paket: {
    paket_product_id: string;
    paket_nama: string;
    available: number | null;
    komponen_penghambat: string | null;
  }[];
}
export interface PaymentRequest {
  result: 'paid' | 'failed';
  switch_to_cash?: boolean;
}
export interface VoidRequest {
  reason_code: CancelReason;
  reason: string;
}
export interface CancelOjolRequest {
  reason: string;
  platform?: string | null;
}
export interface StoreSession {
  id: string;
  business_date: string;
  session_no: number;
  status: 'open' | 'closed';
  opened_at: string;
  closed_at: string | null;
  total_omzet: Money | null;
  total_transaksi: number | null;
  note: string | null;
}
export interface StoreCurrent {
  business_date: string;
  sesi: StoreSession | null;
  sesi_tertunda?: boolean;
}
export interface ClosingItem {
  product_id: string;
  nama: string;
  qty: number;
  is_active: boolean;
}
export interface CloseStoreRequest {
  sisa_etalase: {
    product_id: string;
    qty_sisa: number;
  }[];
  hasil_perkedel: {
    product_id: string;
    qty_hasil: number;
  }[];
  note?: string | null;
}
export interface CloseStoreResult {
  session: StoreSession;
  warnings: unknown[];
}
export type OrderDisplayStatus = 'pending' | 'failed' | 'confirmed' | 'cancelled' | 'unknown';
