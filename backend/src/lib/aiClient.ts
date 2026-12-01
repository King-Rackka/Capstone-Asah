import { getEnv } from '../config/env.js';
import { AppError } from './errors.js';

// Klien tunggal untuk AI service (FS-10/AI-10). Track AI tinggal menyediakan
// endpoint sesuai kontrak (`/chat`, `/analyze-sentiment`); backend tidak perlu
// berubah karena URL/token/timeout sudah lewat environment.
export async function aiFetch(path: string, body: unknown): Promise<{ status: number; json: unknown }> {
  const env = getEnv();
  if (env.AI_SERVICE_URL.length === 0 || env.AI_SERVICE_TOKEN.length === 0) {
    throw new AppError('AI_UNAVAILABLE', 'AI service belum dikonfigurasi di backend');
  }

  let res: Response;
  try {
    res = await fetch(`${env.AI_SERVICE_URL}${path}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${env.AI_SERVICE_TOKEN}`,
      },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(env.AI_REQUEST_TIMEOUT_MS),
    });
  } catch {
    // Timeout atau koneksi gagal → 503, fitur lain tetap jalan.
    throw new AppError('AI_UNAVAILABLE', 'AI service tidak bisa dihubungi');
  }

  if (res.status === 422) {
    throw new AppError('VALIDATION_ERROR', 'Pertanyaan ditolak AI service');
  }
  if (res.status >= 500) {
    throw new AppError('AI_ERROR', 'AI service gagal memproses permintaan');
  }
  if (res.status !== 200) {
    throw new AppError('AI_ERROR', `AI service membalas ${res.status}`);
  }

  try {
    return { status: res.status, json: await res.json() };
  } catch {
    throw new AppError('AI_ERROR', 'Respons AI service bukan JSON yang sah');
  }
}
