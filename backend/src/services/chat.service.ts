import { AppError } from '../lib/errors.js';
import { supabaseAdmin } from '../lib/supabase.js';

const CHAT_SOURCES: ReadonlySet<string> = new Set(['database', 'rag', 'fallback', 'out_of_scope', 'keluhan']);

export function mapAiFailure(status: number): AppError {
  if (status === 422) return new AppError('VALIDATION_ERROR', 'Pertanyaan ditolak AI service');
  if (status >= 500) return new AppError('AI_ERROR', 'AI service gagal memproses pertanyaan');
  return new AppError('AI_ERROR', `AI service membalas ${status}`);
}

export interface ClarificationOption {
  label: string;
  text: string;
}

export interface Clarification {
  options: ClarificationOption[];
}

// Batas yang sama dengan skema AI service.
const MAX_CLARIFICATION_OPTIONS = 5;
const MAX_LABEL_LENGTH = 120;
const MAX_TEXT_LENGTH = 2000;

// AI-13: pilihan saat chatbot bertanya balik. Jawaban utama tetap berguna tanpa
// pilihan, jadi bentuk yang tidak sah diabaikan (null), bukan dijadikan error.
export function parseClarification(value: unknown): Clarification | null {
  const options = (value as { options?: unknown } | null | undefined)?.options;
  if (!Array.isArray(options)) return null;
  const valid = options
    .filter((option): option is ClarificationOption => {
      const o = option as { label?: unknown; text?: unknown } | null;
      return (
        typeof o?.label === 'string' && o.label.trim().length > 0 && o.label.length <= MAX_LABEL_LENGTH &&
        typeof o.text === 'string' && o.text.trim().length > 0 && o.text.length <= MAX_TEXT_LENGTH
      );
    })
    .slice(0, MAX_CLARIFICATION_OPTIONS)
    .map(({ label, text }) => ({ label, text }));
  return valid.length > 0 ? { options: valid } : null;
}

export interface ChatResult {
  intent: string;
  confidence: number | null;
  answer: string;
  source: string;
  fallback: boolean;
  latency_ms: number;
  chat_log_id: string;
  clarification: Clarification | null;
}

export async function ask(userId: string, text: string, aiFetch: (path: string, body: unknown) => Promise<{ status: number; json: unknown }>): Promise<ChatResult> {
  const started = Date.now();
  const { json } = await aiFetch('/chat', { text: text, user_role: 'owner' });

  const r = json as { intent?: unknown; confidence?: unknown; answer?: unknown; source?: unknown; fallback?: unknown; clarification?: unknown };
  if (
    !r || typeof r.intent !== 'string' || typeof r.answer !== 'string' ||
    typeof r.source !== 'string' || !CHAT_SOURCES.has(r.source)
  ) {
    throw new AppError('AI_ERROR', 'Respons AI service tidak sesuai kontrak');
  }

  const latencyMs = Date.now() - started;
  const { data, error } = await supabaseAdmin()
    .from('chat_logs')
    .insert({
      user_id: userId,
      question: text,
      intent: r.intent,
      confidence: typeof r.confidence === 'number' ? r.confidence : null,
      // F-07: jawaban AI dibatasi agar tidak membebani database.
      answer: r.answer.slice(0, 4000),
      source: r.source,
      latency_ms: latencyMs,
    })
    .select('id')
    .single();
  if (error) throw error;

  return {
    intent: r.intent,
    confidence: typeof r.confidence === 'number' ? r.confidence : null,
    answer: r.answer,
    source: r.source,
    fallback: r.fallback === true,
    latency_ms: latencyMs,
    chat_log_id: (data as { id: string }).id,
    clarification: parseClarification(r.clarification),
  };
}

export async function listChatLogs(from: string, to: string, source?: string, intent?: string) {
  let query = supabaseAdmin()
    .from('chat_logs')
    .select('id, user_id, question, intent, confidence, answer, source, latency_ms, created_at')
    .gte('created_at', new Date(`${from}T00:00:00+07:00`).toISOString())
    .lte('created_at', new Date(`${to}T23:59:59.999+07:00`).toISOString())
    .order('created_at', { ascending: false })
    .limit(200);
  if (source) query = query.eq('source', source);
  if (intent) query = query.eq('intent', intent);
  const { data, error } = await query;
  if (error) throw error;
  return { dari: from, sampai: to, riwayat: data ?? [] };
}
