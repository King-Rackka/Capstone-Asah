import { AppError, KNOWN_CODES, type ErrorCode } from './errors.js';

const PG_CONSTRAINT_MESSAGE: Record<string, string> = {
  '23502': 'Kolom wajib tidak terisi',
  '23503': 'Data terkait tidak ditemukan',
  '23505': 'Data sudah ada (duplikat)',
  '23514': 'Data tidak memenuhi aturan yang berlaku',
  '22P02': 'Format nilai tidak valid',
};

// Fungsi Postgres memancarkan errcode P0001 dengan pesan berprefix kode
// kontrak API, mis. "STOCK_INSUFFICIENT: stok Dada Atas di etalase sisa 1".
export function toAppError(err: unknown): AppError {
  if (err instanceof AppError) return err;

  const e = err as { code?: string; message?: string } | null;
  const message = typeof e?.message === 'string' && e.message.length > 0
    ? e.message
    : 'Kesalahan internal server';

  if (e?.code === 'P0001') {
    const match = /^([A-Z][A-Z0-9_]+):\s*([\s\S]+)$/.exec(message);
    if (match && KNOWN_CODES.has(match[1])) {
      return new AppError(match[1] as ErrorCode, match[2]);
    }
    return new AppError('INTERNAL_ERROR', message);
  }

  if (e?.code !== undefined && e.code in PG_CONSTRAINT_MESSAGE) {
    return new AppError('VALIDATION_ERROR', PG_CONSTRAINT_MESSAGE[e.code]);
  }

  return new AppError('INTERNAL_ERROR', message);
}
