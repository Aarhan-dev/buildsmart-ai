import { User } from '../types';
import api from './api';

export const authService = {
  async signUp(email: string, password: string, fullName: string) {
    try {
      const res = await api.post('/auth/register', {
        email: email.trim().toLowerCase(),
        password,
        full_name: fullName.trim(),
        role: 'builder',
      });

      const { access_token, user } = res.data;

      localStorage.setItem('buildsmart_token', access_token);
      localStorage.setItem('buildsmart_current_user', JSON.stringify(user));

      return { user };
    } catch (error: any) {
      throw new Error(
        error?.response?.data?.detail ||
        error?.message ||
        'Unable to create account. Please try again.'
      );
    }
  },

  async signIn(email: string, password: string) {
    try {
      const res = await api.post('/auth/login', {
        email: email.trim().toLowerCase(),
        password,
      });

      const { access_token, user } = res.data;

      localStorage.setItem('buildsmart_token', access_token);
      localStorage.setItem('buildsmart_current_user', JSON.stringify(user));

      return { user };
    } catch (error: any) {
      throw new Error(
        error?.response?.data?.detail ||
        error?.message ||
        'Invalid email or password.'
      );
    }
  },

  async signOut() {
    localStorage.removeItem('buildsmart_current_user');
    localStorage.removeItem('buildsmart_token');
    localStorage.removeItem('buildsmart_user');
  },

  getCurrentUser(): User | null {
    try {
      const raw = localStorage.getItem('buildsmart_current_user');
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  },

  updateProfile(updates: Partial<User>) {
    const current = this.getCurrentUser();
    if (!current) return null;

    const updated = { ...current, ...updates };

    localStorage.setItem(
      'buildsmart_current_user',
      JSON.stringify(updated)
    );

    return updated;
  },
};
