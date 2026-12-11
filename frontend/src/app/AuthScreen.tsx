import React, { useEffect, useState } from 'react';
import { ArrowRight } from 'lucide-react';
import { useBuilderData } from '../context/BuilderDataContext';
import { authService } from '../services/authService';
import { AUTH_NOTICE_KEY } from '../services/api';
import { href, navigate, useRoute } from '../lib/router';
import { clearCache } from '../lib/data';
import { Button, Field, LinkButton, Loading, Notice } from '../ui/kit';
import { Logo, Pictogram } from '../ui/icons';

/** verify and reset take a code; opened and mailed only say that a link was sent. The server decides which are used. */
type Mode = 'login' | 'signup' | 'verify' | 'forgot' | 'reset' | 'opened' | 'mailed';

const CHECKS: { item: string; label: string; note: string }[] = [
  { item: 'helmet', label: 'Helmets', note: 'Missing helmets are flagged on people the camera can see clearly.' },
  { item: 'vest', label: 'High-visibility vests', note: 'Flagged per person, not per picture.' },
  { item: 'gloves', label: 'Gloves', note: 'Works at close range. Optional per project.' },
  { item: 'goggles', label: 'Eye protection', note: 'Works at close range. Optional per project.' },
];

export const AuthScreen: React.FC = () => {
  const route = useRoute();
  const mode = (['login', 'signup', 'forgot'].includes(route.path[0]) ? route.path[0] : null) as Mode | null;
  return mode ? <AuthForms start={mode} key={mode} /> : <Landing />;
};

const Landing = () => {
  useEffect(() => { document.title = 'SafeSite 360: construction site safety'; }, []);
  return (
    <div className="min-h-dvh bg-panel">
      <header className="border-b border-line">
        <div className="mx-auto flex max-w-[1180px] items-center justify-between px-4 py-3.5 sm:px-7">
          <Logo />
          <nav className="flex gap-2"><a className="btn btn-quiet" href={href('login')}>Sign in</a><a className="btn btn-primary" href={href('signup')}>Create account</a></nav>
        </div>
      </header>
      <main>
        <section className="mx-auto grid max-w-[1180px] gap-10 px-4 py-14 sm:px-7 lg:grid-cols-[1.05fr_1fr] lg:items-center lg:py-20">
          <div>
            <h1 className="max-w-[17ch] text-[40px] leading-[1.08] sm:text-[52px]">Find safety violations on site and see them through to closure</h1>
            <p className="mt-5 max-w-[54ch] text-[18px] text-soft">SafeSite 360 watches your cameras, photos and videos for missing protective equipment and people in restricted zones. Your safety officer reviews each finding, assigns the fix and signs it off.</p>
            <div className="mt-7 flex flex-wrap gap-3"><a className="btn btn-primary min-h-[44px] px-5" href={href('signup')}>Register your first project <ArrowRight size={17} aria-hidden="true" /></a><a className="btn btn-plain min-h-[44px] px-5" href={href('login')}>Sign in</a></div>
          </div>
          <div className="panel p-5 sm:p-6">
            <h2 className="text-[19px]">What the camera checks</h2>
            <ul className="mt-4 space-y-4">{CHECKS.map(c => <li key={c.item} className="flex gap-3.5"><Pictogram name={c.item} size={40} /><div><p className="font-semibold">{c.label}</p><p className="text-[14.5px] text-soft">{c.note}</p></div></li>)}</ul>
            <p className="mt-5 border-t border-line pt-4 text-[14.5px] text-soft">No camera sees everything. A finding is a prompt for a person to look, and harnesses, scaffolds, edges and machinery are reported by your team.</p>
          </div>
        </section>
        <section className="border-t border-line bg-page">
          <div className="mx-auto max-w-[1180px] px-4 py-14 sm:px-7">
            <h2 className="text-[28px]">From finding to sign-off</h2>
            <ol className="mt-7 grid gap-x-8 gap-y-7 sm:grid-cols-2 lg:grid-cols-4">
              {[['Detect or report', 'Several frames must agree before a camera raises a violation. Anyone on the team can also report one with a photo.'],
                ['Review', 'A site engineer or safety officer confirms it, rejects it as a false positive, or asks for a check on site.'],
                ['Assign', 'The responsible person gets the corrective action and a due date. Overdue work is flagged.'],
                ['Verify and close', 'The fix is checked before the record closes. The original image and every step stay on file.']].map(([t, d], i) => (
                <li key={t} className="border-t-2 border-accent pt-3"><h3 className="text-[19px]">{i + 1}. {t}</h3><p className="mt-1 text-soft">{d}</p></li>))}
            </ol>
          </div>
        </section>
      </main>
      <footer className="border-t border-line"><div className="mx-auto max-w-[1180px] px-4 py-6 text-[14px] text-soft sm:px-7">SafeSite 360 by BuildSmart. It supports, and does not replace, the inspections your local regulations require.</div></footer>
    </div>
  );
};

