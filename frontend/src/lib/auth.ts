import api, { describeApiError } from '../services/api';
import { send as call } from './data';
import { endSession, getToken, saveSession, setOrg } from './session';
import type { SessionUser } from './session';

const post = async <T,>(path: string, body: object, fallback: string): Promise<T> => {
  try { return (await api.post(`/auth/${path}`, body)).data; } catch (e: any) {
    const err: any = new Error(describeApiError(e, fallback));
    err.status = e?.response?.status;
    err.unverified = err.status === 403 && /verif/i.test(err.message);
    err.byLink = err.unverified && /link/i.test(err.message);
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
/** Whether this server emails codes or links, and whether email is limited right now. Best effort: the form works without it. */
export const emailStatus = async (): Promise<{ notice: string; links: boolean }> => {
  try { const { notice, method } = (await api.get('/auth/email-status')).data; return { notice: notice ?? '', links: method === 'link' }; } catch { return { notice: '', links: false }; }
};
/** Ends the session on the server too. Best effort: signing out here must work without a connection. */
export const leave = () => {
  const token = getToken();
  if (token) api.post('/auth/logout', null, { headers: { Authorization: `Bearer ${token}` } }).catch(() => {});
  endSession();
};

// ---- links instead of codes
export const signupLink = (email: string, name: string, password: string, phone?: string) => post<Sent>('signup-link', { email: mail(email), full_name: name.trim(), password, phone }, 'The account could not be created. Please try again.');
export const resendLink = (email: string) => post<Sent>('resend-link', { email: mail(email) }, 'A new link could not be sent.');
export interface LinkInfo { kind: 'confirm' | 'reset'; email: string }
/** `back`: the secret came from the Continue button of Firebase's own page. Otherwise it is Firebase's code itself. */
export const checkLink = (secret: string, back: boolean) => post<LinkInfo>(back ? 'check-back' : 'check-link', back ? { mail: secret } : { code: secret }, 'This link could not be checked.');
export const useLink = async (secret: string, back: boolean, kind: LinkInfo['kind'], password: string) => saveSession(await (back ? post<Session>('finish-link', { mail: secret, password }, 'You could not be signed in.')
  : kind === 'confirm' ? post<Session>('confirm-link', { code: secret, password }, 'The address could not be confirmed.') : post<Session>('reset-link', { code: secret, new_password: password }, 'The password could not be changed.')), true);

/** The organisation from the sign-up form waits in this browser until the address is confirmed. It never holds the password. */
const WAITING = 'safesite_new_organisation';
export const keepOrganisation = (email: string, organisation: object | undefined) => {
  try { if (organisation) localStorage.setItem(WAITING, JSON.stringify({ email: mail(email), organisation, at: Date.now() })); else localStorage.removeItem(WAITING); } catch { /* asked again after signing in */ }
};
/** Creates it for someone who just confirmed and belongs to no organisation yet. On another device the app simply asks again. */
export const openOrganisation = async (email: string) => {
  try {
    const kept = JSON.parse(localStorage.getItem(WAITING) ?? 'null');
    if (!kept || kept.email !== mail(email) || Date.now() - kept.at > 4 * 86400_000) return;
    if (!(await api.get('/orgs')).data.length) setOrg((await call<{ id: number }>('post', '/orgs', kept.organisation)).id);
    localStorage.removeItem(WAITING);
  } catch { /* the app asks for the organisation */ }
};
export const forgotPassword = (email: string) => post<{ message: string }>('forgot-password', { email: mail(email) }, 'The reset code could not be requested.');
export const resetPassword = async (email: string, otp: string, new_password: string) => saveSession(await post<Session>('reset-password', { email: mail(email), otp, new_password }, 'The password could not be changed.'), true);
