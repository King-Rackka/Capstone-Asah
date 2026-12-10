import axios, { type InternalAxiosRequestConfig } from 'axios';
import type { ApiResponse, RefreshResult } from '../features/auth/types/auth.types';
import { applyRefresh, clearSession, getGeneration, getSession } from './session';

const options = {
  baseURL: import.meta.env.VITE_API_BASE_URL,
  timeout: 10000,
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' },
};
const api = axios.create(options);
const refreshClient = axios.create(options);
type RequestConfig = InternalAxiosRequestConfig & { _retried?: boolean; _generation?: number };
let pending: { generation: number; promise: Promise<string> } | null = null;
const isPublicAuth = (url?: string) => /^\/?auth\/(login|refresh)\/?(?:\?|$)/.test(url ?? '');

function refreshAccessToken(): Promise<string> {
  const current = getSession();
  const generation = getGeneration();
  if (!current) return Promise.reject(new Error('Sesi tidak tersedia.'));
  const existing = pending;
  if (existing !== null && existing.generation === generation) {
    return existing.promise;
  }
  const promise = (async () => {
    try {
      // Refresh token berpindah lewat cookie HttpOnly — tidak perlu body.
      const response = await refreshClient.post<ApiResponse<RefreshResult>>('/auth/refresh', {}, {
        withCredentials: true,
      });
      const result = response.data.data;
      if (!applyRefresh(result, generation)) throw new Error('Sesi telah berubah.');
      return result.access_token;
    } catch (error) {
      if (getGeneration() === generation && axios.isAxiosError(error) && error.response?.status === 401) {
        clearSession();
      }
      throw error;
    } finally {
      if (pending?.generation === generation) pending = null;
    }
  })();
  pending = { generation, promise };
  return promise;
}

api.interceptors.request.use(async (config: RequestConfig) => {
  if (isPublicAuth(config.url)) return config;
  const current = getSession();
  if (!current) {
    if (config._generation !== undefined) throw new Error('Sesi telah berubah.');
    config.headers.delete('Authorization');
    return config;
  }
  const generation = getGeneration();
  if (config._generation !== undefined && config._generation !== generation) {
    throw new Error('Sesi telah berubah.');
  }
  config._generation = generation;
  const token = !config._retried && current.expiresAt - Date.now() <= 30_000
    ? await refreshAccessToken() : current.access_token;
  if (generation !== getGeneration()) throw new Error('Sesi telah berubah.');
  config.headers.set('Authorization', `Bearer ${token}`);
  return config;
});

api.interceptors.response.use(response => response, async (error: unknown) => {
  if (!axios.isAxiosError(error)) throw error;
  const config = error.config as RequestConfig | undefined;
  const current = getSession();
  if (!config || !current || isPublicAuth(config.url) || error.response?.status !== 401 ||
      config._generation !== getGeneration()) throw error;
  if (config._retried) {
    if (config.headers.get('Authorization') === `Bearer ${current.access_token}`) clearSession();
    throw error;
  }
  config._retried = true;
  const token = config.headers.get('Authorization') === `Bearer ${current.access_token}`
    ? await refreshAccessToken() : current.access_token;
  if (config._generation !== getGeneration()) throw error;
  config.headers.set('Authorization', `Bearer ${token}`);
  return api.request(config);
});

export default api;