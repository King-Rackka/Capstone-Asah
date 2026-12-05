import { AppError } from './errors.js';

// A07: brute-force login dibatasi per-akun (bukan hanya per-IP).
// Setelah MAX_ATTEMPTS kegagalan berturut-turut, akun terkunci sementara.
// Sukses login menghapus counter.
//
// Penyimpanan in-memory — cukup untuk MVP single-instance. Untuk produksi
// multi-instance, ganti dengan Redis atau serupa (interface sama).
//
// Trade-off yang disadari: pihak ketiga bisa sengaja mengunci akun orang lain
// dengan mengirim password salah 5 kali. Lockout hanya 15 menit dan owner
// tetap bisa login dari IP berbeda setelah lockout berakhir.

const attempts = new Map<string, { count: number; lockedUntil: number | null }>();

const MAX_ATTEMPTS = 5;
const LOCKOUT_MS = 15 * 60 * 1000;

// Supabase Auth mencocokkan email case-insensitive; key throttle juga harus
// dinormalisasi agar variasi kapital tidak menghindari lockout per-akun.
function normalizeKey(key: string): string {
  return key.trim().toLowerCase();
}

export function assertNotLocked(key: string): void {
  const entry = attempts.get(normalizeKey(key));
  if (!entry?.lockedUntil) return;
  if (Date.now() < entry.lockedUntil) {
    const sisaDetik = Math.ceil((entry.lockedUntil - Date.now()) / 1000);
    throw new AppError(
      'RATE_LIMITED',
      `Akun terkunci sementara karena terlalu banyak percobaan login gagal. Coba lagi dalam ${sisaDetik} detik.`,
    );
  }
  // Lockout sudah lewat — mulai dari nol.
  attempts.delete(normalizeKey(key));
}

export function recordFailure(key: string): void {
  const kunci = normalizeKey(key);
  const entry = attempts.get(kunci);

  // Lockout sebelumnya sudah lewat — mulai dari nol.
  if (entry?.lockedUntil && Date.now() >= entry.lockedUntil) {
    attempts.set(kunci, { count: 1, lockedUntil: null });
    return;
  }

  if (!entry) {
    attempts.set(kunci, { count: 1, lockedUntil: null });
    return;
  }

  entry.count += 1;
  if (entry.count >= MAX_ATTEMPTS) {
    entry.lockedUntil = Date.now() + LOCKOUT_MS;
  }
  attempts.set(kunci, entry);
}

export function clearAttempts(key: string): void {
  attempts.delete(normalizeKey(key));
}

export function resetAll(): void {
  attempts.clear();
}
