import React, { useEffect, useId, useRef } from 'react';
import { AlertTriangle, ChevronLeft, X } from 'lucide-react';
import type { Severity, Status } from '../lib/types';

export const cx = (...c: (string | number | false | null | undefined)[]) => c.filter(Boolean).join(' ');

type BtnProps = React.ButtonHTMLAttributes<HTMLButtonElement> & { kind?: 'primary' | 'plain' | 'quiet' | 'danger'; small?: boolean; busy?: boolean };
export const Button: React.FC<BtnProps> = ({ kind = 'plain', small, busy, children, className, disabled, type = 'button', ...rest }) => (
  <button type={type} disabled={disabled || busy} aria-busy={busy || undefined} className={cx('btn', `btn-${kind}`, small && 'btn-sm', className)} {...rest}>
    {busy && <Spinner />}{children}
  </button>
);
export const LinkButton: React.FC<{ href: string; kind?: BtnProps['kind']; small?: boolean; className?: string; children: React.ReactNode }> =
  ({ kind = 'plain', small, className, ...rest }) => <a className={cx('btn', `btn-${kind}`, small && 'btn-sm', className)} {...rest} />;

export const Spinner = () => <span aria-hidden="true" className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-current border-r-transparent" />;
export const Loading: React.FC<{ label?: string }> = ({ label = 'Loading' }) => (
  <div role="status" className="flex items-center gap-2.5 px-1 py-10 text-soft"><Spinner /> {label}</div>
);

