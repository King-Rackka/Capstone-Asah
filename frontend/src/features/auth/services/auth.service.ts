import api from '../../../services/api';

import type {
  LoginRequest,
  LoginResult,
  RefreshResult,
  UserProfile,
  ApiResponse,
} from '../types/auth.types';

export const authService = {
  async login(credentials: LoginRequest): Promise<LoginResult> {
    const response = await api.post<ApiResponse<LoginResult>>(
      '/auth/login',
      credentials
    );

    return response.data.data;
  },

  async refresh(refreshToken: string): Promise<RefreshResult> {
    const response = await api.post<ApiResponse<RefreshResult>>(
      '/auth/refresh',
      {
        refresh_token: refreshToken,
      }
    );

    return response.data.data;
  },

  async me(accessToken?: string): Promise<UserProfile> {
    const response = await api.get<ApiResponse<UserProfile>>(
      '/auth/me',
      {
        headers: {
          ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
        },
      }
    );

    return response.data.data;
  },
};