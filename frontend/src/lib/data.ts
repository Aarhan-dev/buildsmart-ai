import { useCallback, useEffect, useState } from 'react';
import api, { describeApiError } from '../services/api';

/**
 * Small request cache: a page shows what it last had straight away and refreshes it once.
 * Identical requests in flight are shared, so two components never ask the same thing twice.
 */
const cache = new Map<string, unknown>();
const inflight = new Map<string, Promise<unknown>>();
const watchers = new Map<string, Set<() => void>>();

const request = <T,>(url: string): Promise<T> => {
  const running = inflight.get(url);
  if (running) return running as Promise<T>;
  const p = api.get<T>(url).then(r => { cache.set(url, r.data); return r.data; }).finally(() => inflight.delete(url));
  inflight.set(url, p);
  return p;
};

/** Refetch everything on screen whose address starts with one of these. */
export const invalidate = (...prefixes: string[]) => {
  [...cache.keys()].forEach(k => { if (prefixes.some(p => k.startsWith(p)) && !watchers.get(k)?.size) cache.delete(k); });
  watchers.forEach((set, url) => { if (prefixes.some(p => url.startsWith(p))) set.forEach(f => f()); });
};

export const clearCache = () => { cache.clear(); inflight.clear(); };

export function useApi<T>(url: string | null) {
  const [state, setState] = useState<{ url: string | null; data?: T; error?: string; status?: number; busy: boolean }>(
    () => ({ url, data: url ? cache.get(url) as T | undefined : undefined, busy: !!url }));

  const load = useCallback(async () => {
    if (!url) return;
    setState(s => ({ url, data: s.url === url ? s.data : cache.get(url) as T | undefined, busy: true }));
    try {
      const data = await request<T>(url);
      setState(s => s.url === url ? { url, data, busy: false } : s);
    } catch (e: any) {
      setState(s => s.url === url ? { url, data: s.data, error: describeApiError(e, 'Something went wrong. Please try again.'), status: e?.response?.status, busy: false } : s);
    }
  }, [url]);

  useEffect(() => {
    if (!url) return;
    void load();
    const set = watchers.get(url) ?? new Set();
    set.add(load);
    watchers.set(url, set);
    return () => { set.delete(load); };
  }, [url, load]);

  const fresh = state.url === url;
  const data = fresh ? state.data : url ? cache.get(url) as T | undefined : undefined;
  return { data, error: fresh ? state.error : undefined, status: fresh ? state.status : undefined, loading: !!url && data === undefined && (!fresh || !state.error), refreshing: state.busy, reload: load };
}

/** Error text for a failed change, including field problems reported by the API. */
export const explain = (e: any, fallback = 'This did not work. Please try again.'): string => {
  const detail = e?.response?.data?.detail;
  if (Array.isArray(detail)) {
    return detail.map((d: any) => {
      const field = (d.loc || []).filter((x: any) => typeof x === 'string' && x !== 'body').join(' ').replace(/_/g, ' ');
      const msg = String(d.msg).replace(/^Value error, /, '');
      return field && !msg.endsWith('.') ? `${field[0].toUpperCase()}${field.slice(1)}: ${msg.toLowerCase()}.` : msg;
    }).join(' ');
  }
  if (detail?.message) return detail.message;
  return describeApiError(e, fallback);
};

export async function send<T = any>(method: 'post' | 'put' | 'patch' | 'delete', url: string, body?: unknown, config?: object): Promise<T> {
  const r = method === 'delete' ? await api.delete(url, config) : await api[method](url, body, config);
  return r.data;
}

export async function download(url: string, filename: string) {
  let blob: Blob;
  try {
    blob = (await api.get(url, { responseType: 'blob' })).data;
  } catch (e: any) {
    // Error bodies arrive as blobs here; turn them back into a message.
    const text = await e?.response?.data?.text?.().catch(() => '');
    let detail: string | undefined;
    try { detail = JSON.parse(text).detail; } catch { /* not JSON */ }
    throw new Error(detail || describeApiError({ ...e, response: undefined }, 'The file could not be created.'));
  }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 10_000);
}
