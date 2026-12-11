import { useEffect, useState } from 'react';
import { checkLink, openOrganisation, useLink as finishLink } from '../../lib/auth';
import type { LinkInfo } from '../../lib/auth';
import { clearCache } from '../../lib/data';
import { href, navigate, useRoute } from '../../lib/router';
import { useUser } from '../../lib/session';
import { Button, LinkButton, Loading, Notice } from '../../ui/kit';
import { AuthFrame, AuthLink, PasswordField } from './parts';

/**
 * Where the links in emails lead, with one of two secrets. `mail`: Firebase's own page did its part and its Continue
 * button opened this one, so only the password is needed. `code`: this page does everything. Looking uses up neither.
 */
export const LinkPage = () => {
  const { query } = useRoute(); const user = useUser();
  const back = !!query.get('mail'); const secret = query.get('mail') || query.get('code') || '';
  const [link, setLink] = useState<LinkInfo | null>(null); const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false); const [dead, setDead] = useState(''); const [error, setError] = useState(''); const [tries, setTries] = useState(0);
  useEffect(() => {
    let current = true;
    setLink(null); setDead('');
    if (!secret) { setDead('This link is incomplete. Copy the whole link from the email, or ask for a new one.'); return; }
    checkLink(secret, back).then(l => { if (current) setLink(l); }, e => { if (current) setDead(e.message); });
    return () => { current = false; };
  }, [secret, back, tries]);
  const confirm = link?.kind === 'confirm'; const choosing = !confirm && !back;
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError('');
    try {
      await finishLink(secret, back, link!.kind, password);
      if (user && user.email.toLowerCase() !== link!.email.toLowerCase()) clearCache();  // someone else was signed in here
      if (confirm) await openOrganisation(link!.email);
      navigate('dashboard', undefined, true);
    } catch (x: any) { setError(x.message); setBusy(false); }
  };
  const who = <strong className="font-semibold text-ink">{link?.email}</strong>;
  const title = dead ? 'This link does not work' : !link ? 'Checking your link' : confirm ? (back ? 'One last step' : 'Confirm your email') : choosing ? 'Choose a new password' : 'Sign in with your new password';
  return (
    <AuthFrame title={title} lead={link && (confirm ? <>Enter the password you chose when you signed up as {who}. This shows the account is yours.</> : back ? <>Enter the new password you just chose for {who}. Other devices will be signed out.</> : <>For the account {who}. Other devices will be signed out.</>)}>
      {!link && !dead && <div className="mt-5"><Loading rows={2} /></div>}
      {dead && <div className="mt-5 space-y-5" aria-live="polite"><Notice tone="error">{dead}</Notice>
        <div className="flex flex-wrap gap-2"><LinkButton kind="primary" href={href('forgot')}>Reset password</LinkButton><LinkButton href={href('signup')}>Create account</LinkButton><LinkButton href={href('login')}>Sign in</LinkButton></div>
        {secret && <p className="text-[14.5px]"><button type="button" onClick={() => setTries(t => t + 1)} className="font-semibold text-accent hover:underline">Try this link again</button></p>}</div>}
      {link && <form onSubmit={submit} className="mt-5 space-y-4">
        <div aria-live="polite">{error && <Notice tone="error">{error}</Notice>}</div>
        <input type="email" autoComplete="username" value={link.email} readOnly hidden />
        <PasswordField fresh={choosing} label={confirm ? 'Password' : 'New password'} hint={choosing ? 'At least 8 characters.' : undefined} value={password} onChange={setPassword} />
        <Button type="submit" kind="primary" busy={busy} className="!min-h-[44px] w-full">{confirm ? 'Confirm and continue' : choosing ? 'Save password and sign in' : 'Sign in'}</Button>
        <p className="text-[14.5px] text-soft">{choosing ? 'Did not ask for this? Close this page. Your password stays as it is.' : <>{confirm ? 'Forgot it already?' : 'Not the one you chose?'} <AuthLink to="forgot">Reset your password</AuthLink></>}</p>
      </form>}
    </AuthFrame>);
};
