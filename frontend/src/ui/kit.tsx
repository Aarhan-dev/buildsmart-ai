import React, { useEffect, useId, useRef, useState } from 'react';
import { AlertTriangle, CalendarRange, Check as Tick, CheckCircle2, ChevronDown, ChevronLeft, Info, X } from 'lucide-react';
import type { Severity, Status } from '../lib/types';

export const cx = (...c: (string | number | false | null | undefined)[]) => c.filter(Boolean).join(' ');

/* ------------------------------------------------------------------ buttons */
type BtnProps = React.ButtonHTMLAttributes<HTMLButtonElement> & { kind?: 'primary' | 'plain' | 'quiet' | 'danger'; small?: boolean; busy?: boolean };
export const Button: React.FC<BtnProps> = ({ kind = 'plain', small, busy, children, className, disabled, type = 'button', ...rest }) => (
  <button type={type} disabled={disabled || busy} aria-busy={busy || undefined} className={cx('btn', `btn-${kind}`, small && 'btn-sm', className)} {...rest}>
    {busy && <Spinner />}{children}
  </button>
);
export const LinkButton: React.FC<{ href: string; kind?: BtnProps['kind']; small?: boolean; className?: string; children: React.ReactNode }> =
  ({ kind = 'plain', small, className, ...rest }) => <a className={cx('btn', `btn-${kind}`, small && 'btn-sm', className)} {...rest} />;

/* ------------------------------------------------------------------ waiting */
export const Spinner = () => <span aria-hidden="true" className="inline-block h-4 w-4 shrink-0 animate-spin rounded-full border-2 border-current border-r-transparent" />;
export const Skeleton: React.FC<{ className?: string }> = ({ className }) => <span aria-hidden="true" className={cx('skeleton block h-4', className)} />;
/** Stands where rows will appear, so the page does not jump when they arrive. */
export const Loading: React.FC<{ label?: string; rows?: number }> = ({ label = 'Loading', rows = 5 }) => (
  <div role="status" className="space-y-4 px-1 py-5"><span className="sr-only">{label}</span>
    {Array.from({ length: rows }, (_, i) => <div key={i} className="flex items-center gap-4"><Skeleton className="h-9 w-9 shrink-0 rounded-lg" /><div className="flex-1 space-y-2"><Skeleton className={['w-2/5', 'w-1/2', 'w-1/3'][i % 3]} /><Skeleton className="h-3 w-1/4" /></div><Skeleton className="hidden w-24 sm:block" /></div>)}
  </div>
);
export const PanelLoading: React.FC<{ className?: string }> = ({ className }) => <div role="status" className={cx('panel space-y-4 p-5', className)}><span className="sr-only">Loading</span><Skeleton className="w-40" /><Skeleton className="h-28 w-full" /></div>;

/* ------------------------------------------------------------------ page structure */
export const Page: React.FC<{ title: string; lead?: React.ReactNode; actions?: React.ReactNode; back?: { href: string; label: string }; wide?: boolean; tabs?: React.ReactNode; children: React.ReactNode }> =
  ({ title, lead, actions, back, wide, tabs, children }) => {
    useEffect(() => { document.title = `${title} · SafeSite 360`; }, [title]);
    return (
      <div className={cx('page-in mx-auto px-4 pb-20 pt-5 sm:px-7 sm:pt-7', wide === false ? 'max-w-[920px]' : 'max-w-[1480px]')}>
        {back && <a href={back.href} className="-ml-1 mb-1.5 inline-flex items-center gap-0.5 text-[14px] font-medium text-soft hover:text-accent"><ChevronLeft size={16} aria-hidden="true" />{back.label}</a>}
        <header className={cx('flex flex-wrap items-end justify-between gap-x-6 gap-y-3', tabs ? 'mb-4' : 'mb-6')}>
          <div className="min-w-0">
            <h1 className="text-[29px] leading-[1.15]">{title}</h1>
            {lead && <div className="mt-1 max-w-[72ch] text-soft">{lead}</div>}
          </div>
          {actions && <div className="no-print flex flex-wrap gap-2">{actions}</div>}
        </header>
        {tabs}
        {children}
      </div>
    );
  };

