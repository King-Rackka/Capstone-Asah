import { AppError } from '../lib/errors.js';
import { supabaseAdmin } from '../lib/supabase.js';
import type { AuthRole } from '../middleware/auth.js';
import { assertKasirHanyaHariIni, wibRange } from '../utils/wib.js';

export interface TransactionItemInput {
  product_id: string;
  qty: number;
}

export interface CreateTransactionInput {
  client_ref: string;
  total_confirm: number;
  channel: 'offline' | 'whatsapp' | 'ojol';
  payment_method: 'tunai' | 'qr';
  items: TransactionItemInput[];
  note?: string | null;
}

export async function createTransaction(actorId: string, input: CreateTransactionInput) {
  const { data, error } = await supabaseAdmin()
    .rpc('fn_create_transaction', {
      p_kasir: actorId,
      p_client_ref: input.client_ref,
      p_channel: input.channel,
      p_method: input.payment_method,
      p_items: input.items,
      p_total_confirm: input.total_confirm,
      p_note: input.note ?? null,
    });
  if (error) throw error;
  return data as {
    transaction: Record<string, unknown>;
    items: unknown[];
    low_stock: unknown[];
    available_paket: unknown[];
    deduplicated: boolean;
  };
}

export async function voidTransaction(
  actorId: string,
  transactionId: string,
  reasonCode: string,
  reason: string,
) {
  const { data, error } = await supabaseAdmin()
    .rpc('fn_void_transaction', {
      p_transaction_id: transactionId,
      p_actor: actorId,
      p_reason_code: reasonCode,
      p_reason: reason,
    });
  if (error) throw error;
  return data;
}

export async function settlePayment(
  actorId: string,
  transactionId: string,
  result: 'paid' | 'failed',
  switchToCash: boolean,
) {
  const { data, error } = await supabaseAdmin()
    .rpc('fn_settle_payment', {
      p_transaction_id: transactionId,
      p_actor: actorId,
      p_result: result,
      p_switch_to_cash: switchToCash,
    });
  if (error) throw error;
  return data;
}

export async function cancelOjolOrder(
  actorId: string,
  transactionId: string,
  reason: string,
  platform: string | null,
) {
  const { data, error } = await supabaseAdmin()
    .rpc('fn_cancel_ojol_order', {
      p_transaction_id: transactionId,
      p_actor: actorId,
      p_reason: reason,
      p_platform: platform,
    });
  if (error) throw error;
  return data;
}

export async function markLossSettled(transactionId: string) {
  const admin = supabaseAdmin();
  const { data: tx, error } = await admin
    .from('transactions')
    .select('id, status, loss_amount, loss_bearer, loss_settled_at')
    .eq('id', transactionId)
    .maybeSingle();
  if (error) throw error;
  if (!tx) throw new AppError('NOT_FOUND', 'Transaksi tidak ditemukan');

  const row = tx as { status: string; loss_amount: string | number; loss_bearer: string | null; loss_settled_at: string | null };
  if (row.status !== 'cancelled') {
    throw new AppError('VALIDATION_ERROR', 'Hanya transaksi cancelled yang punya kerugian');
  }
  if (row.loss_bearer !== 'kasir' || Number(row.loss_amount) <= 0) {
    throw new AppError('VALIDATION_ERROR', 'Transaksi ini tidak memiliki kerugian kasir');
  }
  if (row.loss_settled_at) {
    throw new AppError('VALIDATION_ERROR', 'Kerugian sudah ditandai lunas');
  }

  const { data: updated, error: updErr } = await admin
    .from('transactions')
    .update({ loss_settled_at: new Date().toISOString() })
    .eq('id', transactionId)
    .select('id, loss_amount, loss_bearer, loss_settled_at')
    .single();
  if (updErr) throw updErr;
  return updated;
}

export async function listByDate(
  role: AuthRole,
  date: string,
): Promise<unknown[]> {
  if (role === 'kasir') {
    const { data: open, error: sessionError } = await supabaseAdmin().from('closing_sessions')
      .select('business_date').eq('status','open').order('business_date').limit(1).maybeSingle();
    if (sessionError) throw sessionError;
    if (open?.business_date !== date) assertKasirHanyaHariIni(role, date);
  } else assertKasirHanyaHariIni(role, date);
  const { startUtc, endUtc } = wibRange(date);

  const { data, error } = await supabaseAdmin()
    .from('transactions')
    .select(
      'id, client_ref, kasir_id, channel, payment_method, payment_status, status, total, ' +
        'loss_amount, loss_bearer, loss_settled_at, cancel_reason_code, cancel_reason, note, created_at, ' +
        'transaction_items(id, product_id, qty, unit_price, subtotal, parent_item_id, is_from_paket)',
    )
    .gte('created_at', startUtc)
    .lte('created_at', endUtc)
    .order('created_at', { ascending: false });
  if (error) throw error;
  return data ?? [];
}
