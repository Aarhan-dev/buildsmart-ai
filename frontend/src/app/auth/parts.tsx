import React, { useEffect, useState } from 'react';
import { Check, Eye, EyeOff } from 'lucide-react';
import { href } from '../../lib/router';
import { Elevation } from '../../ui/Elevation';
import { Logo } from '../../ui/icons';
import { cx, Field } from '../../ui/kit';
import { ThemeToggle } from '../../ui/Theme';

/** Drawing on the left, one task on the right. */
export const AuthFrame: React.FC<{ title: string; lead?: React.ReactNode; top?: React.ReactNode; wide?: boolean; children: React.ReactNode }> = ({ title, lead, top, wide, children }) => {
  useEffect(() => { document.title = `${title} · SafeSite 360`; }, [title]);
  return (
    <div className="grid min-h-dvh bg-panel lg:grid-cols-[minmax(0,1.08fr)_minmax(0,1fr)]">
      <aside className="grid-plate relative hidden flex-col justify-between overflow-hidden px-10 py-9 text-white lg:flex xl:px-14">
        <a href="#/" className="w-fit"><Logo inverse /></a>
        <Elevation className="mx-auto my-4 max-h-[66vh] w-full max-w-[680px]" />
        <p className="max-w-[46ch] text-[16px] text-plate-soft"><span className="font-head text-[21px] font-semibold text-white">The whole site on one sheet.</span><br />Plan, people, money and safety, with everyone seeing the part that is theirs.</p>
      </aside>
      <main className="flex min-w-0 flex-col px-5 py-6 sm:px-10">
        <div className="mb-8 flex min-h-[32px] items-center justify-between gap-4"><a href="#/" className="lg:invisible"><Logo /></a><div className="flex items-center gap-2">{top}<ThemeToggle /></div></div>
        <div className={cx('page-in mx-auto my-auto w-full pb-10', wide ? 'max-w-[560px]' : 'max-w-[400px]')}>
          <h1 className="text-[31px] leading-[1.15]">{title}</h1>
          {lead && <div className="mt-1.5 text-soft">{lead}</div>}
          {children}
        </div>
      </main>
    </div>);
};

export const PasswordField: React.FC<{ label?: string; value: string; onChange: (v: string) => void; fresh?: boolean; hint?: string; error?: string; aside?: React.ReactNode }> = ({ label = 'Password', value, onChange, fresh, hint, error, aside }) => {
  const [shown, show] = useState(false);
  return <div className="relative">
    <Field label={label} hint={hint} error={error}><PwInput shown={shown} value={value} onChange={onChange} fresh={fresh} toggle={() => show(v => !v)} /></Field>
    {aside && <span className="absolute right-0 top-0 text-[14px]">{aside}</span>}
  </div>;
};
const PwInput: React.FC<any> = ({ shown, value, onChange, fresh, toggle, className, ...rest }) => (
  <span className="relative block"><input {...rest} type={shown ? 'text' : 'password'} required minLength={fresh ? 8 : undefined} autoComplete={fresh ? 'new-password' : 'current-password'} value={value} onChange={e => onChange(e.target.value)} className={cx(className, '!pr-11')} />
    <button type="button" aria-label={shown ? 'Hide password' : 'Show password'} aria-pressed={shown} onClick={toggle} className="absolute inset-y-0 right-0 grid w-11 place-items-center text-soft hover:text-ink">{shown ? <EyeOff size={18} /> : <Eye size={18} />}</button></span>
);

export const CodeField: React.FC<{ value: string; onChange: (v: string) => void }> = ({ value, onChange }) => (
  <Field label="6-digit code"><input inputMode="numeric" autoComplete="one-time-code" required pattern="\d{6}" title="6 digits" autoFocus value={value} onChange={e => onChange(e.target.value.replace(/\D/g, '').slice(0, 6))} className="figure !h-14 !text-center !text-[27px] tracking-[.42em]" /></Field>
);

/** Seconds until another code may be asked for. */
export const useCountdown = () => {
  const [left, set] = useState(0);
  const on = left > 0;
  useEffect(() => { if (!on) return; const t = setInterval(() => set(x => Math.max(0, x - 1)), 1000); return () => clearInterval(t); }, [on]);
  return [left, set] as const;
};

export const Steps: React.FC<{ names: string[]; at: number; onGo: (i: number) => void }> = ({ names, at, onGo }) => (
  <nav aria-label="Sign-up steps" className="mb-6"><p className="mb-2 text-[13.5px] text-soft lg:hidden">Step {at + 1} of {names.length}: <span className="font-medium text-ink">{names[at]}</span></p>
    <ol className="flex gap-1.5">{names.map((n, i) => <li key={n} className="flex-1"><button type="button" disabled={i >= at} onClick={() => onGo(i)} aria-current={i === at ? 'step' : undefined} aria-label={`${n}${i < at ? ', done' : ''}`} className="group block w-full text-left disabled:cursor-default"><span className={cx('block h-1 rounded-full transition-colors', i <= at ? 'bg-accent' : 'bg-line')} /><span className={cx('mt-1.5 hidden items-center gap-1 text-[13px] lg:flex', i === at ? 'font-semibold text-ink' : 'text-soft group-enabled:group-hover:text-accent')}>{i < at && <Check size={13} strokeWidth={3} className="text-ok" aria-hidden="true" />}{n}</span></button></li>)}</ol></nav>
);
export const AuthLink: React.FC<{ to: string; children: React.ReactNode }> = ({ to, children }) => <a href={href(to)} className="font-semibold text-accent hover:underline">{children}</a>;