export interface TabItem { id: string; label: string; href?: string; count?: number; alert?: boolean }
/** Sections of one page, or of one area when the items have addresses. */
export const Tabs: React.FC<{ items: TabItem[]; value: string; onChange?: (id: string) => void; label?: string; className?: string }> = ({ items, value, onChange, label = 'Sections', className }) => (
  <nav aria-label={label} className={cx('no-print scroll-thin -mx-4 mb-5 overflow-x-auto border-b border-line px-4 sm:mx-0 sm:px-0', className)}>
    <ul className="flex gap-1">{items.map(t => {
      const on = t.id === value;
      const look = cx('relative flex items-center gap-1.5 whitespace-nowrap px-3 pb-2.5 pt-1.5 font-medium transition-colors', on ? 'text-accent after:absolute after:inset-x-2 after:-bottom-px after:h-[2.5px] after:rounded-full after:bg-accent' : 'text-soft hover:text-ink');
      const body = <>{t.label}{t.count ? <span className={cx('tabular rounded-full px-1.5 text-[12.5px] font-semibold leading-[18px]', t.alert ? 'bg-critical text-white' : on ? 'bg-tint text-accent-strong' : 'bg-low-tint text-soft')}>{t.count}</span> : null}</>;
      return <li key={t.id}>{t.href ? <a href={t.href} aria-current={on ? 'page' : undefined} className={look}>{body}</a> : <button type="button" aria-pressed={on} onClick={() => onChange?.(t.id)} className={look}>{body}</button>}</li>;
    })}</ul>
  </nav>
);

export const Section: React.FC<{ title: React.ReactNode; note?: React.ReactNode; action?: React.ReactNode; flush?: boolean; className?: string; children: React.ReactNode }> =
  ({ title, note, action, flush, className, children }) => (
    <section className={cx('panel min-w-0', className)}>
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 px-4 pb-2.5 pt-4 sm:px-5">
        <div className="min-w-0"><h2 className="text-[17.5px] leading-snug">{title}</h2>{note && <p className="text-[13.5px] text-soft">{note}</p>}</div>
        {action}
      </div>
      <div className={flush ? '' : 'px-4 pb-4 pt-1 sm:px-5 sm:pb-5'}>{children}</div>
    </section>
  );
export const More: React.FC<{ href: string; children?: React.ReactNode }> = ({ href, children = 'View all' }) => <a href={href} className="no-print shrink-0 text-[14px] font-semibold text-accent hover:underline">{children}</a>;

/** Headline figures in one strip. A figure with an address is a way into the records behind it. */
export interface Figure { label: string; value: React.ReactNode; note?: React.ReactNode; href?: string; tone?: 'critical' | 'high' | 'ok' | 'medium' }
const FIGURE_TONE = { critical: 'text-critical', high: 'text-high', ok: 'text-ok', medium: 'text-medium' };
export const Figures: React.FC<{ items: (Figure | false | null | undefined)[]; className?: string }> = ({ items, className }) => {
  const list = items.filter(Boolean) as Figure[];
  if (!list.length) return null;
  return (
    <ul className={cx('panel grid grid-cols-2 gap-px overflow-hidden sm:grid-cols-[repeat(auto-fit,minmax(158px,1fr))]', className)}>
      {list.map(f => {
        const body = <><span className="block text-[13.5px] text-soft">{f.label}</span><span className={cx('figure mt-0.5 block truncate text-[26px] leading-[1.2]', f.tone && FIGURE_TONE[f.tone])}>{f.value}</span>{f.note && <span className="block truncate text-[13px] text-soft">{f.note}</span>}</>;
        return <li key={f.label} className="min-w-0 shadow-[1px_0_0_var(--color-line),0_1px_0_var(--color-line)]">{f.href ? <a href={f.href} className="block h-full px-4 py-3.5 transition-colors hover:bg-hover sm:px-5">{body}</a> : <div className="h-full px-4 py-3.5 sm:px-5">{body}</div>}</li>;
      })}
    </ul>
  );
};

