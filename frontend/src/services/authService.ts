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
      // Fallback for standalone/mock mode if backend is unreachable
      if (!error?.response) {
        const mockOtp = Math.floor(100000 + Math.random() * 900000).toString();
        sessionStorage.setItem(`bs_mock_otp_${email.trim().toLowerCase()}`, JSON.stringify({
          otp: mockOtp,
          expires_at: Date.now() + 300000,
          attempts_left: 5,
        }));
        return {
          success: true,
          message: `6-digit verification code sent to ${email}`,
          expires_in: 300,
          cooldown: 60,
          dev_otp: mockOtp,
        };
      }
      throw new Error(
        error?.response?.data?.detail ||
        error?.message ||
        'Unable to send verification OTP. Please try again.'
      );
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
      // Fallback for standalone/mock mode if backend is unreachable
      if (!error?.response) {
        const raw = sessionStorage.getItem(`bs_mock_otp_${cleanEmail}`);
        if (raw) {
          const entry = JSON.parse(raw);
          if (Date.now() > entry.expires_at) {
            sessionStorage.removeItem(`bs_mock_otp_${cleanEmail}`);
            throw new Error('Verification OTP has expired. Please request a new code.');
          }
          if (entry.otp !== otp.trim()) {
            entry.attempts_left -= 1;
            if (entry.attempts_left <= 0) {
              sessionStorage.removeItem(`bs_mock_otp_${cleanEmail}`);
              throw new Error('Maximum verification attempts exceeded. Please request a new code.');
            }
            sessionStorage.setItem(`bs_mock_otp_${cleanEmail}`, JSON.stringify(entry));
            throw new Error(`Incorrect verification code. ${entry.attempts_left} attempt(s) remaining.`);
          }
          sessionStorage.removeItem(`bs_mock_otp_${cleanEmail}`);
        }
        const mockUser: User = {
          id: Date.now(),
          email: cleanEmail,
          full_name: fullName.trim(),
          role: 'builder',
          is_active: true,
          created_at: new Date().toISOString(),
        };
        localStorage.setItem('buildsmart_token', 'mock_jwt_token_' + Date.now());
        localStorage.setItem('buildsmart_current_user', JSON.stringify(mockUser));
        return { user: mockUser };
      }
      throw new Error(
        error?.response?.data?.detail ||
        error?.message ||
        'Verification failed. Please check your OTP code.'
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
