import { useState } from 'react';
import { forgotPassword, resetPassword, signIn } from '../../lib/auth';
import { navigate, useRoute } from '../../lib/router';
import { AUTH_NOTICE_KEY } from '../../services/api';
import { Button, Check, Field, Notice } from '../../ui/kit';
import { AuthFrame, AuthLink, CodeField, PasswordField, useCountdown } from './parts';

const takeNotice = () => { const n = sessionStorage.getItem(AUTH_NOTICE_KEY) || ''; sessionStorage.removeItem(AUTH_NOTICE_KEY); return n; };

export const SignIn = () => {
  const [email, setEmail] = useState(() => new URLSearchParams(window.location.hash.split("?")[1]).get('email') ?? '');
  const [password, setPassword] = useState(''); const [remember, setRemember] = useState(true);
  const [busy, setBusy] = useState(false); const [error, setError] = useState(''); const [unverified, setUnverified] = useState(false);
  const [info] = useState(takeNotice);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError(''); setUnverified(false);
    try { await signIn(email, password, remember); navigate('dashboard', undefined, true); } catch (x: any) { setError(x.message); setUnverified(!!x.unverified); setBusy(false); }
  };
  return (
    <AuthFrame title="Welcome back" lead="Sign in to your projects." top={<p className="text-[14.5px] text-soft">New here? <AuthLink to="signup">Create an account</AuthLink></p>}>
      <div className="mt-5 space-y-3 empty:hidden" aria-live="polite">{info && <Notice>{info}</Notice>}{error && <Notice tone="error">{error}{unverified && <> <AuthLink to="signup">Create the account again</AuthLink> to get a new code.</>}</Notice>}</div>
      <form onSubmit={submit} className="mt-5 space-y-4">
        <Field label="Email"><input type="email" required autoFocus={!email} autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} /></Field>
        <PasswordField value={password} onChange={setPassword} aside={<AuthLink to="forgot">Forgot password?</AuthLink>} />
        <Check checked={remember} onChange={setRemember}>Keep me signed in on this device</Check>
        <Button type="submit" kind="primary" busy={busy} className="!min-h-[44px] w-full">Sign in</Button>
      </form>
    </AuthFrame>);
};

export const Forgot = () => {
  const { query } = useRoute();
  const [step, setStep] = useState<'ask' | 'set'>('ask');
  const [email, setEmail] = useState(query.get('email') ?? ''); const [code, setCode] = useState(''); const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false); const [error, setError] = useState(''); const [info, setInfo] = useState('');
  const [wait, setWait] = useCountdown();
  const ask = async () => { setBusy(true); setError(''); try { setInfo((await forgotPassword(email)).message); setWait(60); setStep('set'); } catch (x: any) { setError(x.message); } finally { setBusy(false); } };
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (step === 'ask') return ask();
    setBusy(true); setError('');
    try { await resetPassword(email, code, password); navigate('dashboard', undefined, true); } catch (x: any) { setError(x.message); setBusy(false); }
  };
  return (
    <AuthFrame title={step === 'ask' ? 'Reset your password' : 'Choose a new password'} lead={step === 'ask' ? 'We email you a code that lets you set a new one.' : <>Enter the code from the email for <strong className="font-semibold text-ink">{email}</strong>.</>} top={<p className="text-[14.5px] text-soft">Remembered it? <AuthLink to="login">Sign in</AuthLink></p>}>
      <div className="mt-5 space-y-3 empty:hidden" aria-live="polite">{info && <Notice>{info}</Notice>}{error && <Notice tone="error">{error}</Notice>}</div>
      <form onSubmit={submit} className="mt-5 space-y-4">
        {step === 'ask' ? <Field label="Email"><input type="email" required autoFocus autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} /></Field>
          : <><CodeField value={code} onChange={setCode} /><PasswordField fresh label="New password" hint="At least 8 characters. Other devices are signed out." value={password} onChange={setPassword} /></>}
        <Button type="submit" kind="primary" busy={busy} className="!min-h-[44px] w-full">{step === 'ask' ? 'Email me a code' : 'Save password and sign in'}</Button>
        {step === 'set' && <p className="flex justify-between text-[14.5px]"><button type="button" disabled={wait > 0 || busy} onClick={ask} className="font-semibold text-accent hover:underline disabled:font-normal disabled:text-soft disabled:no-underline">{wait ? `New code in ${wait} s` : 'Send a new code'}</button><button type="button" onClick={() => { setStep('ask'); setInfo(''); setError(''); setCode(''); }} className="font-semibold text-accent hover:underline">Change email</button></p>}
      </form>
    </AuthFrame>);
};
