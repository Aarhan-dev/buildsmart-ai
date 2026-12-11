import { useState } from 'react';
import { useOrg } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { PasswordField } from '../app/auth/parts';
import { explain, send } from '../lib/data';
import { href } from '../lib/router';
import { saveSession, updateUser, useUser } from '../lib/session';
import { Avatar, Button, Field, Notice, Page, Section, toast } from '../ui/kit';
import { ThemeChoice } from '../ui/Theme';

export default function ProfileScreen() {
  const user = useUser(); const { org } = useOrg(); const { projects } = useSafety();
  const [f, setF] = useState({ full_name: user?.full_name ?? '', phone: user?.phone ?? '' }); const [p, setP] = useState({ current: '', next: '' });
  const [problem, setProblem] = useState<Record<string, string>>({}); const [busy, setBusy] = useState('');
  const run = async (k: string, fn: () => Promise<void>, ok: string) => { setBusy(k); setProblem({}); try { await fn(); toast(ok); } catch (e) { setProblem({ [k]: explain(e) }); } finally { setBusy(''); } };
  if (!user) return null;
  return (
    <Page wide={false} title="Profile and security"><div className="space-y-4">
      <div className="panel flex items-center gap-4 p-5"><Avatar name={user.full_name} size={56} /><div className="min-w-0"><p className="truncate font-head text-[21px] font-semibold leading-tight">{user.full_name}</p><p className="truncate text-soft">{[org?.title || org?.role_label, org?.name].filter(Boolean).join(', ')}</p></div></div>
      <Section title="Your details"><form onSubmit={e => { e.preventDefault(); void run('me', async () => { updateUser({ ...user, ...await send('patch', '/auth/me', f) }); }, 'Details saved.'); }}><div className="grid gap-4 sm:grid-cols-2"><Field label="Full name"><input required minLength={2} autoComplete="name" value={f.full_name} onChange={e => setF({ ...f, full_name: e.target.value })} /></Field><Field label="Phone" optional><input type="tel" autoComplete="tel" value={f.phone} onChange={e => setF({ ...f, phone: e.target.value })} /></Field><Field label="Email" hint="Invitations reach you at this address. It cannot be changed here." className="sm:col-span-2"><input value={user.email} readOnly className="!bg-sunken" /></Field></div>{problem.me && <Notice tone="error" className="mt-4">{problem.me}</Notice>}<div className="mt-4 flex justify-end"><Button type="submit" kind="primary" busy={busy === 'me'}>Save details</Button></div></form></Section>
      <Section title="Appearance"><p className="mb-3 text-soft">Kept in this browser. Printed reports are always light.</p><ThemeChoice /></Section>
      <Section title="Password"><form onSubmit={e => { e.preventDefault(); void run('pw', async () => { saveSession(await send('post', '/auth/change-password', { current_password: p.current, new_password: p.next })); setP({ current: '', next: '' }); }, 'Password changed. Other devices are signed out.'); }}><input type="text" autoComplete="username" value={user.email} readOnly hidden /><div className="grid gap-4 sm:grid-cols-2"><PasswordField label="Current password" value={p.current} onChange={current => setP({ ...p, current })} /><PasswordField fresh label="New password" hint="At least 8 characters." value={p.next} onChange={next => setP({ ...p, next })} /></div>{problem.pw && <Notice tone="error" className="mt-4">{problem.pw}</Notice>}<div className="mt-4 flex justify-end"><Button type="submit" kind="primary" busy={busy === 'pw'}>Change password</Button></div></form></Section>
      <Section title="Other devices"><div className="flex flex-wrap items-center justify-between gap-4"><p className="max-w-[46ch] text-soft">Lost a device, or used a shared one? This ends every session except the one you are using.</p><Button busy={busy === 'all'} onClick={() => run('all', async () => { saveSession(await send('post', '/auth/logout-all')); }, 'Every other device is signed out.')}>Sign out other devices</Button></div>{problem.all && <Notice tone="error" className="mt-3">{problem.all}</Notice>}</Section>
      {projects.length > 0 && <Section title="Your projects"><ul className="divide-y divide-line">{projects.map(x => <li key={x.id} className="flex justify-between gap-3 py-2"><a href={href(`projects/${x.id}`)} className="font-medium hover:text-accent hover:underline">{x.name}</a><span className="text-soft">{x.role_label}</span></li>)}</ul></Section>}
    </div></Page>);
}
