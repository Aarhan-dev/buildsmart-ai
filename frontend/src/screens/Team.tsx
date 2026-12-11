import { useState } from 'react';
import { useSafety } from '../app/SafetyContext';
import { useBuilderData } from '../context/BuilderDataContext';
import { explain, invalidate, send, useApi } from '../lib/data';
import { day } from '../lib/format';
import type { Invite, Member, SafetyProject } from '../lib/types';
import { Button, Check, Dialog, Field, Loading, Notice, Page, Section } from '../ui/kit';

export const ROLE_HELP: Record<string, string> = {
  admin: 'Everything except archiving the project.', builder: 'Follows progress and reports. Can report violations.', project_manager: 'Edits the project, reviews and assigns violations.', site_engineer: 'Manages cameras, reviews and assigns violations.',
  safety_officer: 'Reviews, assigns and verifies violations. Plans inspections.', site_supervisor: 'Runs monitoring and inspections, resolves what is assigned to them.', contractor: 'Sees only violations assigned to them or in their work zones.', inspector: 'Runs monitoring and carries out inspections.', viewer: 'Can look at everything, change nothing.',
};

export default function TeamScreen() {
  const { project, projects, selectProject } = useSafety();
  if (!project) return <Page title="Team" lead="Teams are managed per project."><div className="flex flex-wrap gap-2">{projects.map(p => <Button key={p.id} onClick={() => selectProject(p.id)}>{p.name}</Button>)}</div></Page>;
  return <Team p={project} key={project.id} />;
}

/** Holds no secret: only someone who has confirmed the invited address can accept. */
const inviteText = (p: SafetyProject, i: Invite) => `You are invited to the project "${p.name}" on SafeSite 360 as ${i.role_label.toLowerCase()}.\n\n`
  + `Open ${window.location.origin}/#/signup and create your account with exactly this address: ${i.email}\nAlready have an account? Sign in, then open Projects to accept.\n\nValid until ${day(i.expires_at)}.`;

const Team: React.FC<{ p: SafetyProject }> = ({ p }) => {
  const { currentUser } = useBuilderData();
  const { data, error, reload } = useApi<{ members: Member[]; invites: Invite[] }>(`/projects/${p.id}/members`);
  const [dialog, setDialog] = useState<'invite' | Member | null>(null);
  const [message, setMessage] = useState<{ tone: 'ok' | 'error' | 'warn'; text: string } | null>(null);
  const manage = p.capabilities.includes('members.manage');
  const me = Number(currentUser?.id);
  const run = async (fn: () => Promise<any>, text: string) => { try { await fn(); invalidate('/projects'); setMessage({ tone: 'ok', text }); } catch (e) { setMessage({ tone: 'error', text: explain(e) }); } };
  return (
    <Page title="Team" lead={p.name} actions={manage && <Button kind="primary" onClick={() => setDialog('invite')}>Invite a person</Button>}>
      {message && <Notice tone={message.tone} className="mb-4">{message.text}</Notice>}{error && <Notice tone="error" onRetry={reload}>{error}</Notice>}
      {!data ? !error && <Loading /> : <div className="space-y-4">
        <ul className="panel">{data.members.map(m => { const editable = manage && m.role !== 'owner' && m.user_id !== me && (m.role !== 'admin' || p.role === 'owner'); return (
          <li key={m.user_id} className="flex flex-wrap items-center justify-between gap-x-6 gap-y-1 border-t border-line px-4 py-3 first:border-t-0 sm:px-5"><div className="min-w-0 flex-1"><p className="font-semibold">{m.name}{m.user_id === me && <span className="font-normal text-soft"> (you)</span>}</p>{m.email && <p className="truncate text-[14px] text-soft">{m.email}</p>}</div><p className="w-full text-[14.5px] sm:w-56">{m.role_label}{m.work_zones.length > 0 && <span className="block text-[14px] text-soft">{m.work_zones.join(', ')}</span>}</p><div className="flex w-20 justify-end">{editable && <Button small onClick={() => setDialog(m)}>Change</Button>}</div></li>); })}</ul>
        {data.invites.length > 0 && <Section flush title="Open invitations"><ul>{data.invites.map(i => <li key={i.id} className="flex flex-wrap items-center justify-between gap-3 border-t border-line px-5 py-3"><div><p className="font-medium">{i.email}</p><p className="text-[14px] text-soft">{i.role_label}, {i.status === 'pending' ? `valid until ${day(i.expires_at)}` : i.status}{!i.email_sent && i.status === 'pending' && '. No email was sent: copy the invitation and send it yourself.'}</p></div><span className="flex gap-2">{i.status === 'pending' && <Button small onClick={() => run(() => navigator.clipboard.writeText(inviteText(p, i)), `Invitation for ${i.email} copied. Paste it into WhatsApp or an email.`)}>Copy invitation</Button>}<Button small onClick={() => run(() => send('delete', `/projects/${p.id}/invites/${i.id}`), 'Invitation withdrawn.')}>Withdraw</Button></span></li>)}</ul></Section>}
        {p.role !== 'owner' && <Button kind="quiet" className="text-critical" onClick={() => { if (window.confirm(`Leave ${p.name}? You will need a new invitation to come back.`)) void run(() => send('delete', `/projects/${p.id}/members/${me}`), 'You left the project.'); }}>Leave this project</Button>}
      </div>}
      {dialog && <MemberDialog p={p} member={dialog === 'invite' ? null : dialog} onClose={(text, tone = 'ok') => { setDialog(null); if (text) setMessage({ tone, text }); }} />}
    </Page>);
};

