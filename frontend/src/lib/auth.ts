import api, { describeApiError } from '../services/api';
import { saveSession } from './session';
import type { SessionUser } from './session';

const post = async <T,>(path: string, body: object, fallback: string): Promise<T> => {
  try { return (await api.post(`/auth/${path}`, body)).data; } catch (e: any) {
    const err: any = new Error(describeApiError(e, fallback));
    err.status = e?.response?.status;
    err.unverified = err.status === 403 && /verif/i.test(err.message);
    throw err;
  }
};
type Session = { access_token: string; user: SessionUser };
type Sent = { message: string; expires_in: number; cooldown: number };
const mail = (e: string) => e.trim().toLowerCase();

export const signIn = async (email: string, password: string, remember: boolean) => saveSession(await post<Session>('login', { email: mail(email), password }, 'You could not be signed in.'), remember);
export const sendCode = (email: string, name: string, again = false) => post<Sent>(again ? 'resend-signup-otp' : 'send-signup-otp', { email: mail(email), full_name: name.trim() }, 'The code could not be sent. Please try again.');
export const verifySignup = async (body: Record<string, unknown> & { email: string }) => saveSession(await post<Session>('verify-signup-otp', { ...body, email: mail(body.email) }, 'The code could not be checked.'), true);
export const joinByInvite = async (body: { token: string; full_name: string; password: string; phone?: string }) => saveSession(await post<Session>('join', body, 'The account could not be created.'), true);
/** Says up front when codes cannot reach everyone. Best effort: the form works without it. */
export const emailNotice = async (): Promise<string> => { try { return (await api.get('/auth/email-status')).data.notice ?? ''; } catch { return ''; } };
export const forgotPassword = (email: string) => post<{ message: string }>('forgot-password', { email: mail(email) }, 'The reset code could not be requested.');
export const resetPassword = async (email: string, otp: string, new_password: string) => saveSession(await post<Session>('reset-password', { email: mail(email), otp, new_password }, 'The password could not be changed.'), true);
