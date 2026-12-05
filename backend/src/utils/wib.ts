import { AppError } from '../lib/errors.js';
import type { AuthRole } from '../middleware/auth.js';

export function wibToday(): string {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jakarta' }).format(new Date());
}

export function wibRange(date: string): { startUtc: string; endUtc: string } {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || Number.isNaN(Date.parse(`${date}T00:00:00+07:00`))) {
    throw new AppError('VALIDATION_ERROR', `Tanggal tidak valid: ${date}`);
  }
  return {
    startUtc: new Date(`${date}T00:00:00+07:00`).toISOString(),
    endUtc: new Date(`${date}T23:59:59.999+07:00`).toISOString(),
  };
}

// Kontrak: kasir hanya boleh melihat data hari ini (WIB); owner bebas.
export function assertKasirHanyaHariIni(role: AuthRole, date: string, today = wibToday()): void {
  if (role !== 'owner' && date !== today) {
    throw new AppError('FORBIDDEN', 'Kasir hanya bisa melihat data hari ini');
  }
}
