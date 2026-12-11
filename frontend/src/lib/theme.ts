import { useEffect, useSyncExternalStore } from 'react';

/**
 * Light or dark. The choice is kept in this browser; "device" follows the operating system.
 * index.html sets the same attribute before the first paint, so keep the key and the rule in step with it.
 */
export type Choice = 'light' | 'dark' | 'device';
const KEY = 'safesite_theme';
const device = window.matchMedia('(prefers-color-scheme: dark)');
const read = (): Choice => { try { const v = localStorage.getItem(KEY); return v === 'light' || v === 'dark' ? v : 'device'; } catch { return 'device'; } };

let choice = read();
let paper = 0; // screens that show a printed sheet stay light
const listeners = new Set<() => void>();
const shown = () => (choice === 'device' ? (device.matches ? 'dark' : 'light') : choice);
const apply = () => {
  document.documentElement.dataset.theme = paper ? 'light' : shown();
  listeners.forEach(l => l());
};
const subscribe = (l: () => void) => { listeners.add(l); return () => { listeners.delete(l); }; };

export const setTheme = (next: Choice) => {
  choice = next;
  try { if (next === 'device') localStorage.removeItem(KEY); else localStorage.setItem(KEY, next); } catch { /* storage unavailable: lasts until reload */ }
  apply();
};
device.addEventListener('change', apply);
window.addEventListener('storage', e => { if (e.key === KEY || e.key === null) { choice = read(); apply(); } });
apply();

export const useThemeChoice = () => useSyncExternalStore(subscribe, () => choice);
export const useDark = () => useSyncExternalStore(subscribe, () => shown() === 'dark');
export const useLightPaper = () => useEffect(() => { paper++; apply(); return () => { paper--; apply(); }; }, []);
