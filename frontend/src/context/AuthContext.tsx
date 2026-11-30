import { useState } from 'react';
import type { ReactNode } from 'react';

import { AuthContext } from './auth-context';

import { authService } from
  '../features/auth/services/auth.service';

import type {
  AuthUser,
  LoginRequest,
  LoginResult,
} from '../features/auth/types/auth.types';

interface AuthProviderProps {
  children: ReactNode;
}

const SESSION_KEY = 'madani_session';

function getStoredSession(): LoginResult | null {
  try {
    const stored = sessionStorage.getItem(SESSION_KEY);

    return stored ? JSON.parse(stored) : null;
  } catch {
    return null;
  }
}

export function AuthProvider({
  children,
}: AuthProviderProps) {

  const [session, setSession] =
    useState<LoginResult | null>(getStoredSession);

  // Login
  const login = async (credentials: LoginRequest) => {
    const result = await authService.login(credentials);

    sessionStorage.setItem(
      SESSION_KEY,
      JSON.stringify(result)
    );

    setSession(result);

    return result.user;
  };

  // Logout
  const logout = () => {
    sessionStorage.removeItem(SESSION_KEY);
    setSession(null);
  };

  // Update profil pengguna
  const updateCurrentUser = (user: AuthUser) => {
    if (!session) return;

    const updatedSession = {
      ...session,
      user,
    };

    sessionStorage.setItem(
      SESSION_KEY,
      JSON.stringify(updatedSession)
    );

    setSession(updatedSession);
  };

  return (
    <AuthContext.Provider
      value={{
        user: session?.user ?? null,
        accessToken: session?.access_token ?? null,
        isAuthenticated: session !== null,
        login,
        logout,
        updateCurrentUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}