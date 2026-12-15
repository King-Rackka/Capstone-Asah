/**
 * Susun URL yang dibaca Express dari URL fungsi Vercel.
 *
 * Rewrite di `vercel.json` mengirim path asli lewat query `original=/api/...`.
 * Query lain dari pemanggil ikut masuk ke URL fungsi dan harus dipertahankan.
 */
export function resolveRequestUrl(rawUrl: string): string {
  const raw = rawUrl || '/';
  const queryIndex = raw.indexOf('?');
  const params = new URLSearchParams(queryIndex >= 0 ? raw.slice(queryIndex + 1) : '');
  const original = params.get('original');

  if (original) {
    params.delete('original');
    const rest = params.toString();
    if (!rest) return original;
    return `${original}${original.includes('?') ? '&' : '?'}${rest}`;
  }

  if (raw.startsWith('/api/v1')) return raw;
  return `/api/v1${raw.startsWith('/') ? raw : `/${raw}`}`;
}
