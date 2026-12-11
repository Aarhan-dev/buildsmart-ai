import { useEffect, useState } from 'react';
import { emailStatus, forgotPassword, resendLink, resetPassword, signIn } from '../../lib/auth';
import { navigate, useRoute } from '../../lib/router';
import { AUTH_NOTICE_KEY } from '../../services/api';
import { Button, Check, Field, Notice } from '../../ui/kit';
import { AuthFrame, AuthLink, CodeField, PasswordField, useCountdown } from './parts';

const takeNotice = () => { const n = sessionStorage.getItem(AUTH_NOTICE_KEY) || ''; sessionStorage.removeItem(AUTH_NOTICE_KEY); return n; };

export const SignIn = () => {
  const [email, setEmail] = useState(() => new URLSearchParams(window.location.hash.split("?")[1]).get('email') ?? '');
  const [password, setPassword] = useState(''); const [remember, setRemember] = useState(true);
  const [busy, setBusy] = useState(false); const [error, setError] = useState(''); const [unverified, setUnverified] = useState<'' | 'code' | 'link'>('');
  const [info, setInfo] = useState(takeNotice);
  const again = async () => { setBusy(true); setError(''); setUnverified(''); try { setInfo((await resendLink(email)).message); } catch (x: any) { setError(x.message); } finally { setBusy(false); } };
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError(''); setInfo(''); setUnverified('');
    try { await signIn(email, password, remember); navigate('dashboard', undefined, true); } catch (x: any) { setError(x.message); setUnverified(x.byLink ? 'link' : x.unverified ? 'code' : ''); setBusy(false); }
  };
  return (
    <AuthFrame title="Welcome back" lead="Sign in to your projects." top={<p className="text-[14.5px] text-soft">New here? <AuthLink to="signup">Create an account</AuthLink></p>}>
      <div className="mt-5 space-y-3 empty:hidden" aria-live="polite">{info && <Notice>{info}</Notice>}{error && <Notice tone="error">{error}{unverified === 'link' && <> <button type="button" disabled={busy} onClick={again} className="font-semibold text-accent hover:underline">Send a new link</button></>}{unverified === 'code' && <> <AuthLink to="signup">Create the account again</AuthLink> to get a new code.</>}</Notice>}</div>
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
  const [step, setStep] = useState<'ask' | 'set' | 'sent'>('ask'); const [links, setLinks] = useState(false); const [notice, setNotice] = useState('');
  useEffect(() => { void emailStatus().then(s => { setLinks(s.links); setNotice(s.links ? s.notice : ''); }); }, []);
  const [email, setEmail] = useState(query.get('email') ?? ''); const [code, setCode] = useState(''); const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false); const [error, setError] = useState(''); const [info, setInfo] = useState('');
  const [wait, setWait] = useCountdown();
  const ask = async () => { setBusy(true); setError(''); try { const [r, s] = [await forgotPassword(email), await emailStatus()]; setLinks(s.links); setInfo(r.message); setWait(60); setStep(s.links ? 'sent' : 'set'); } catch (x: any) { setError(x.message); } finally { setBusy(false); } };
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (step === 'ask') return ask();
    setBusy(true); setError('');
    try { await resetPassword(email, code, password); navigate('dashboard', undefined, true); } catch (x: any) { setError(x.message); setBusy(false); }
  };
  return (
    <AuthFrame title={step === 'ask' ? 'Reset your password' : step === 'sent' ? 'Check your email' : 'Choose a new password'} lead={step === 'ask' ? `We email you a ${links ? 'link' : 'code'} that lets you set a new one.` : step === 'sent' ? <>Open the link sent to <strong className="font-semibold text-ink">{email}</strong>, choose a new password there, then press Continue.</> : <>Enter the code from the email for <strong className="font-semibold text-ink">{email}</strong>.</>} top={<p className="text-[14.5px] text-soft">Remembered it? <AuthLink to="login">Sign in</AuthLink></p>}>
      <div className="mt-5 space-y-3 empty:hidden" aria-live="polite">{notice && !error && step === 'ask' && <Notice tone="warn">{notice}</Notice>}{info && <Notice>{info}</Notice>}{error && <Notice tone="error">{error}</Notice>}</div>
      <form onSubmit={submit} className="mt-5 space-y-4">
        {step === 'sent' ? null : step === 'ask' ? <Field label="Email"><input type="email" required autoFocus autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} /></Field>
          : <><CodeField value={code} onChange={setCode} /><PasswordField fresh label="New password" hint="At least 8 characters. Other devices are signed out." value={password} onChange={setPassword} /></>}
        {step !== 'sent' && <Button type="submit" kind="primary" busy={busy} className="!min-h-[44px] w-full">{step === 'ask' ? `Email me a ${links ? 'link' : 'code'}` : 'Save password and sign in'}</Button>}
        {step !== 'ask' && <p className="flex justify-between text-[14.5px]"><button type="button" disabled={wait > 0 || busy} onClick={ask} className="font-semibold text-accent hover:underline disabled:font-normal disabled:text-soft disabled:no-underline">{wait ? `New ${links ? 'link' : 'code'} in ${wait} s` : `Send a new ${links ? 'link' : 'code'}`}</button><button type="button" onClick={() => { setStep('ask'); setInfo(''); setError(''); setCode(''); }} className="font-semibold text-accent hover:underline">Change email</button></p>}
      </form>
    </AuthFrame>);
};
