import { useState } from 'react';
import { useSafety } from '../app/SafetyContext';
import { useBuilderData } from '../context/BuilderDataContext';
import { authService } from '../services/authService';
import { explain, send } from '../lib/data';
import { href } from '../lib/router';
import { Button, Field, Notice, Page, Section } from '../ui/kit';

type Msg = { tone: 'ok' | 'error'; text: string } | null;
export default function ProfileScreen() {
  const { currentUser, setCurrentUser } = useBuilderData();
  const { projects } = useSafety();
  const [f, setF] = useState({ full_name: currentUser?.full_name ?? '', phone: currentUser?.phone ?? '' });
  const [p, setP] = useState({ current: '', next: '' });
  const [msg, setMsg] = useState<Record<string, Msg>>({});
  const [busy, setBusy] = useState('');
  const run = async (k: string, fn: () => Promise<void>, ok: string) => { setBusy(k); setMsg({}); try { await fn(); setMsg({ [k]: { tone: 'ok', text: ok } }); } catch (e) { setMsg({ [k]: { tone: 'error', text: explain(e) } }); } finally { setBusy(''); } };
  const say = (k: string) => msg[k] && <Notice tone={msg[k]!.tone}>{msg[k]!.text}</Notice>;
  return (
    <Page title="Profile and security"><div className="grid max-w-[900px] gap-4 md:grid-cols-2">
      <Section title="Your details"><form className="space-y-4" onSubmit={e => { e.preventDefault(); void run('me', async () => { const u = await send('patch', '/auth/me', f); authService.updateProfile(u); setCurrentUser({ ...currentUser!, ...u }); }, 'Saved.'); }}><Field label="Full name"><input required minLength={2} autoComplete="name" value={f.full_name} onChange={e => setF({ ...f, full_name: e.target.value })} /></Field><Field label="Phone" optional><input type="tel" autoComplete="tel" value={f.phone} onChange={e => setF({ ...f, phone: e.target.value })} /></Field><Field label="Email" hint="Your email address is how invitations reach you. It cannot be changed here."><input value={currentUser?.email ?? ''} readOnly className="!bg-page" /></Field>{say('me')}<Button type="submit" kind="primary" busy={busy === 'me'}>Save</Button></form></Section>
      <Section title="Password"><form className="space-y-4" onSubmit={e => { e.preventDefault(); void run('pw', async () => { authService.storeSession(await send('post', '/auth/change-password', { current_password: p.current, new_password: p.next })); setP({ current: '', next: '' }); }, 'Password changed. Other devices have been signed out.'); }}><input type="text" autoComplete="username" value={currentUser?.email ?? ''} readOnly hidden /><Field label="Current password"><input type="password" required autoComplete="current-password" value={p.current} onChange={e => setP({ ...p, current: e.target.value })} /></Field><Field label="New password" hint="At least 8 characters. Other devices are signed out."><input type="password" required minLength={8} autoComplete="new-password" value={p.next} onChange={e => setP({ ...p, next: e.target.value })} /></Field>{say('pw')}<Button type="submit" kind="primary" busy={busy === 'pw'}>Change password</Button></form>
        <div className="mt-5 space-y-3 border-t border-line pt-4"><p className="text-soft">Lost a device, or used a shared one?</p>{say('all')}<Button busy={busy === 'all'} onClick={() => run('all', async () => { authService.storeSession(await send('post', '/auth/logout-all')); }, 'Every other device has been signed out.')}>Sign out other devices</Button></div></Section>
      <Section title="Your projects" className="md:col-span-2">{projects.length ? <ul className="divide-y divide-line">{projects.map(x => <li key={x.id} className="flex justify-between py-2"><a href={href(`projects/${x.id}`)} className="font-medium text-accent hover:underline">{x.name}</a><span className="text-soft">{x.role_label}</span></li>)}</ul> : <p className="text-soft">You are not a member of any project yet.</p>}</Section>
    </div></Page>);
}
