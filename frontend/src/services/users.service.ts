import api from './api';

import type {
  UserProfile,
  CreateUserPayload,
  UpdateUserPayload,
} from '../types/users.types';

interface ApiResponse<T> {
  success: boolean;
  data: T;
}

export async function getUsers(accessToken: string) {
  const response = await api.get<ApiResponse<UserProfile[]>>(
    '/users',
    {
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    }
  );

  return response.data.data;
}

export async function createUser(
  payload: CreateUserPayload,
  accessToken: string
) {
  const response = await api.post<ApiResponse<UserProfile>>(
    '/users',
    payload,
    {
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    }
  );

  return response.data.data;
}

export async function updateUser(
  id: string,
  payload: UpdateUserPayload,
  accessToken: string
) {
  const response = await api.patch<ApiResponse<UserProfile>>(
    `/users/${id}`,
    payload,
    {
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    }
  );

  return response.data.data;
}