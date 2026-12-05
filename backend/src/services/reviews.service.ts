import { AppError } from '../lib/errors.js';
import { supabaseAdmin } from '../lib/supabase.js';
import type { AuthRole } from '../middleware/auth.js';
import { assertKasirHanyaHariIni } from '../utils/wib.js';

export interface ReviewRow {
  id: string;
  isi: string;
  sentiment: 'positif' | 'negatif' | null;
  confidence: number | null;
  created_at: string;
  analisis_gagal?: string;
}

// C5: review disimpan lebih dulu, lalu diminta label ke AI service.
// Bila AI gagal, review tetap tersimpan dengan sentiment null dan dapat
// dicoba ulang lewat endpoint ini lagi (simpan ulang isi yang sama).
export async function createReview(
  userId: string,
  isi: string,
  aiFetch: (path: string, body: unknown) => Promise<{ status: number; json: unknown }>,
): Promise<ReviewRow> {
  const { data: review, error } = await supabaseAdmin()
    .from('reviews')
    .insert({ isi: isi, created_by: userId, is_dummy: false })
    .select('id, isi, sentiment, confidence, created_at')
    .single();
  if (error) throw error;
  const row = review as unknown as { id: string; isi: string; sentiment: 'positif' | 'negatif' | null; confidence: number | null; created_at: string };

  try {
    const { json } = await aiFetch('/analyze-sentiment', { text: isi });
    const r = json as { label?: unknown; confidence?: unknown };
    if (!r || (r.label !== 'positif' && r.label !== 'negatif')) {
      throw new AppError('AI_ERROR', 'Respons sentimen tidak sesuai kontrak');
    }

    const { data: updated, error: updErr } = await supabaseAdmin()
      .from('reviews')
      .update({
        sentiment: r.label as 'positif' | 'negatif',
        confidence: typeof r.confidence === 'number' ? r.confidence : null,
      })
      .eq('id', row.id)
      .select('id, isi, sentiment, confidence, created_at')
      .single();
    if (updErr) throw updErr;
    return updated as unknown as ReviewRow;
  } catch (aiErr) {
    return {
      id: row.id,
      isi: row.isi,
      sentiment: null,
      confidence: null,
      created_at: row.created_at,
      analisis_gagal: aiErr instanceof AppError ? aiErr.message : 'Analisis sentimen gagal, dapat dicoba ulang',
    };
  }
}

export async function listReviews(
  role: AuthRole,
  from: string,
  to: string,
  sentiment?: string,
): Promise<{ dari: string; sampai: string; ulasan: unknown[] }> {
  assertKasirHanyaHariIni(role, from);
  assertKasirHanyaHariIni(role, to);

  let query = supabaseAdmin()
    .from('reviews')
    .select('id, isi, sentiment, confidence, created_at, is_dummy')
    .gte('created_at', new Date(`${from}T00:00:00+07:00`).toISOString())
    .lte('created_at', new Date(`${to}T23:59:59.999+07:00`).toISOString())
    .order('created_at', { ascending: false })
    .limit(200);
  if (sentiment) query = query.eq('sentiment', sentiment);

  const { data, error } = await query;
  if (error) throw error;
  return { dari: from, sampai: to, ulasan: data ?? [] };
}