/* ------------------------------------------------------------------ messages */
export const Notice: React.FC<{ tone?: 'error' | 'warn' | 'info' | 'ok'; children: React.ReactNode; onRetry?: () => void; className?: string }> = ({ tone = 'info', children, onRetry, className }) => {
  const look = { error: 'border-critical/30 bg-critical-tint text-critical', warn: 'border-medium/30 bg-medium-tint text-medium', info: 'border-accent/20 bg-tint text-accent-strong', ok: 'border-ok/25 bg-ok-tint text-ok' }[tone];
  const Icon = { error: AlertTriangle, warn: AlertTriangle, info: Info, ok: CheckCircle2 }[tone];
  return (
    <div role={tone === 'error' ? 'alert' : 'status'} className={cx('flex items-start gap-2.5 rounded-lg border px-3.5 py-2.5 text-[14.5px]', look, className)}>
      <Icon size={17} className="mt-[3px] shrink-0" aria-hidden="true" />
      <div className="min-w-0 flex-1 break-words">{children}</div>
      {onRetry && <button type="button" onClick={onRetry} className="shrink-0 font-semibold underline">Try again</button>}
    </div>
  );
};

/** Says why a list is empty and what to do about it. */
export const Empty: React.FC<{ title: string; icon?: React.ElementType; children?: React.ReactNode; action?: React.ReactNode }> = ({ title, icon: Icon, children, action }) => (
  <div className="px-5 py-12 text-center">
    {Icon && <span className="mx-auto mb-3 grid h-12 w-12 place-items-center rounded-xl bg-tint text-accent"><Icon size={23} strokeWidth={1.7} aria-hidden="true" /></span>}
    <p className="font-head text-[18px] font-semibold">{title}</p>
    {children && <p className="mx-auto mt-1 max-w-[52ch] text-soft">{children}</p>}
    {action && <div className="mt-5 flex flex-wrap justify-center gap-2">{action}</div>}
  </div>
);

let pushToast: ((t: { text: string; tone: 'ok' | 'error' }) => void) | null = null;
/** Confirms a finished action without taking over the page. */
export const toast = (text: string, tone: 'ok' | 'error' = 'ok') => pushToast?.({ text, tone });
export const Toasts: React.FC = () => {
  const [items, setItems] = useState<{ id: number; text: string; tone: 'ok' | 'error' }[]>([]);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let n = 0;
    pushToast = t => { const id = ++n; setItems(x => [...x.slice(-2), { ...t, id }]); setTimeout(() => setItems(x => x.filter(i => i.id !== id)), t.tone === 'error' ? Math.max(8000, t.text.length * 65) : 3800); };
    return () => { pushToast = null; };
  }, []);
  // Shown again for every message so that it lies above any dialog that opened meanwhile.
  useEffect(() => { const el = box.current; if (!el?.showPopover) return; if (el.matches(':popover-open')) el.hidePopover(); if (items.length) el.showPopover(); }, [items]);
  return (
    <div ref={box} popover="manual" aria-live="polite" className="no-print pointer-events-none fixed inset-x-0 top-auto bottom-5 m-0 w-full flex-col items-center gap-2 border-0 bg-transparent px-4 [&:popover-open]:flex">
      {items.map(t => <div key={t.id} className="sheet-in flex max-w-[520px] items-center gap-2.5 rounded-lg bg-plate px-4 py-2.5 text-[14.5px] font-medium text-white shadow-pop">{t.tone === 'ok' ? <CheckCircle2 size={17} className="shrink-0 text-[#5dd39e]" aria-hidden="true" /> : <AlertTriangle size={17} className="shrink-0 text-hivis" aria-hidden="true" />}{t.text}</div>)}
    </div>
  );
};

