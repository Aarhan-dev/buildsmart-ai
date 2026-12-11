import { useEffect, useState } from 'react';
import { ArrowLeft, Building2, Mail } from 'lucide-react';
import { emailStatus, keepOrganisation, resendLink, sendCode, signupLink, verifySignup } from '../../lib/auth';
import { CURRENCIES, DATE_FORMATS, FOCUS, guessCurrency, MODULES, myZone, ORG_KINDS, SIZES, SPECIALISATIONS, zones } from '../../lib/options';
import { navigate } from '../../lib/router';
import { Button, Choices, cx, Field, Notice } from '../../ui/kit';
import { AuthFrame, AuthLink, CodeField, PasswordField, Steps, useCountdown } from './parts';

const ALL = MODULES.map(m => m.id);
const start = () => ({
  full_name: '', email: '', password: '', phone: '', joining: false, name: '', kind: '', size: '', country: '', location: '', title: '', focus: '', modules: ALL, specialisation: '',
  currency: guessCurrency(), time_zone: myZone(), date_format: 'DD MMM YYYY', units: 'metric' as 'metric' | 'imperial',
});
type Form = ReturnType<typeof start>;
const countryOf = () => { try { const r = new Intl.Locale(navigator.language).region; return r ? new Intl.DisplayNames(['en'], { type: 'region' }).of(r) ?? '' : ''; } catch { return ''; } };