const MemberDialog: React.FC<{ p: SafetyProject; member: Member | null; onClose: (text?: string, tone?: 'ok' | 'warn') => void }> = ({ p, member, onClose }) => {
  const { meta } = useSafety();
  const [email, setEmail] = useState('');
  const [role, setRole] = useState(member?.role ?? 'site_engineer');
  const [zones, setZones] = useState<string[]>(member?.work_zones ?? []);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [removing, setRemoving] = useState(false);
  const roles = meta?.roles.filter(r => r.id !== 'owner' && (r.id !== 'admin' || p.role === 'owner')) ?? [];
  const act = async (fn: () => Promise<any>, text: (r: any) => [string, ('ok' | 'warn')?]) => { setBusy(true); setError(''); try { const r = await fn(); invalidate('/projects'); onClose(...text(r)); } catch (e) { setError(explain(e)); setBusy(false); } };
  return (
    <Dialog title={member ? `Access for ${member.name}` : 'Invite a person'} onClose={() => onClose()}>
      <form className="space-y-4" onSubmit={e => { e.preventDefault(); void (member ? act(() => send('patch', `/projects/${p.id}/members/${member.user_id}`, { role, work_zones: zones }), () => ['Access changed.']) : act(() => send<Invite>('post', `/projects/${p.id}/invites`, { email, role, work_zones: zones }), (r: Invite) => r.email_sent ? [`Invitation sent to ${email}.`] : [`${email} is invited. ${r.email_problem ?? 'No email was sent.'} Use Copy invitation below and send it yourself.`, 'warn'])); }}>
        {!member && <Field label="Email address" hint="They join after signing in with this address."><input type="email" required value={email} onChange={e => setEmail(e.target.value)} /></Field>}
        <Field label="Role" hint={ROLE_HELP[role]}><select value={role} onChange={e => setRole(e.target.value)}>{roles.map(r => <option key={r.id} value={r.id}>{r.label}</option>)}</select></Field>
        {p.work_zones.length > 0 && <fieldset><legend className="font-medium">Work zones <span className="font-normal text-soft">(optional)</span></legend><div className="mt-1.5 grid gap-1.5 sm:grid-cols-2">{p.work_zones.map(z => <Check key={z} checked={zones.includes(z)} onChange={v => setZones(x => v ? [...x, z] : x.filter(y => y !== z))}>{z}</Check>)}</div></fieldset>}
        {error && <Notice tone="error">{error}</Notice>}
        {removing && member && <Notice tone="warn">Remove {member.name} from this project? <button type="button" className="font-semibold underline" onClick={() => act(() => send('delete', `/projects/${p.id}/members/${member.user_id}`), () => [`${member.name} was removed.`])}>Yes, remove</button></Notice>}
        <div className="flex justify-between">{member ? <Button kind="quiet" className="text-critical" onClick={() => setRemoving(true)}>Remove from project</Button> : <span />}<span className="flex gap-2"><Button onClick={() => onClose()}>Cancel</Button><Button type="submit" kind="primary" busy={busy}>{member ? 'Save' : 'Send invitation'}</Button></span></div>
      </form>
    </Dialog>);
};