/* ------------------------------------------------------------------ form pieces */
export const Field: React.FC<{ label: React.ReactNode; hint?: React.ReactNode; error?: string; optional?: boolean; className?: string; children: React.ReactElement<any> }> =
  ({ label, hint, error, optional, className, children }) => {
    const id = useId();
    return (
      <div className={className}>
        <label htmlFor={id} className="mb-1.5 block text-[14px] font-medium">{label}{optional && <span className="font-normal text-soft"> (optional)</span>}</label>
        {React.cloneElement(children, { id, 'aria-invalid': error ? true : undefined, 'aria-describedby': error || hint ? `${id}-d` : undefined, className: cx('field', children.props.className) })}
        {(error || hint) && <p id={`${id}-d`} className={cx('mt-1 text-[13px]', error ? 'text-critical' : 'text-soft')}>{error || hint}</p>}
      </div>
    );
  };

export const Check: React.FC<{ checked: boolean; onChange: (v: boolean) => void; disabled?: boolean; children?: React.ReactNode; label?: string }> = ({ checked, onChange, disabled, children, label }) => (
  <label className={cx('flex items-start gap-2.5', disabled && 'opacity-55')}><input type="checkbox" aria-label={label} checked={checked} disabled={disabled} onChange={e => onChange(e.target.checked)} className="mt-[3px] h-[17px] w-[17px] shrink-0 accent-accent" />{children && <span>{children}</span>}</label>
);

/** One choice out of a few, shown as cards. */
export function Choices<T extends string>({ options, value, onChange, columns = 'sm:grid-cols-2', label }: { options: { id: T; label: string; note?: string; icon?: React.ElementType }[]; value: T | T[]; onChange: (v: T) => void; columns?: string; label: string }) {
  const many = Array.isArray(value);
  return (
    <div role={many ? 'group' : 'radiogroup'} aria-label={label} className={cx('grid gap-2', columns)}>
      {options.map(o => { const on = many ? (value as T[]).includes(o.id) : value === o.id; return (
        <button key={o.id} type="button" role={many ? 'checkbox' : 'radio'} aria-checked={on} onClick={() => onChange(o.id)}
          className={cx('flex items-center gap-3 rounded-lg border px-3.5 py-2.5 text-left transition-colors', on ? 'border-accent bg-tint' : 'border-line-strong bg-panel hover:border-faint')}>
          {o.icon && <o.icon size={19} strokeWidth={1.8} className={on ? 'text-accent' : 'text-soft'} aria-hidden="true" />}
          <span className="min-w-0 flex-1"><span className="block font-medium leading-snug">{o.label}</span>{o.note && <span className="block text-[13.5px] leading-snug text-soft">{o.note}</span>}</span>
          <span aria-hidden="true" className={cx('grid h-[18px] w-[18px] shrink-0 place-items-center border', many ? 'rounded' : 'rounded-full', on ? 'border-accent bg-accent text-white' : 'border-line-strong')}>{on && <Tick size={12} strokeWidth={3.2} />}</span>
        </button>); })}
    </div>
  );
}

/* ------------------------------------------------------------------ labels */
export type Tone = 'neutral' | 'accent' | 'ok' | 'medium' | 'high' | 'critical';
const TONE: Record<Tone, string> = { neutral: 'bg-low-tint text-soft', accent: 'bg-tint text-accent-strong', ok: 'bg-ok-tint text-ok', medium: 'bg-medium-tint text-medium', high: 'bg-high-tint text-high', critical: 'bg-critical-tint text-critical' };
export const Tag: React.FC<{ tone?: Tone; children: React.ReactNode }> = ({ tone = 'neutral', children }) => <span className={cx('inline-flex items-center gap-1 whitespace-nowrap rounded px-2 py-0.5 text-[13px] font-semibold leading-[18px]', TONE[tone])}>{children}</span>;

export const SEVERITY_LABEL: Record<Severity, string> = { critical: 'Critical', high: 'High', medium: 'Medium', low: 'Low' };
export const SEVERITY_COLOR: Record<Severity, string> = { critical: 'var(--color-severity-critical)', high: 'var(--color-severity-high)', medium: 'var(--color-amber)', low: 'var(--color-faint)' };
const SEVERITY_LOOK: Record<Severity, string> = { critical: 'bg-critical text-white', high: 'bg-high-tint text-high', medium: 'bg-medium-tint text-medium', low: 'bg-low-tint text-low' };
export const SeverityTag: React.FC<{ value: Severity }> = ({ value }) => <span className={cx('inline-block rounded px-2 py-0.5 text-[13px] font-semibold leading-[18px]', SEVERITY_LOOK[value])}>{SEVERITY_LABEL[value]}</span>;