export const Page: React.FC<{ title: string; lead?: React.ReactNode; actions?: React.ReactNode; back?: { href: string; label: string }; wide?: boolean; children: React.ReactNode }> =
  ({ title, lead, actions, back, wide, children }) => {
    useEffect(() => { document.title = `${title} · SafeSite 360`; }, [title]);
    return (
      <div className={cx('mx-auto px-4 pb-16 pt-5 sm:px-7 sm:pt-7', wide ? 'max-w-[1440px]' : 'max-w-[1180px]')}>
        {back && <a href={back.href} className="-ml-1 mb-2 inline-flex items-center gap-1 text-[14px] font-medium text-accent hover:underline"><ChevronLeft size={16} aria-hidden="true" />{back.label}</a>}
        <header className="mb-6 flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
          <div className="min-w-0">
            <h1 className="text-[26px] leading-tight">{title}</h1>
            {lead && <div className="mt-1 max-w-[68ch] text-soft">{lead}</div>}
          </div>
          {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
        </header>
        {children}
      </div>
    );
  };

export const Section: React.FC<{ title: string; note?: React.ReactNode; action?: React.ReactNode; flush?: boolean; className?: string; children: React.ReactNode }> =
  ({ title, note, action, flush, className, children }) => (
    <section className={cx('panel', className)}>
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 px-4 pb-2 pt-3.5 sm:px-5">
        <div><h2 className="text-[17px] leading-snug">{title}</h2>{note && <p className="text-[13.5px] text-soft">{note}</p>}</div>
        {action}
      </div>
      <div className={flush ? '' : 'px-4 pb-4 pt-1 sm:px-5 sm:pb-5'}>{children}</div>
    </section>
  );

export const Notice: React.FC<{ tone?: 'error' | 'warn' | 'info' | 'ok'; children: React.ReactNode; onRetry?: () => void; className?: string }> = ({ tone = 'info', children, onRetry, className }) => {
  const look = { error: 'border-critical/40 bg-critical-tint text-critical', warn: 'border-medium/40 bg-medium-tint text-medium', info: 'border-accent/25 bg-tint text-accent-strong', ok: 'border-ok/35 bg-ok-tint text-ok' }[tone];
  return (
    <div role={tone === 'error' ? 'alert' : 'status'} className={cx('flex items-start gap-2.5 rounded border px-3.5 py-2.5 text-[14.5px]', look, className)}>
      {(tone === 'error' || tone === 'warn') && <AlertTriangle size={17} className="mt-0.5 shrink-0" aria-hidden="true" />}
      <div className="min-w-0 flex-1">{children}</div>
      {onRetry && <button type="button" onClick={onRetry} className="shrink-0 font-semibold underline">Try again</button>}
    </div>
  );
};

/** Says why a list is empty and what to do about it. */
export const Empty: React.FC<{ title: string; children?: React.ReactNode; action?: React.ReactNode }> = ({ title, children, action }) => (
  <div className="px-5 py-10 text-center">
    <p className="font-semibold">{title}</p>
    {children && <p className="mx-auto mt-1 max-w-[52ch] text-soft">{children}</p>}
    {action && <div className="mt-4 flex justify-center gap-2">{action}</div>}
  </div>
);

export const Field: React.FC<{ label: string; hint?: React.ReactNode; error?: string; optional?: boolean; className?: string; children: React.ReactElement<any> }> =
  ({ label, hint, error, optional, className, children }) => {
    const id = useId();
    return (
      <div className={className}>
        <label htmlFor={id} className="mb-1 block text-[14px] font-medium">{label}{optional && <span className="font-normal text-soft"> (optional)</span>}</label>
        {React.cloneElement(children, { id, 'aria-invalid': error ? true : undefined, 'aria-describedby': error || hint ? `${id}-d` : undefined, className: cx('field', children.props.className) })}
        {(error || hint) && <p id={`${id}-d`} className={cx('mt-1 text-[13px]', error ? 'text-critical' : 'text-soft')}>{error || hint}</p>}
      </div>
    );
  };

export const Check: React.FC<{ checked: boolean; onChange: (v: boolean) => void; disabled?: boolean; children: React.ReactNode }> = ({ checked, onChange, disabled, children }) => (
  <label className="flex items-start gap-2.5"><input type="checkbox" checked={checked} disabled={disabled} onChange={e => onChange(e.target.checked)} className="mt-[3px] h-[17px] w-[17px] accent-accent" /><span>{children}</span></label>
);

export const SEVERITY_LABEL: Record<Severity, string> = { critical: 'Critical', high: 'High', medium: 'Medium', low: 'Low' };
export const SEVERITY_COLOR: Record<Severity, string> = { critical: 'var(--color-critical)', high: 'var(--color-high)', medium: '#c99000', low: '#7b8894' };
const SEVERITY_LOOK: Record<Severity, string> = { critical: 'bg-critical text-white', high: 'bg-high-tint text-high', medium: 'bg-medium-tint text-medium', low: 'bg-low-tint text-low' };
export const SeverityTag: React.FC<{ value: Severity }> = ({ value }) => <span className={cx('inline-block rounded-sm px-1.5 py-px text-[13px] font-semibold', SEVERITY_LOOK[value])}>{SEVERITY_LABEL[value]}</span>;

export const STATUS_LABEL: Record<Status, string> = {
  needs_review: 'Needs review', needs_inspection: 'Needs site check', confirmed: 'Confirmed', assigned: 'Assigned', resolved: 'Waiting for verification', closed: 'Closed', false_positive: 'False positive',
};
const STATUS_DOT: Record<Status, string> = { needs_review: 'bg-medium', needs_inspection: 'bg-medium', confirmed: 'bg-critical', assigned: 'bg-accent', resolved: 'bg-ok', closed: 'bg-low', false_positive: 'bg-line-strong' };
export const StatusTag: React.FC<{ value: Status; overdue?: boolean }> = ({ value, overdue }) => (
  <span className="inline-flex items-center gap-1.5 whitespace-nowrap text-[14px]"><span aria-hidden="true" className={cx('h-2 w-2 rounded-full', STATUS_DOT[value])} />{STATUS_LABEL[value]}{overdue && <strong className="font-semibold text-critical">· overdue</strong>}</span>
);

export const Dialog: React.FC<{ title: string; onClose: () => void; children: React.ReactNode; wide?: boolean }> = ({ title, onClose, children, wide }) => {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { const d = ref.current; d?.showModal(); return () => d?.close(); }, []);
  return (
    <dialog ref={ref} aria-label={title} onCancel={e => { e.preventDefault(); onClose(); }}
      className={cx('sheet-in m-auto max-h-[92dvh] w-[calc(100vw-24px)] overflow-y-auto rounded-md bg-panel p-0 text-ink shadow-2xl backdrop:bg-ink/50', wide ? 'max-w-[860px]' : 'max-w-[560px]')}>
      <div className="sticky top-0 z-10 flex items-center justify-between border-b border-line bg-panel px-5 py-3">
        <h2 className="text-[19px]">{title}</h2>
        <button type="button" onClick={onClose} aria-label="Close" className="rounded p-1.5 text-soft hover:bg-page hover:text-ink"><X size={19} /></button>
      </div>
      <div className="p-5">{children}</div>
    </dialog>
  );
};

export const Pager: React.FC<{ skip: number; limit: number; total: number; onChange: (skip: number) => void }> = ({ skip, limit, total, onChange }) => total <= limit ? null : (
  <nav aria-label="Pages" className="flex items-center justify-between border-t border-line px-4 py-2.5 text-[14px] text-soft">
    <span className="tabular">{skip + 1} to {Math.min(skip + limit, total)} of {total}</span>
    <span className="flex gap-2"><Button small disabled={skip === 0} onClick={() => onChange(Math.max(0, skip - limit))}>Previous</Button><Button small disabled={skip + limit >= total} onClick={() => onChange(skip + limit)}>Next</Button></span>
  </nav>
);
