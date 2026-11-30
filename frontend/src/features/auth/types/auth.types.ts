export type AuthRole = 'owner' | 'kasir' | 'staf_dapur';

export interface LoginRequest {
  email: string;
  password: string;
}

export interface AuthUser {
  id: string;
  nama: string;
  role: AuthRole;
}

export interface LoginResult {
  access_token: string;
  refresh_token: string;
  expires_in: number;
  token_type: 'bearer';
  user: AuthUser;
}

export interface RefreshResult {
  access_token: string;
  refresh_token: string;
  expires_in: number;
  token_type: 'bearer';
}

export interface UserProfile extends AuthUser {
  is_active: boolean;
}

export interface ApiResponse<T> {
  success: true;
  data: T;
}

export interface ApiErrorResponse {
  success: false;
  error: {
    code: string;
    message: string;
    details: {
      field: string;
      message: string;
    }[];
  };
}