/** The page around every sign-in form. */
const Frame: React.FC<{ title: string; children: React.ReactNode }> = ({ title, children }) => {
  useEffect(() => { document.title = `${title} · SafeSite 360`; }, [title]);
  return (
    <div className="grid min-h-dvh lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
      <aside className="hidden flex-col justify-between bg-accent p-10 text-white lg:flex">
        <a href="#/"><Logo inverse /></a>
        <div><p className="max-w-[20ch] font-head text-[38px] font-semibold leading-[1.12]">Every finding gets a person, a due date and a sign-off.</p><div className="mt-8 flex gap-3">{['helmet', 'vest', 'gloves', 'goggles', 'boots'].map(i => <span key={i} className="rounded-full ring-2 ring-white"><Pictogram name={i} size={48} /></span>)}</div></div>
        <p className="text-[14px] text-white/85">By BuildSmart</p>
      </aside>
      <main className="flex flex-col justify-center bg-panel px-5 py-10 sm:px-10">
        <div className="mx-auto w-full max-w-[400px]">
          <a href="#/" className="mb-9 inline-block lg:hidden"><Logo /></a>
          <h1 className="text-[28px]">{title}</h1>
          {children}
        </div>
      </main>
    </div>
  );
};

const AuthForms: React.FC<{ start: Mode }> = ({ start }) => {
  const { setCurrentUser } = useBuilderData();
  const [mode, setMode] = useState<Mode>(start);
  const [f, setF] = useState({ name: '', email: '', password: '', code: '' });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [info, setInfo] = useState(() => { const n = sessionStorage.getItem(AUTH_NOTICE_KEY) || ''; sessionStorage.removeItem(AUTH_NOTICE_KEY); return n; });
  const [wait, setWait] = useState(0);
  const [valid, setValid] = useState(10);
  const [emailNotice, setEmailNotice] = useState('');
  const [links, setLinks] = useState(false);
  useEffect(() => { void authService.emailStatus().then(s => { setEmailNotice(s.notice); setLinks(s.method === 'link'); }); }, []);
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement>) => setF(v => ({ ...v, [k]: k === 'code' ? e.target.value.replace(/\D/g, '').slice(0, 6) : e.target.value }));

  const counting = wait > 0;
  useEffect(() => {
    if (!counting) return;
    const t = setInterval(() => setWait(w => Math.max(0, w - 1)), 1000);
    return () => clearInterval(t);
  }, [counting]);

  const enter = (user: any) => { navigate('dashboard', undefined, true); setCurrentUser(user); };
  const run = async (fn: () => Promise<void>) => {
    setBusy(true); setError(''); setInfo('');
    try { await fn(); } catch (e: any) {
      setError(e.message);
      if (e.isUnverified && e.byLink) { setError(''); setMode('opened'); setWait(0); setInfo('This address is not confirmed yet. Open the link we sent you and press Continue there, or ask for a new link.'); }
      else if (e.isUnverified) { setMode('signup'); setInfo('This email is not verified yet. Create the account again to get a new code.'); }
    } finally { setBusy(false); }
  };
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if ((mode === 'signup' || mode === 'reset') && f.password.length < 8) { setError('Use at least 8 characters for the password.'); return; }
    void run(async () => {
      const byLink = mode === 'signup' || mode === 'forgot' ? (await authService.emailStatus()).method === 'link' : links;
      if (mode === 'login') enter((await authService.signIn(f.email, f.password)).user);
      if (mode === 'signup' && byLink) { const r = await authService.signupLink(f.email, f.name, f.password); setWait(r.cooldown); setMode('opened'); }
      else if (mode === 'signup') { const r = await authService.sendSignupOtp(f.email, f.name); setWait(r.cooldown); setValid(Math.max(1, Math.floor(r.expires_in / 60))); setF(v => ({ ...v, code: '' })); setMode('verify'); }
      if (mode === 'verify') enter((await authService.verifySignupOtp(f.email, f.code, f.password, f.name)).user);
      if (mode === 'forgot') { const r = await authService.forgotPassword(f.email); setInfo(r.message); setWait(60); setF(v => ({ ...v, code: '', password: '' })); setMode(byLink ? 'mailed' : 'reset'); }
      if (mode === 'reset') enter((await authService.resetPassword(f.email, f.code, f.password)).user);
    });
  };
  const resend = () => run(async () => {
    if (mode === 'opened') { const r = await authService.resendLink(f.email); setWait(r.cooldown); setInfo(r.message); }
    else if (mode === 'verify') { const r = await authService.resendSignupOtp(f.email, f.name); setWait(r.cooldown); setInfo('A new code is on its way. Older codes no longer work.'); }
    else { setInfo((await authService.forgotPassword(f.email)).message); setWait(60); }
  });

  const title = { login: 'Sign in', signup: 'Create your account', verify: 'Check your email', forgot: 'Reset your password', reset: 'Choose a new password', opened: 'Check your email', mailed: 'Check your email' }[mode];
  const codeField = <Field label="6-digit code"><input inputMode="numeric" autoComplete="one-time-code" required pattern="\d{6}" title="6 digits" value={f.code} onChange={set('code')} autoFocus className="text-[22px] tracking-[.35em]" /></Field>;
  return (
    <Frame title={title}>
          {mode === 'verify' && <p className="mt-1 text-soft">We sent a code to <strong className="text-ink">{f.email}</strong>. It is valid for {valid} {valid === 1 ? 'minute' : 'minutes'}. Check the spam folder if it does not arrive.</p>}
          {mode === 'opened' && <p className="mt-1 text-soft">Open the link sent to <strong className="text-ink">{f.email}</strong>, press Continue on the page that opens, and enter the password you chose. Nothing there after a few minutes? Check the spam folder. If you already have an account with this address, no link is sent: sign in or reset your password instead.</p>}
          {mode === 'forgot' && <p className="mt-1 text-soft">Enter your email address and we will send you a {links ? 'link' : 'code'}.</p>}
          <div className="mt-5 space-y-3" aria-live="polite">{emailNotice && !error && (mode === 'signup' || links && mode === 'forgot') && <Notice tone="warn">{emailNotice}</Notice>}{info && <Notice>{info}</Notice>}{error && <Notice tone="error">{error}</Notice>}</div>
          {mode !== 'opened' && mode !== 'mailed' && <form onSubmit={submit} className="mt-4 space-y-4">
            {mode === 'signup' && <Field label="Full name"><input required minLength={2} autoComplete="name" value={f.name} onChange={set('name')} /></Field>}
            {['login', 'signup', 'forgot'].includes(mode) && <Field label="Email"><input type="email" required autoComplete="email" value={f.email} onChange={set('email')} /></Field>}
            {(mode === 'verify' || mode === 'reset') && codeField}
            {['login', 'signup', 'reset'].includes(mode) && <Field label={mode === 'reset' ? 'New password' : 'Password'} hint={mode === 'login' ? undefined : 'At least 8 characters.'}><input type="password" required autoComplete={mode === 'login' ? 'current-password' : 'new-password'} value={f.password} onChange={set('password')} /></Field>}
            <Button type="submit" kind="primary" busy={busy} className="min-h-[44px] w-full">{{ login: 'Sign in', signup: links ? 'Create account' : 'Send verification code', verify: 'Verify and continue', forgot: links ? 'Send reset link' : 'Send reset code', reset: 'Save password and sign in' }[mode]}</Button>
          </form>}
          <div className="mt-5 space-y-2 text-[14.5px]">
            {['verify', 'reset', 'opened', 'mailed'].includes(mode) && <p className="flex items-center justify-between"><button type="button" disabled={wait > 0 || busy} onClick={resend} className="font-medium text-accent hover:underline disabled:text-soft disabled:no-underline">{`Send a new ${mode === 'opened' || mode === 'mailed' ? 'link' : 'code'}${wait > 0 ? ` in ${wait} s` : ''}`}</button><button type="button" onClick={() => { setMode(mode === 'verify' || mode === 'opened' ? 'signup' : 'forgot'); setError(''); }} className="text-accent hover:underline">Change email</button></p>}
            {mode === 'login' && <><p><a href={href('forgot')} className="font-medium text-accent hover:underline">Forgot your password?</a></p><p className="text-soft">New here? <a href={href('signup')} className="font-medium text-accent hover:underline">Create an account</a></p></>}
            {['signup', 'forgot', 'opened', 'mailed'].includes(mode) && <p className="text-soft">{mode === 'mailed' ? 'Remembered it?' : 'Already have an account?'} <a href={href('login')} onClick={() => setMode('login')} className="font-medium text-accent hover:underline">Sign in</a></p>}
            {mode === 'signup' && <p className="text-soft">Invited to a project? Sign up with the email address the invitation was sent to.</p>}
          </div>
    </Frame>
  );
};

