import { useSyncExternalStore } from 'react';

/** The signed-in person and the open organisation. Everything that reads or writes them goes through here. */
export interface SessionUser { id: number; email: string; full_name: string; phone?: string | null; is_verified?: boolean; created_at?: string }

const TOKEN = 'buildsmart_token', USER = 'buildsmart_current_user', ORG = 'safesite_org';
const stores = () => [localStorage, sessionStorage];
const read = (k: string) => { try { return localStorage.getItem(k) ?? sessionStorage.getItem(k); } catch { return null; } };
const parse = (): SessionUser | null => { try { const raw = read(USER); return raw && read(TOKEN) ? JSON.parse(raw) : null; } catch { return null; } };

let user = parse();
let org = Number(read(ORG)) || null;
const listeners = new Set<() => void>();
const changed = () => listeners.forEach(l => l());

export const getToken = () => read(TOKEN);
export const getOrg = () => org;
export const setOrg = (id: number | null) => {
  org = id;
  try { if (id) localStorage.setItem(ORG, String(id)); else localStorage.removeItem(ORG); } catch { /* storage unavailable */ }
};
/** "Remember me" keeps the session in this browser; without it, it ends when the tab closes. */
export const saveSession = (r: { access_token: string; user: SessionUser }, remember?: boolean) => {
  const keep = remember ?? !sessionStorage.getItem(TOKEN);
  stores().forEach(s => { s.removeItem(TOKEN); s.removeItem(USER); });
  const s = keep ? localStorage : sessionStorage;
  s.setItem(TOKEN, r.access_token); s.setItem(USER, JSON.stringify(r.user));
  user = r.user; changed();
};
export const updateUser = (u: SessionUser) => { (sessionStorage.getItem(TOKEN) ? sessionStorage : localStorage).setItem(USER, JSON.stringify(u)); user = u; changed(); };
export const endSession = () => {
  stores().forEach(s => { s.removeItem(TOKEN); s.removeItem(USER); s.removeItem('buildsmart_user'); });
  user = null; changed();
};
window.addEventListener('storage', e => { if (e.key === TOKEN || e.key === null) { const next = parse(); if (next?.id !== user?.id) { user = next; changed(); } } });
export const useUser = () => useSyncExternalStore(l => { listeners.add(l); return () => { listeners.delete(l); }; }, () => user);
