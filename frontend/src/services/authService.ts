import { User } from '../types';
import api from './api';

export const authService = {
  async sendSignupOtp(email: string, fullName?: string) {
    try {
      const res = await api.post('/auth/send-signup-otp', {
        email: email.trim().toLowerCase(),
        full_name: fullName?.trim(),
      });
      return res.data;
    } catch (error: any) {
      const detail = error?.response?.data?.detail;
      const status = error?.response?.status;
      if (status === 404) {
        throw new Error(
          'Backend update pending on Render: the email OTP service is deploying. Please click "Manual Deploy" -> "Deploy latest commit" in your Render dashboard.'
        );
      }
      if (status === 409) {
        throw new Error('An account with this email already exists. Please log in instead.');
      }
      if (status === 429) {
        throw new Error(detail || 'Too many attempts. Please wait before requesting a new code.');
      }
      throw new Error(detail || error?.message || 'Unable to send verification OTP. Please try again.');
    }
  },

  async resendSignupOtp(email: string, fullName?: string) {
    try {
      const res = await api.post('/auth/resend-signup-otp', {
        email: email.trim().toLowerCase(),
        full_name: fullName?.trim(),
      });
      return res.data;
    } catch (error: any) {
      const detail = error?.response?.data?.detail;
      const status = error?.response?.status;
      if (status === 404) {
        throw new Error(
          'Backend update pending on Render: please click "Manual Deploy" -> "Deploy latest commit" in Render.'
        );
      }
      if (status === 429) {
        throw new Error(detail || 'Please wait before requesting a new code.');
      }
      throw new Error(detail || error?.message || 'Failed to resend verification code.');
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
        role: 'builder',
      });

      const { access_token, user } = res.data;
      localStorage.setItem('buildsmart_token', access_token);
      localStorage.setItem('buildsmart_current_user', JSON.stringify(user));
      return { user };
    } catch (error: any) {
      const detail = error?.response?.data?.detail;
      const status = error?.response?.status;
      if (status === 429) {
        throw new Error(detail || 'Too many attempts. Please request a new verification code.');
      }
      throw new Error(
        detail ||
        error?.message ||
        'Verification failed. Please check your verification code.'
      );
    }
  },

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
      const detail = error?.response?.data?.detail;
      const status = error?.response?.status;
      if (status === 403 && detail && detail.toLowerCase().includes('verification')) {
        const err: any = new Error(detail);
        err.isUnverified = true;
        throw err;
      }
      throw new Error(
        detail ||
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
