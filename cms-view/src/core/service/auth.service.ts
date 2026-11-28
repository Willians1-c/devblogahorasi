import { apiRequest } from '@shared/service/api-client.service';

export interface AuthUser {
  username: string;
  role: 'admin';
}

export const authService = {
  currentUser(): Promise<AuthUser> {
    return apiRequest<AuthUser>('/auth/me');
  },

  logout(): Promise<{ message: string }> {
    return apiRequest<{ message: string }>('/auth/logout', { method: 'POST' });
  },
};

export const LOGIN_URL =
  import.meta.env.VITE_LOGIN_URL || 'http://127.0.0.1:5500/login.html';