export const STATUS_LABEL: Record<Status, string> = {
  needs_review: 'Needs review', needs_inspection: 'Needs site check', confirmed: 'Confirmed', assigned: 'Assigned', resolved: 'Waiting for verification', closed: 'Closed', false_positive: 'False positive',
};
const STATUS_DOT: Record<Status, string> = { needs_review: 'bg-amber', needs_inspection: 'bg-amber', confirmed: 'bg-critical', assigned: 'bg-accent', resolved: 'bg-ok', closed: 'bg-faint', false_positive: 'bg-line-strong' };
export const StatusTag: React.FC<{ value: Status; overdue?: boolean }> = ({ value, overdue }) => (
  <span className="inline-flex items-center gap-1.5 whitespace-nowrap text-[14px]"><span aria-hidden="true" className={cx('h-2 w-2 rounded-full', STATUS_DOT[value])} />{STATUS_LABEL[value]}{overdue && <strong className="font-semibold text-critical">· overdue</strong>}</span>
);

const FACES = ['#2447d8', '#0f766e', '#8b3a9e', '#a8480a', '#31527a', '#9d2449'];
export const Avatar: React.FC<{ name?: string | null; size?: number }> = ({ name, size = 30 }) => {
  const n = name || '?';
  const color = FACES[[...n].reduce((s, c) => s + c.charCodeAt(0), 0) % FACES.length];
  return <span aria-hidden="true" className="inline-grid shrink-0 place-items-center rounded-full font-head font-semibold text-white" style={{ width: size, height: size, background: color, fontSize: size * .42 }}>{n.split(/\s+/).map(w => w[0]).slice(0, 2).join('').toUpperCase()}</span>;
};

/** Work done, with a tick where the calendar says it should be. */
export const Progress: React.FC<{ value: number; planned?: number | null; tone?: 'accent' | 'critical' | 'ok'; label?: string; thin?: boolean }> = ({ value, planned, tone = 'accent', label, thin }) => (
  <span role="progressbar" aria-label={label ?? 'Progress'} aria-valuenow={Math.round(value)} aria-valuemin={0} aria-valuemax={100} className={cx('relative block w-full rounded-full bg-low-tint', thin ? 'h-1.5' : 'h-2')}>
    <span className={cx('grow-x block h-full rounded-full', { accent: 'bg-accent', critical: 'bg-critical', ok: 'bg-ok' }[tone])} style={{ width: `${Math.min(100, Math.max(0, value))}%` }} />
    {planned !== null && planned !== undefined && <span title={`Planned by today: ${planned}%`} className="absolute -top-[3px] h-[calc(100%+6px)] w-[2px] rounded-full bg-ink" style={{ left: `calc(${Math.min(100, planned)}% - 1px)` }} />}
  </span>
);

