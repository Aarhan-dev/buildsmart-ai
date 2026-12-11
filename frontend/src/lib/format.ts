import { API_ORIGIN } from '../services/api';

/** The API sends UTC without a zone suffix. */
export const utc = (s: string | null | undefined): Date | null => {
  if (!s) return null;
  // A bare date is a calendar day, not midnight UTC (which is the day before west of Greenwich).
  const d = new Date(s.length === 10 ? `${s}T00:00:00` : /(Z|[+-]\d\d:\d\d)$/.test(s) ? s : `${s}Z`);
  return Number.isNaN(d.getTime()) ? null : d;
};

// The organisation chooses how dates and money are written.
let pattern = 'DD MMM YYYY';
let currency = 'INR';
let metric = true;
export const setFormats = (p: { date_format?: string; currency?: string; units?: string }) => { pattern = p.date_format || pattern; currency = p.currency || currency; metric = p.units !== 'imperial'; };
const two = (n: number) => String(n).padStart(2, '0');
const write = (d: Date) => pattern.replace('YYYY', String(d.getFullYear())).replace('MMM', d.toLocaleDateString('en', { month: 'short' })).replace('MM', two(d.getMonth() + 1)).replace('DD', pattern.includes('MMM') ? String(d.getDate()) : two(d.getDate()));

export const day = (s?: string | null, empty = 'Not set') => { const d = utc(s); return d ? write(d) : empty; };
export const dayTime = (s?: string | null) => utc(s)?.toLocaleString(undefined, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) ?? 'Not set';
export const shortDay = (s?: string | null) => utc(s)?.toLocaleDateString(undefined, { day: 'numeric', month: 'short' }) ?? '';
export const iso = (d: Date) => d.toLocaleDateString('sv');
export const todayIso = () => iso(new Date());
export const addDays = (s: string, n: number) => { const d = utc(s)!; d.setDate(d.getDate() + n); return iso(d); };
export const daysBetween = (a: string, b: string) => Math.round((utc(b)!.getTime() - utc(a)!.getTime()) / 86400000);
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
/** "in 3 days", "today", "5 days late": how far a due date is. */
export const due = (s?: string | null) => {
  if (!s) return '';
  const n = daysBetween(todayIso(), s.slice(0, 10));
  return n === 0 ? 'today' : n === 1 ? 'tomorrow' : n === -1 ? '1 day late' : n < 0 ? `${-n} days late` : n < 15 ? `in ${n} days` : day(s);
};

const locale = () => currency === 'INR' ? 'en-IN' : undefined;
export const money = (n?: number | null) => new Intl.NumberFormat(locale(), { style: 'currency', currencyDisplay: 'narrowSymbol', currency, minimumFractionDigits: Number.isInteger(n ?? 0) ? 0 : 2, maximumFractionDigits: 2 }).format(n ?? 0);
/** Short form for headline figures; the exact amount belongs in a title or table nearby. */
export const moneyShort = (n?: number | null) => Math.abs(n ?? 0) < 10000 ? money(n) : new Intl.NumberFormat(locale(), { style: 'currency', currencyDisplay: 'narrowSymbol', currency, notation: 'compact', maximumFractionDigits: 2 }).format(n ?? 0);
export const currencySign = () => new Intl.NumberFormat(locale(), { style: 'currency', currencyDisplay: 'narrowSymbol', currency }).formatToParts(0).find(p => p.type === 'currency')?.value ?? currency;
export const qty = (n?: number | null) => new Intl.NumberFormat(locale(), { maximumFractionDigits: 3 }).format(n ?? 0);

export const area = (n?: number | null) => `${qty(n)} ${metric ? 'm²' : 'sq ft'}`;

export const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`;
export const bytes = (n: number) => n >= 1048576 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`;
export const plural = (n: number, one: string, many = `${one}s`) => `${n.toLocaleString()} ${n === 1 ? one : many}`;
export const words = (s?: string | null) => { const t = (s ?? '').replace(/[_-]/g, ' '); return t ? t[0].toUpperCase() + t.slice(1) : ''; };
export const media = (path?: string | null) => path ? (path.startsWith('/') ? API_ORIGIN + path : path) : undefined;
