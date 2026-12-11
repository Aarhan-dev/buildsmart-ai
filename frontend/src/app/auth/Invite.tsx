import { useState } from 'react';
import { joinByInvite, signIn } from '../../lib/auth';
import { explain, invalidate, send, useApi } from '../../lib/data';
import { day } from '../../lib/format';
import { navigate } from '../../lib/router';
import { endSession, setOrg, useUser } from '../../lib/session';
import { Button, Field, Loading, Notice } from '../../ui/kit';
import { AuthFrame, AuthLink, PasswordField } from './parts';

interface Info { email: string; organisation: string; invited_by: string; role_label: string; title: string; projects: string[]; expires_at: string; has_account: boolean }
/** The page an emailed invitation opens. The link works once and only for the address it was sent to. */
export const InvitePage = ({ token }: { token: string }) => {
  const user = useUser();
  const { data: i, error: bad, reload, status } = useApi<Info>(`/org-invites/${encodeURIComponent(token)}`);
  const [name, setName] = useState(''); const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false); const [error, setError] = useState('');
  const same = !!user && !!i && user.email.toLowerCase() === i.email.toLowerCase();
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError('');
    try {
      if (i!.has_account || same) {
        if (!same) await signIn(i!.email, password, true);
        const r = await send<{ org_id: number }>('post', `/org-invites/${encodeURIComponent(token)}/accept`); setOrg(r.org_id);
      } else await joinByInvite({ token, full_name: name, password });
      invalidate('/orgs', '/projects', '/my-invites'); navigate('dashboard', undefined, true); window.location.reload();
    } catch (x: any) { setError(x.response ? explain(x) : x.message); setBusy(false); }
  };
  if (!i) return <AuthFrame title={bad ? 'This invitation cannot be used' : 'Opening your invitation'}>{bad ? <div className="mt-5 space-y-4"><Notice tone="error" onRetry={status ? undefined : reload}>{bad}</Notice><p className="text-soft">Invitations expire and work only once. Ask the person who invited you to send a new one, or <AuthLink to="login">sign in</AuthLink> if you already joined.</p></div> : <Loading rows={3} />}</AuthFrame>;
  return (
    <AuthFrame title={`Join ${i.organisation}`} lead={<>{i.invited_by} invited {i.email} as <strong className="font-semibold text-ink">{i.title ? `${i.title} (${i.role_label})` : i.role_label}</strong>.</>}>
      {i.projects.length > 0 && <div className="mt-5 rounded-lg border border-line bg-sunken px-4 py-3"><p className="text-[13.5px] text-soft">Your projects</p><p className="font-medium">{i.projects.join(', ')}</p></div>}
      {user && !same ? <div className="mt-5 space-y-4"><Notice tone="warn">You are signed in as {user.email}. This invitation is for {i.email}.</Notice><Button kind="primary" onClick={endSession}>Sign out and continue</Button></div> : (
        <form onSubmit={submit} className="mt-5 space-y-4">
          {error && <Notice tone="error">{error}</Notice>}
          {!same && !i.has_account && <Field label="Full name"><input required minLength={2} autoFocus autoComplete="name" value={name} onChange={e => setName(e.target.value)} /></Field>}
          {!same && <><input type="email" autoComplete="username" value={i.email} readOnly hidden /><PasswordField fresh={!i.has_account} label={i.has_account ? 'Your SafeSite 360 password' : 'Choose a password'} hint={i.has_account ? undefined : 'At least 8 characters.'} value={password} onChange={setPassword} /></>}
          <Button type="submit" kind="primary" busy={busy} className="!min-h-[44px] w-full">{same ? 'Accept invitation' : i.has_account ? 'Sign in and join' : 'Create account and join'}</Button>
          <p className="text-[14px] text-soft">Valid until {day(i.expires_at)}.</p>
        </form>)}
    </AuthFrame>);
};
