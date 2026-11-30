import type { AuthRole } from '../features/auth/types/auth.types';

export interface UserProfile {
  id: string;
  nama: string;
  email?: string | null;
  role: AuthRole;
  is_active: boolean;
  created_at?: string;
}

export interface CreateUserPayload {
  nama: string;
  email: string;
  password: string;
  role: AuthRole;
}

export interface UpdateUserPayload {
  nama?: string;
  role?: AuthRole;
  is_active?: boolean;
}

export const ROLE_LABELS: Record<AuthRole, string> = {
  owner: 'Owner',
  kasir: 'Kasir',
  staf_dapur: 'Staf dapur',
};