import { createContext } from 'react';

import type {
  AuthUser,
  LoginRequest,
} from '../features/auth/types/auth.types';

export interface AuthContextType {
  user: AuthUser | null;
  accessToken: string | null;
  isAuthenticated: boolean;
  updateCurrentUser: (user: AuthUser) => void;

  login: (credentials: LoginRequest) => Promise<AuthUser>;
  logout: () => void;
}

export const AuthContext =
  createContext<AuthContextType | undefined>(undefined);
  