/* ------------------------------------------------------------------ layers */
const useModal = () => {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { const d = ref.current; const before = document.activeElement as HTMLElement | null; d?.showModal(); return () => { d?.close(); before?.focus?.(); }; }, []);
  return ref;
};
export const Dialog: React.FC<{ title: string; onClose: () => void; children: React.ReactNode; wide?: boolean }> = ({ title, onClose, children, wide }) => {
  const ref = useModal();
  return (
    <dialog ref={ref} aria-label={title} onCancel={e => { e.preventDefault(); onClose(); }}
      className={cx('sheet-in m-auto max-h-[92dvh] w-[calc(100vw-24px)] overflow-y-auto rounded-xl bg-panel p-0 text-ink shadow-pop backdrop:bg-plate/55', wide ? 'max-w-[880px]' : 'max-w-[560px]')}>
      <div className="sticky top-0 z-10 flex items-center justify-between border-b border-line bg-panel px-5 py-3.5">
        <h2 className="text-[20px]">{title}</h2>
        <button type="button" onClick={onClose} aria-label="Close" className="iconbtn -mr-1.5"><X size={19} /></button>
      </div>
      <div className="p-5">{children}</div>
    </dialog>
  );
};
/** A record beside its list: opening and closing it never loses the place in the list. */
export const Drawer: React.FC<{ title: React.ReactNode; label: string; onClose: () => void; footer?: React.ReactNode; wide?: boolean; children: React.ReactNode }> = ({ title, label, onClose, footer, wide, children }) => {
  const ref = useModal();
  return (
    <dialog ref={ref} aria-label={label} onCancel={e => { e.preventDefault(); onClose(); }} onMouseDown={e => { if (e.target === ref.current) onClose(); }}
      className={cx('drawer-in m-0 ml-auto h-dvh max-h-none w-full overflow-hidden bg-panel p-0 text-ink shadow-pop backdrop:bg-plate/45', wide ? 'max-w-[760px]' : 'max-w-[600px]')}>
      <div className="flex h-full flex-col">
        <div className="flex items-start justify-between gap-4 border-b border-line px-5 py-4 sm:px-6"><div className="min-w-0 flex-1">{title}</div><button type="button" onClick={onClose} aria-label="Close" className="iconbtn -mr-2 -mt-0.5 shrink-0"><X size={20} /></button></div>
        <div className="scroll-thin min-h-0 flex-1 overflow-y-auto px-5 py-5 sm:px-6">{children}</div>
        {footer && <div className="flex flex-wrap items-center justify-end gap-2 border-t border-line bg-sunken px-5 py-3 sm:px-6">{footer}</div>}
      </div>
    </dialog>
  );
};

/** Asks once before something that cannot be undone, or collects the reason a step needs. */
export const Confirm: React.FC<{ title: string; children?: React.ReactNode; action: string; danger?: boolean; reason?: { label: string; required?: boolean }; onClose: () => void; onConfirm: (note: string) => Promise<unknown> }> =
  ({ title, children, action, danger, reason, onClose, onConfirm }) => {
    const [note, setNote] = useState(''); const [busy, setBusy] = useState(false); const [error, setError] = useState('');
    const go = async (e: React.FormEvent) => { e.preventDefault(); setBusy(true); setError(''); try { await onConfirm(note); onClose(); } catch (x: any) { setError(x?.message || 'This did not work.'); setBusy(false); } };
    return <Dialog title={title} onClose={onClose}><form onSubmit={go} className="space-y-4">{children && <div className="text-soft">{children}</div>}
      {reason && <Field label={reason.label} optional={!reason.required}><textarea rows={3} required={reason.required} value={note} onChange={e => setNote(e.target.value)} autoFocus /></Field>}
      {error && <Notice tone="error">{error}</Notice>}
      <div className="flex justify-end gap-2"><Button onClick={onClose}>Cancel</Button><Button type="submit" kind={danger ? 'danger' : 'primary'} busy={busy}>{action}</Button></div></form></Dialog>;
  };

