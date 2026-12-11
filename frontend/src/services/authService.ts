import { User } from '../types';
import api, { describeApiError } from './api';

export const authService = {
  /** Says up front when codes cannot reach everyone. Best effort: the form works without it. */
  async emailNotice(): Promise<string> {
    try { return (await api.get('/auth/email-status')).data.notice ?? ''; } catch { return ''; }
  },

  async sendSignupOtp(email: string, fullName?: string) {
    try {
      const res = await api.post('/auth/send-signup-otp', {
        email: email.trim().toLowerCase(),
        full_name: fullName?.trim(),
      });
      return res.data as { success: boolean; message: string; expires_in: number; cooldown: number };
    } catch (error: any) {
      throw new Error(describeApiError(error, 'Unable to send the verification code. Please try again.'));
    }
  },

  async resendSignupOtp(email: string, fullName?: string) {
    try {
      const res = await api.post('/auth/resend-signup-otp', {
        email: email.trim().toLowerCase(),
        full_name: fullName?.trim(),
      });
      return res.data as { success: boolean; message: string; expires_in: number; cooldown: number };
    } catch (error: any) {
      throw new Error(describeApiError(error, 'Failed to resend the verification code.'));
    }
  },

  async verifySignupOtp(email: string, otp: string, password: string, fullName: string, phone?: string) {
    const cleanEmail = email.trim().toLowerCase();
    try {
      const res = await api.post('/auth/verify-signup-otp', {
        email: cleanEmail,
        otp: otp.trim(),
        password,
        full_name: fullName.trim(),
        phone,
      });

      const { access_token, user } = res.data;
      localStorage.setItem('buildsmart_token', access_token);
      localStorage.setItem('buildsmart_current_user', JSON.stringify(user));
      return { user };
    } catch (error: any) {
      throw new Error(describeApiError(error, 'Verification failed. Please check your verification code.'));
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
      const detail = error?.response?.data?.detail;
      const status = error?.response?.status;
      if (status === 403 && detail && detail.toLowerCase().includes('verification')) {
        const err: any = new Error(detail);
        err.isUnverified = true;
        throw err;
      }
      throw new Error(describeApiError(error, 'Invalid email or password.'));
    }
  },

  async forgotPassword(email: string) {
    try {
      return (await api.post('/auth/forgot-password', { email: email.trim().toLowerCase() })).data as { message: string };
    } catch (error: any) {
      throw new Error(describeApiError(error, 'The reset code could not be requested.'));
    }
  },

  async resetPassword(email: string, otp: string, newPassword: string) {
    try {
      const res = await api.post('/auth/reset-password', { email: email.trim().toLowerCase(), otp: otp.trim(), new_password: newPassword });
      return this.storeSession(res.data);
    } catch (error: any) {
      throw new Error(describeApiError(error, 'The password could not be changed.'));
    }
  },

  storeSession({ access_token, user }: { access_token: string; user: User }) {
    localStorage.setItem('buildsmart_token', access_token);
    localStorage.setItem('buildsmart_current_user', JSON.stringify(user));
    return { user };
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
