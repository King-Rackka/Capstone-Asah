import { useSyncExternalStore, type ReactNode } from 'react';
import { AuthContext } from './auth-context';
import { authService } from '../features/auth/services/auth.service';
import type { LoginRequest } from '../features/auth/types/auth.types';
import { clearSession, getSession, startSession, subscribeSession, updateSessionUser, type Session } from '../services/session';

interface AuthProviderProps { children: ReactNode }

export function AuthProvider({ children }: AuthProviderProps) {
  const session = useSyncExternalStore<Session | null>(subscribeSession, getSession);
  const login = async (credentials: LoginRequest) => {
    const result = await authService.login(credentials);
    startSession(result);
    return result.user;
  };
  return (
    <AuthContext.Provider value={{
      user: session?.user ?? null,
      accessToken: session?.access_token ?? null,
      isAuthenticated: session !== null,
      login,
      logout: clearSession,
      updateCurrentUser: updateSessionUser,
    }}>
      {children}
    </AuthContext.Provider>
  );
}