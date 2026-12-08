import axios from 'axios';
import { tokens } from './tokens';
import type { ApiResponse, TokenPair } from '@/types/api';

const BASE_URL = (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000';

export const api = axios.create({
  baseURL: `${BASE_URL}/api/v1`,
  headers: { 'Content-Type': 'application/json' },
});

let isRefreshing = false;
let refreshQueue: Array<(token: string) => void> = [];

function drainRefreshQueue(token: string) {
  refreshQueue.forEach(cb => cb(token));
  refreshQueue = [];
}

api.interceptors.request.use(config => {
  if (typeof FormData !== "undefined" && config.data instanceof FormData) {
    config.headers.delete("Content-Type");
  }

  const token = tokens.getAccess();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  res => res,
  async error => {
    const original = error.config as typeof error.config & { _retry?: boolean };

    if (error.response?.status !== 401 || original._retry) {
      return Promise.reject(error);
    }

    const refreshToken = tokens.getRefresh();
    if (!refreshToken) {
      tokens.clear();
      window.location.href = '/login';
      return Promise.reject(error);
    }

    if (isRefreshing) {
      return new Promise(resolve => {
        refreshQueue.push(token => {
          original.headers.Authorization = `Bearer ${token}`;
          resolve(api(original));
        });
      });
    }

    original._retry = true;
    isRefreshing = true;

    try {
      const { data } = await axios.post<ApiResponse<TokenPair>>(
        `${BASE_URL}/api/v1/auth/refresh`,
        { refresh_token: refreshToken },
      );
      const { access_token, refresh_token } = data.data;
      tokens.set(access_token, refresh_token);
      drainRefreshQueue(access_token);
      original.headers.Authorization = `Bearer ${access_token}`;
      return api(original);
    } catch {
      tokens.clear();
      window.location.href = '/login';
      return Promise.reject(error);
    } finally {
      isRefreshing = false;
    }
  },
);

export function extractApiErrors(error: unknown): Record<string, string> {
  if (!axios.isAxiosError(error)) return {};
  const data = error.response?.data as { errors?: Array<{ field: string | null; message: string }> } | undefined;
  if (!data?.errors) return {};
  const fieldErrors: Record<string, string> = {};
  for (const e of data.errors) {
    if (e.field) fieldErrors[e.field] = e.message;
    else fieldErrors['root'] = e.message;
  }
  return fieldErrors;
}

export function getApiErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) return 'An unexpected error occurred.';
  const data = error.response?.data as { errors?: Array<{ message: string }> } | undefined;
  if (data?.errors?.[0]) return data.errors[0].message;
  return error.message || 'An unexpected error occurred.';
}
