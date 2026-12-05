import type { AuthRole } from '../features/auth/types/auth.types';

export const ROLE_ROUTES: Record<AuthRole, string> = {
  owner: '/owner/dashboard',
  kasir: '/kasir/dashboard',
  staf_dapur: '/staf-dapur/dashboard',
};

export function getDashboardRoute(role: AuthRole): string {
  return ROLE_ROUTES[role];
}