import { getEnv } from '../config/env.js';
import { AppError } from './errors.js';

type AiDetail = { code?: string; message?: string };

async function readDetail(res: Response): Promise<AiDetail> {
  try {
    const body = (await res.json()) as { detail?: unknown };
    const detail = body?.detail;
    if (detail && typeof detail === 'object' && !Array.isArray(detail)) {
      const record = detail as Record<string, unknown>;
      return {
        code: typeof record.code === 'string' ? record.code : undefined,
        message: typeof record.message === 'string' ? record.message : undefined,
      };
    }
    if (typeof detail === 'string') return { message: detail };
  } catch {
    // Respons error bukan JSON; pakai pesan generik.
  }
  return {};
}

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

  if (res.status !== 200) {
    const detail = await readDetail(res);
    const chatUnavailable = detail.code === 'CHAT_UNAVAILABLE' || detail.code === 'BACKEND_UNAVAILABLE';
    if (res.status === 503 && chatUnavailable) {
      const message = detail.code === 'BACKEND_UNAVAILABLE'
        ? 'Data backend belum tersedia. Silakan coba lagi.'
        : detail.message ?? 'Layanan chatbot belum tersedia. Silakan coba lagi.';
      throw new AppError('AI_UNAVAILABLE', message);
    }
    if (res.status >= 500) {
      throw new AppError('AI_ERROR', 'AI service gagal memproses permintaan');
    }
    throw new AppError('AI_ERROR', `AI service membalas ${res.status}`);
  }

  try {
    return { status: res.status, json: await res.json() };
  } catch {
    throw new AppError('AI_ERROR', 'Respons AI service bukan JSON yang sah');
  }
}