/**
 * Where the links in emails lead, with one of two secrets. `mail`: Firebase's own page did its part and its Continue
 * button opened this one, so only the password is needed. `code`: this page does everything. Looking uses up neither.
 */
export const LinkScreen: React.FC = () => {
  const { currentUser, setCurrentUser } = useBuilderData();
  const { query } = useRoute();
  const back = query.get('mail') ?? '';
  const code = back || (query.get('code') ?? '');
  const [link, setLink] = useState<{ kind: 'confirm' | 'reset'; email: string } | null>(null);
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [dead, setDead] = useState('');
  const [error, setError] = useState('');
  const [tries, setTries] = useState(0);
  useEffect(() => {
    let current = true;
    setLink(null); setDead('');
    if (!code) { setDead('This link is incomplete. Copy the whole link from the email, or ask for a new one.'); return; }
    (back ? authService.checkBack(back) : authService.checkLink(code)).then(l => { if (current) setLink(l); }, e => { if (current) setDead(e.message); });
    return () => { current = false; };
  }, [back, code, tries]);
  const confirm = link?.kind === 'confirm';
  const choosing = !confirm && !back;
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (choosing && password.length < 8) { setError('Use at least 8 characters for the password.'); return; }
    setBusy(true); setError('');
    try {
      const { user } = back ? await authService.finishLink(back, password) : confirm ? await authService.confirmLink(code, password) : await authService.resetLink(code, password);
      if (currentUser && currentUser.id !== user.id) clearCache();  // the link may belong to someone other than the person signed in
      navigate('dashboard', undefined, true);
      setCurrentUser(user);
    } catch (e: any) { setError(e.message); setBusy(false); }
  };
  const title = dead ? 'This link does not work' : !link ? 'Checking your link' : confirm ? (back ? 'One last step' : 'Confirm your email') : choosing ? 'Choose a new password' : 'Sign in with your new password';
  return (
    <Frame title={title}>
      {!link && !dead && <div className="mt-5"><Loading label="One moment" /></div>}
      {dead && <><div className="mt-5" aria-live="polite"><Notice tone="error">{dead}</Notice></div>
        <div className="mt-5 flex flex-wrap gap-2"><LinkButton kind="primary" href={href('forgot')}>Reset password</LinkButton><LinkButton href={href('signup')}>Create account</LinkButton><LinkButton href={href('login')}>Sign in</LinkButton></div>
        {code && <p className="mt-5 text-[14.5px]"><button type="button" onClick={() => setTries(t => t + 1)} className="font-medium text-accent hover:underline">Try this link again</button></p>}</>}
      {link && <>
        <p className="mt-1 text-soft">{confirm ? <>Enter the password you chose when you signed up as <strong className="text-ink">{link.email}</strong>. This shows the account is yours.</> : back ? <>Enter the new password you just chose for <strong className="text-ink">{link.email}</strong>. Other devices will be signed out.</> : <>For the account <strong className="text-ink">{link.email}</strong>. Other devices will be signed out.</>}</p>
        <div className="mt-5" aria-live="polite">{error && <Notice tone="error">{error}</Notice>}</div>
        <form onSubmit={submit} className="mt-4 space-y-4">
          <input type="text" autoComplete="username" value={link.email} readOnly hidden />
          <Field label={confirm ? 'Password' : 'New password'} hint={choosing ? 'At least 8 characters.' : undefined}><input type="password" required autoFocus autoComplete={choosing ? 'new-password' : 'current-password'} value={password} onChange={e => setPassword(e.target.value)} /></Field>
          <Button type="submit" kind="primary" busy={busy} className="min-h-[44px] w-full">{confirm ? 'Confirm and continue' : choosing ? 'Save password and sign in' : 'Sign in'}</Button>
        </form>
        <p className="mt-5 text-[14.5px] text-soft">{choosing ? 'Did not ask for this?' : confirm ? 'Forgot it already?' : 'Not the one you chose?'} {!choosing ? <a href={href('forgot')} className="font-medium text-accent hover:underline">Reset your password</a> : 'Close this page. Your password stays as it is.'}</p>
      </>}
    </Frame>
  );
};
