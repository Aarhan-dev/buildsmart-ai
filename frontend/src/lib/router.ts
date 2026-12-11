import { useSyncExternalStore } from 'react';

/** Hash routes keep deep links working on any static host without rewrite rules. */
export interface Route { path: string[]; query: URLSearchParams; key: string }

const parse = (): Route => {
  const raw = window.location.hash.replace(/^#\/?/, '');
  const [path, query = ''] = raw.split('?');
  return { path: path.split('/').filter(Boolean).map(decodeURIComponent), query: new URLSearchParams(query), key: raw };
};

// Emails lead here with a secret in the address itself (?mail=… or ?mode=…&oobCode=…). Move it to a page of ours and out of the history.
const mail = new URLSearchParams(window.location.search);
if (mail.get('mail')) history.replaceState(null, '', `${window.location.pathname}#/link?mail=${encodeURIComponent(mail.get('mail')!)}`);
else if (mail.get('oobCode')) history.replaceState(null, '', `${window.location.pathname}#/link?code=${encodeURIComponent(mail.get('oobCode')!)}`);

let current = parse();
const listeners = new Set<() => void>();
window.addEventListener('hashchange', () => {
  current = parse();
  listeners.forEach(l => l());
});

export const useRoute = () => useSyncExternalStore(l => { listeners.add(l); return () => { listeners.delete(l); }; }, () => current);

export const href = (path: string, query?: Record<string, string | number | null | undefined>) => {
  const q = new URLSearchParams();
  Object.entries(query || {}).forEach(([k, v]) => { if (v !== null && v !== undefined && v !== '') q.set(k, String(v)); });
  const s = q.toString();
  return `#/${path}${s ? `?${s}` : ''}`;
};

export const navigate = (path: string, query?: Record<string, string | number | null | undefined>, replace = false) => {
  const target = href(path, query);
  if (replace) {
    history.replaceState(null, '', target);
    window.dispatchEvent(new HashChangeEvent('hashchange'));
  } else {
    window.location.hash = target;
  }
};