export const SignUp = () => {
  const [f, setF] = useState<Form>(() => ({ ...start(), country: countryOf() }));
  const set = (c: Partial<Form>) => setF(x => ({ ...x, ...c }));
  const [at, setAt] = useState(0); const [code, setCode] = useState('');
  const [busy, setBusy] = useState(false); const [error, setError] = useState(''); const [info, setInfo] = useState('');
  const [wait, setWait] = useCountdown(); const [valid, setValid] = useState(10);
  const [notice, setNotice] = useState(''); const [links, setLinks] = useState(false);
  useEffect(() => { void emailStatus().then(s => { setNotice(s.notice); setLinks(s.links); }); }, []);
  const organisation = () => f.joining ? undefined : { name: f.name.trim(), kind: f.kind, size: f.size, country: f.country, location: f.location, specialisation: f.specialisation, contact_email: f.email.trim().toLowerCase(), contact_phone: f.phone, preferences: { currency: f.currency, time_zone: f.time_zone, date_format: f.date_format, units: f.units, modules: f.modules, focus: f.focus } };
  const steps = f.joining ? ['You', 'Organisation', 'Verify email'] : ['You', 'Organisation', 'Your role', 'Needs', 'Preferences', 'Verify email'];
  const step = steps[at];
  const go = (i: number) => { setError(''); setInfo(''); setAt(i); };

  const send = async (again = false) => {
    setBusy(true); setError(''); setInfo('');
    try {
      const byLink = again ? links : (await emailStatus()).links;
      setLinks(byLink);
      if (byLink) {
        const r = again ? await resendLink(f.email) : await signupLink(f.email, f.full_name, f.password, f.phone || undefined);
        keepOrganisation(f.email, organisation());
        setWait(r.cooldown); setAt(steps.length - 1); if (again) setInfo(r.message);
        return;
      }
      const r = await sendCode(f.email, f.full_name, again); setWait(r.cooldown); setValid(Math.max(1, Math.floor(r.expires_in / 60))); setCode(''); setAt(steps.length - 1); if (again) setInfo('A new code is on its way. Older codes no longer work.'); }
    catch (x: any) { setError(x.message); if ([400, 403, 409].includes(x.status) && !again) setAt(0); } finally { setBusy(false); }
  };
  const finish = async () => {
    setBusy(true); setError(''); setInfo('');
    try {
      await verifySignup({ email: f.email, otp: code, password: f.password, full_name: f.full_name.trim(), phone: f.phone || undefined, title: f.title, focus: f.focus,
        organisation: organisation() });
      navigate('dashboard', undefined, true);
    } catch (x: any) { setError(x.message); setBusy(false); }
  };
  const submit = (e: React.FormEvent) => { e.preventDefault(); if (step === 'Verify email') { if (!links) void finish(); } else if (at === steps.length - 2) void send(); else go(at + 1); };
  const lead: Record<string, React.ReactNode> = {
    You: 'Your work email is how teammates and invitations find you.', Organisation: 'Projects, people and records belong to an organisation.', 'Your role': 'Your dashboard puts these figures first. You can change it later.',
    Needs: 'Switched-off areas stay out of the menu. Turn them on at any time in the settings.', Preferences: 'We filled these in from your browser. Please check them.',
    'Verify email': links ? <>Open the link sent to <strong className="font-semibold text-ink">{f.email}</strong>, press Continue on the page that opens, and enter the password you chose. Nothing there after a few minutes? Look in the spam folder. If this address already has an account, no link is sent: sign in or reset your password instead.</> : <>We sent a code to <strong className="font-semibold text-ink">{f.email}</strong>. It is valid for {valid} {valid === 1 ? 'minute' : 'minutes'}. Look in the spam folder if it does not arrive.</>,
  };
  const title: Record<string, string> = { You: 'Create your account', Organisation: 'Where do you work?', 'Your role': 'What is your day about?', Needs: 'What do you want to manage?', Preferences: 'How do you write things?', 'Verify email': 'Check your email' };
  const optional = ['Your role', 'Needs', 'Preferences'].includes(step);
  return (
    <AuthFrame wide title={title[step]} lead={lead[step]} top={<p className="text-[14.5px] text-soft">Have an account? <AuthLink to="login">Sign in</AuthLink></p>}>
      <form onSubmit={submit} key={step} className="page-in mt-6">
        <Steps names={steps} at={at} onGo={go} />
        <div className="mb-4 space-y-3 empty:hidden" aria-live="polite">{notice && !error && step === 'You' && <Notice tone="warn">{notice}</Notice>}{info && <Notice>{info}</Notice>}{error && <Notice tone="error">{error}{/already/i.test(error) && <> <AuthLink to="login">Sign in</AuthLink> or <AuthLink to="forgot">reset your password</AuthLink>.</>}</Notice>}</div>
        <div className="space-y-4">
          {step === 'You' && <>
            <Field label="Full name"><input required minLength={2} autoFocus autoComplete="name" value={f.full_name} onChange={e => set({ full_name: e.target.value })} /></Field>
            <div className="grid gap-4 sm:grid-cols-2"><Field label="Work email"><input type="email" required autoComplete="email" value={f.email} onChange={e => set({ email: e.target.value })} /></Field><Field label="Phone" optional><input type="tel" autoComplete="tel" value={f.phone} onChange={e => set({ phone: e.target.value })} /></Field></div>
            <PasswordField fresh hint="At least 8 characters. A short sentence works well." value={f.password} onChange={password => set({ password })} /></>}
          {step === 'Organisation' && <>
            <Choices label="Organisation" value={f.joining ? 'join' : 'new'} onChange={v => set({ joining: v === 'join' })} options={[{ id: 'new', label: 'Set up my organisation', note: 'You become its owner', icon: Building2 }, { id: 'join', label: 'Join one later', note: 'A colleague will invite me', icon: Mail }]} />
            {f.joining ? <p className="text-soft">After signing in you will see invitations sent to {f.email}. We never add anyone to an organisation just because the email address looks similar.</p> : <>
              <Field label="Organisation name"><input required minLength={2} maxLength={200} autoFocus autoComplete="organization" value={f.name} onChange={e => set({ name: e.target.value })} /></Field>
              <div className="grid gap-4 sm:grid-cols-2"><Field label="Type" optional><select value={f.kind} onChange={e => set({ kind: e.target.value })}><option value="">Choose</option>{ORG_KINDS.map(k => <option key={k}>{k}</option>)}</select></Field><Field label="People" optional><select value={f.size} onChange={e => set({ size: e.target.value })}><option value="">Choose</option>{SIZES.map(k => <option key={k}>{k}</option>)}</select></Field>
                <Field label="Country" optional><input autoComplete="country-name" value={f.country} onChange={e => set({ country: e.target.value })} /></Field><Field label="City" optional><input autoComplete="address-level2" value={f.location} onChange={e => set({ location: e.target.value })} /></Field></div></>}</>}
          {step === 'Your role' && <>
            <Choices label="Focus" value={f.focus} onChange={focus => set({ focus })} options={FOCUS} />
            <Field label="Job title" optional><input maxLength={120} autoComplete="organization-title" value={f.title} onChange={e => set({ title: e.target.value })} /></Field></>}
          {step === 'Needs' && <>
            <Choices label="Areas" value={f.modules} onChange={m => m !== 'projects' && set({ modules: f.modules.includes(m) ? f.modules.filter(x => x !== m) : [...f.modules, m] })} options={MODULES} />
            <Field label="What do you mostly build?" optional><select value={f.specialisation} onChange={e => set({ specialisation: e.target.value })}><option value="">Choose</option>{SPECIALISATIONS.map(k => <option key={k}>{k}</option>)}</select></Field></>}
          {step === 'Preferences' && <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Currency"><select value={f.currency} onChange={e => set({ currency: e.target.value })}>{CURRENCIES.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></Field><Field label="Time zone"><select value={f.time_zone} onChange={e => set({ time_zone: e.target.value })}>{[...new Set([f.time_zone, ...zones()])].map(z => <option key={z}>{z}</option>)}</select></Field>
            <Field label="Dates"><select value={f.date_format} onChange={e => set({ date_format: e.target.value })}>{DATE_FORMATS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></Field><Field label="Units"><select value={f.units} onChange={e => set({ units: e.target.value as Form['units'] })}><option value="metric">Metric (m, m²)</option><option value="imperial">Imperial (ft, sq ft)</option></select></Field></div>}
          {step === 'Verify email' && <>{!links && <CodeField value={code} onChange={setCode} />}<p className="flex justify-between text-[14.5px]"><button type="button" disabled={wait > 0 || busy} onClick={() => send(true)} className="font-semibold text-accent hover:underline disabled:font-normal disabled:text-soft disabled:no-underline">{wait ? `New ${links ? 'link' : 'code'} in ${wait} s` : `Send a new ${links ? 'link' : 'code'}`}</button><button type="button" onClick={() => go(0)} className="font-semibold text-accent hover:underline">Change email</button></p></>}
        </div>
        <div className="mt-7 flex items-center gap-3">
          {at > 0 && <Button kind="plain" onClick={() => go(at - 1)} className="!min-h-[44px]"><ArrowLeft size={17} aria-hidden="true" />Back</Button>}
          {!(links && step === 'Verify email') && <Button type="submit" kind="primary" busy={busy} className={cx('!min-h-[44px] flex-1')}>{step === 'Verify email' ? 'Verify and open SafeSite 360' : at === steps.length - 2 ? (links ? 'Create account' : 'Email me a code') : 'Continue'}</Button>}
          {optional && at < steps.length - 2 && <Button kind="quiet" onClick={() => go(at + 1)}>Skip</Button>}
        </div>
      </form>
    </AuthFrame>);
};