export const Menu: React.FC<{ label: string; trigger: React.ReactNode; className?: string; align?: 'left' | 'right'; width?: string; children: (close: () => void) => React.ReactNode }> = ({ label, trigger, className, align = 'right', width = 'w-60', children }) => {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent | KeyboardEvent) => { if (e instanceof KeyboardEvent ? e.key === 'Escape' : !ref.current?.contains(e.target as Node)) setOpen(false); };
    document.addEventListener('mousedown', close); document.addEventListener('keydown', close);
    return () => { document.removeEventListener('mousedown', close); document.removeEventListener('keydown', close); };
  }, [open]);
  return (
    <div ref={ref} className="relative">
      <button type="button" aria-label={label} aria-haspopup="true" aria-expanded={open} onClick={() => setOpen(v => !v)} className={className}>{trigger}</button>
      {open && <div className={cx('sheet-in absolute top-full z-40 mt-1.5 rounded-lg border border-line bg-panel py-1.5 text-ink shadow-pop', width, align === 'right' ? 'right-0' : 'left-0')}>{children(() => setOpen(false))}</div>}
    </div>
  );
};
const isoDay = (d: Date) => d.toLocaleDateString('sv');
const PERIODS: [string, () => [Date, Date]][] = [
  ['Next 7 days', () => { const n = new Date(); return [n, new Date(n.getFullYear(), n.getMonth(), n.getDate() + 7)]; }],
  ['Last 30 days', () => { const n = new Date(); return [new Date(n.getFullYear(), n.getMonth(), n.getDate() - 29), n]; }],
  ['This month', () => { const n = new Date(); return [new Date(n.getFullYear(), n.getMonth(), 1), new Date(n.getFullYear(), n.getMonth() + 1, 0)]; }],
  ['Last month', () => { const n = new Date(); return [new Date(n.getFullYear(), n.getMonth() - 1, 1), new Date(n.getFullYear(), n.getMonth(), 0)]; }],
  ['This year', () => { const n = new Date(); return [new Date(n.getFullYear(), 0, 1), new Date(n.getFullYear(), 11, 31)]; }],
];
/** One button for a period: common ranges, or any two dates. */
export const DateRange: React.FC<{ label: string; from: string; to: string; onChange: (from: string, to: string) => void; future?: boolean }> = ({ label, from, to, onChange, future = true }) => {
  const short = (s: string) => new Date(`${s}T00:00:00`).toLocaleDateString(undefined, { day: 'numeric', month: 'short', ...(s.slice(0, 4) !== String(new Date().getFullYear()) ? { year: 'numeric' } : {}) });
  const on = !!(from || to);
  return <Menu label={`${label}: choose a period`} align="left" width="w-[272px]" className={cx('btn btn-plain btn-sm !font-medium', on && '!border-accent !bg-tint !text-accent-strong')}
    trigger={<><CalendarRange size={15} aria-hidden="true" />{on ? from && to ? `${short(from)} to ${short(to)}` : from ? `From ${short(from)}` : `Until ${short(to)}` : label}<Caret /></>}>
    {close => <>{PERIODS.filter(([t]) => future || t !== 'Next 7 days').map(([t, get]) => { const [a, b] = get().map(isoDay); const me = a === from && b === to; return <button key={t} type="button" aria-pressed={me} onClick={() => { onChange(a, b); close(); }} className={menuItem}><span className="flex-1">{t}</span>{me && <Tick size={16} className="text-accent" aria-hidden="true" />}</button>; })}
      <div className="mt-1.5 grid grid-cols-2 gap-2 border-t border-line px-3.5 pb-2 pt-3"><label className="text-[13px] text-soft">From<input type="date" max={to || undefined} value={from} onChange={e => onChange(e.target.value, to)} className="field mt-1 !px-2" /></label><label className="text-[13px] text-soft">To<input type="date" min={from || undefined} value={to} onChange={e => onChange(from, e.target.value)} className="field mt-1 !px-2" /></label></div>
      {on && <button type="button" onClick={() => { onChange('', ''); close(); }} className={cx(menuItem, 'font-medium text-accent')}>Any date</button>}</>}
  </Menu>;
};
export const menuItem = 'flex w-full items-center gap-2.5 px-3.5 py-2 text-left text-[14.5px] hover:bg-page';
export const Caret = () => <ChevronDown size={15} aria-hidden="true" className="shrink-0 opacity-70" />;

export const Pager: React.FC<{ skip: number; limit: number; total: number; onChange: (skip: number) => void }> = ({ skip, limit, total, onChange }) => total <= limit ? null : (
  <nav aria-label="Pages" className="no-print flex items-center justify-between border-t border-line px-4 py-2.5 text-[14px] text-soft">
    <span className="tabular">{skip + 1} to {Math.min(skip + limit, total)} of {total.toLocaleString()}</span>
    <span className="flex gap-2"><Button small disabled={skip === 0} onClick={() => onChange(Math.max(0, skip - limit))}>Previous</Button><Button small disabled={skip + limit >= total} onClick={() => onChange(skip + limit)}>Next</Button></span>
  </nav>
);
