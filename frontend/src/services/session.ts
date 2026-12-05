import type { AuthUser, LoginResult, RefreshResult } from '../features/auth/types/auth.types';

// Access token disimpan di sini; refresh token berpindah lewat cookie HttpOnly
// milik backend dan tidak pernah disimpan oleh skrip.
export type Session = LoginResult & { expiresAt: number };
const KEY = 'madani_session';
const listeners = new Set<() => void>();
let generation = 0;

function restore(): Session | null {
  try {
    const raw = sessionStorage.getItem(KEY);
    if (!raw) return null;
    const value = JSON.parse(raw) as Session;
    if (!value.access_token || !value.user?.id) return null;
    // Sesi lama tanpa expiresAt akan diperbarui pada request berikutnya.
    return { ...value, expiresAt: Number.isFinite(value.expiresAt) ? value.expiresAt : 0 };
  } catch { return null; }
}
let session = restore();
function publish(next: Session | null) {
  session = next;
  try {
    if (next) sessionStorage.setItem(KEY, JSON.stringify(next));
    else sessionStorage.removeItem(KEY);
  } catch { /* Sesi tetap tersedia di memori jika storage tidak tersedia. */ }
  listeners.forEach(listener => listener());
}
export const getSession = (): Session | null => session;
export const getGeneration = () => generation;
export function subscribeSession(listener: () => void): () => void {
  listeners.add(listener);
  return () => { listeners.delete(listener); };
}
export function startSession(result: LoginResult) {
  generation++;
  publish({ ...result, expiresAt: Date.now() + result.expires_in * 1000 });
}
export function clearSession() {
  generation++;
  publish(null);
}
export function applyRefresh(result: RefreshResult, expectedGeneration: number) {
  if (!session || generation !== expectedGeneration) return false;
  publish({ ...session, ...result, expiresAt: Date.now() + result.expires_in * 1000 });
  return true;
}
export function updateSessionUser(user: AuthUser) {
  if (session?.user.id === user.id) publish({ ...session, user });
}
