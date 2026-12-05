import api from '../../../services/api';

import type {
  LoginRequest,
  LoginResult,
  RefreshResult,
  UserProfile,
  ApiResponse,
} from '../types/auth.types';

export const authService = {
  async changePassword(current_password: string, new_password: string) {
    await api.patch('/auth/password', { current_password, new_password });
  },
  async login(credentials: LoginRequest): Promise<LoginResult> {
    const response = await api.post<ApiResponse<LoginResult>>(
      '/auth/login',
      credentials
    );

    return response.data.data;
  },

  async refresh(): Promise<RefreshResult> {
    // Refresh token berpindah lewat cookie HttpOnly — tidak dikirim skrip.
    const response = await api.post<ApiResponse<RefreshResult>>('/auth/refresh', {}, {
      withCredentials: true,
    });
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