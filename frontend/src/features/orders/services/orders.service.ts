import api from '../../../services/api';
import { getMenuData, getMenuError } from '../../menu/services/menu.service';
import type { ApiResponse } from '../../menu/types/menu.types';
import type { ClosingItem, OrderProduct, CreateTransactionRequest, CreateTransactionResult, Transaction, TransactionHistoryItem, PaymentRequest, VoidRequest, CancelOjolRequest, StoreCurrent, CloseStoreRequest, CloseStoreResult } from '../types/orders.types';
export const getOrdersError = getMenuError;
export async function getOrderCatalog(accessToken: string, signal?: AbortSignal): Promise<OrderProduct[]> {
  const { products, packages } = await getMenuData(accessToken, signal);
  return [...products, ...packages].filter(p => p.is_active).sort((a, b) => a.nama.localeCompare(b.nama, 'id') || a.id.localeCompare(b.id));
}
export async function getTransactions(date: string, signal?: AbortSignal) {
  return (await api.get<ApiResponse<TransactionHistoryItem[]>>('/transactions', { params: { date }, signal })).data.data;
}
export async function createTransaction(payload: CreateTransactionRequest) {
  return (await api.post<ApiResponse<CreateTransactionResult>>('/transactions', payload)).data.data;
}
export async function settlePayment(id: string, payload: PaymentRequest) {
  return (await api.patch<ApiResponse<Transaction>>(`/transactions/${id}/payment`, payload)).data.data;
}
export async function voidTransaction(id: string, payload: VoidRequest) {
  return (await api.post<ApiResponse<Transaction>>(`/transactions/${id}/void`, payload)).data.data;
}
export async function cancelOjolOrder(id: string, payload: CancelOjolRequest) {
  return (await api.post<ApiResponse<Transaction>>(`/transactions/${id}/cancel-ojol`, payload)).data.data;
}
export async function markLossSettled(id: string) {
  return (await api.patch<ApiResponse<Pick<Transaction, 'id' | 'loss_amount' | 'loss_bearer' | 'loss_settled_at'>>>(`/transactions/${id}/loss-settled`)).data.data;
}
export async function getStoreCurrent(signal?: AbortSignal) {
  return (await api.get<ApiResponse<StoreCurrent>>('/store/current', { signal })).data.data;
}
export async function getClosingItems(signal?: AbortSignal): Promise<ClosingItem[]> {
  return (await api.get<ApiResponse<{ items: ClosingItem[] }>>('/store/closing-items', { signal })).data.data.items;
}
export async function openStore(note?: string) {
  return (await api.post<ApiResponse<{
    session_id: string;
  }>>('/store/open', { note: note?.trim() || null })).data.data;
}
export async function reopenStore(note: string) {
  return (await api.post<ApiResponse<{
    session_id: string;
  }>>('/store/reopen', { note: note.trim() })).data.data;
}
export async function closeStore(payload: CloseStoreRequest) {
  return (await api.post<ApiResponse<CloseStoreResult>>('/store/close', payload)).data.data;
}
