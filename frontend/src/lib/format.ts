import { API_ORIGIN } from '../services/api';

/** The API sends UTC without a zone suffix. */
export const utc = (s: string | null | undefined): Date | null => {
  if (!s) return null;
  // A bare date is a calendar day, not midnight UTC (which is the day before west of Greenwich).
  const d = new Date(s.length === 10 ? `${s}T00:00:00` : /(Z|[+-]\d\d:\d\d)$/.test(s) ? s : `${s}Z`);
  return Number.isNaN(d.getTime()) ? null : d;
};
export const day = (s?: string | null) => utc(s)?.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }) ?? 'Not set';
export const dayTime = (s?: string | null) => utc(s)?.toLocaleString(undefined, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) ?? 'Not set';
export const ago = (s?: string | null) => {
  const d = utc(s);
  if (!d) return 'never';
  const sec = Math.round((Date.now() - d.getTime()) / 1000);
  if (sec < 60) return 'just now';
  if (sec < 3600) return `${Math.floor(sec / 60)} min ago`;
  if (sec < 86400) return `${Math.floor(sec / 3600)} h ago`;
  if (sec < 7 * 86400) return `${Math.floor(sec / 86400)} d ago`;
  return day(s);
};
export const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`;
export const bytes = (n: number) => n >= 1048576 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`;
export const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
export const media = (path?: string | null) => path ? (path.startsWith('/') ? API_ORIGIN + path : path) : undefined;
