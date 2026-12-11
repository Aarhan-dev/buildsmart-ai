import React, { useState } from 'react';
import { UserPlus } from 'lucide-react';
import { useOrg, useOrgUrl } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { explain, invalidate, send, useApi } from '../lib/data';
import { copyInvitation } from '../lib/invitation';
import { day } from '../lib/format';
import { navigate } from '../lib/router';
import type { Invite, Member, ProjectFull } from '../lib/types';
import { useUser } from '../lib/session';
import { Avatar, Button, Check, Choices, Confirm, Dialog, Field, Loading, Notice, Section, toast } from '../ui/kit';

const refresh = () => invalidate('/projects', '/orgs/', '/invites');

/** Who works on one project, as what, and where. */
export const ProjectTeam: React.FC<{ p: ProjectFull }> = ({ p }) => {
  const user = useUser(); const { data, error, reload } = useApi<{ members: Member[]; invites: Invite[] }>(`/projects/${p.id}/members`);
  const [dialog, setDialog] = useState<'add' | Member | null>(null); const [leave, setLeave] = useState(false);
  const manage = p.capabilities.includes('members.manage'); const self = data?.members.find(m => m.user_id === user?.id);
  const withdraw = async (i: Invite) => { try { await send('delete', `/projects/${p.id}/invites/${i.id}`); refresh(); toast('Invitation withdrawn.'); } catch (e) { toast(explain(e), 'error'); } };
  if (!data) return error ? <Notice tone="error" onRetry={reload}>{error}</Notice> : <Loading />;
  return <div className="space-y-4">
    <Section flush title="People on this project" action={manage && <Button kind="primary" small onClick={() => setDialog('add')}><UserPlus size={15} aria-hidden="true" />Add a person</Button>}>
      <ul>{data.members.map(m => { const editable = manage && !m.from_org && m.role !== 'owner' && m.user_id !== user?.id && (m.role !== 'admin' || p.role === 'owner'); return (
        <li key={m.user_id} className="flex flex-wrap items-center gap-x-4 gap-y-1 border-t border-line px-4 py-3 sm:px-5"><Avatar name={m.name} size={38} /><div className="min-w-0 flex-1 basis-44"><p className="font-semibold">{m.name}{m.user_id === user?.id && <span className="font-normal text-soft"> (you)</span>}</p>{m.email && <p className="truncate text-[14px] text-soft">{m.email}</p>}</div>
          <p className="min-w-[180px]">{m.role_label}<span className="block text-[13.5px] text-soft">{m.from_org ? 'Role covers every project' : m.work_zones.join(', ') || `Since ${day(m.since)}`}</span></p><span className="w-[76px] text-right">{editable && <Button small onClick={() => setDialog(m)}>Change</Button>}</span></li>); })}</ul>
    </Section>
    {data.invites.length > 0 && <Section flush title="Open invitations"><ul>{data.invites.map(i => <li key={i.id} className="flex flex-wrap items-center justify-between gap-3 border-t border-line px-5 py-3"><div><p className="font-medium">{i.email}</p><p className="text-[14px] text-soft">{i.role_label}, {i.status === 'pending' ? `valid until ${day(i.expires_at)}` : i.status}{!i.email_sent && i.status === 'pending' && '. No email could be sent: copy the invitation and send it yourself.'}</p></div><span className="flex gap-2">{i.status === 'pending' && <Button small onClick={() => copyInvitation(p.name, i)}>Copy invitation</Button>}<Button small onClick={() => withdraw(i)}>Withdraw</Button></span></li>)}</ul></Section>}
    {self && !self.from_org && self.role !== 'owner' && <Button kind="quiet" className="!text-critical hover:!bg-critical-tint" onClick={() => setLeave(true)}>Leave this project</Button>}
    {leave && <Confirm danger title={`Leave ${p.name}?`} action="Leave project" onClose={() => setLeave(false)} onConfirm={async () => { try { await send('delete', `/projects/${p.id}/members/${user!.id}`); } catch (e) { throw new Error(explain(e)); } refresh(); navigate('projects'); }}>Someone who manages the team has to add you again before you can come back.</Confirm>}
    {dialog && <MemberDialog p={p} member={dialog === 'add' ? null : dialog} taken={data.members.map(m => m.user_id)} onClose={() => setDialog(null)} />}
  </div>;
};

const MemberDialog: React.FC<{ p: ProjectFull; member: Member | null; taken: number[]; onClose: () => void }> = ({ p, member, taken, onClose }) => {
  const url = useOrgUrl(); const { canAny } = useOrg(); const { meta } = useSafety();
  const roles = (useApi<{ id: string; label: string; about: string; everywhere: boolean }[]>(url('roles')).data ?? []).filter(r => r.id !== 'owner' && (r.id !== 'admin' || p.role === 'owner'));
  const people = useApi<{ people: { user_id: number; name: string; role: string; role_label: string; status: string }[] }>(!member && canAny('users.view', 'users.manage') ? url('people') : null).data?.people.filter(x => x.status === 'active' && !taken.includes(x.user_id));
  const [how, setHow] = useState<'org' | 'email'>('org'); const [who, setWho] = useState(''); const [email, setEmail] = useState('');
  const [role, setRole] = useState(member?.role ?? 'site_engineer'); const [zones, setZones] = useState<string[]>(member?.work_zones ?? []);
  const [busy, setBusy] = useState(false); const [error, setError] = useState(''); const [removing, setRemoving] = useState(false);
  const mode = member ? 'edit' : how === 'org' && people?.length ? 'org' : 'email';
  const save = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError('');
    try {
      if (mode === 'edit') { await send('patch', `/projects/${p.id}/members/${member!.user_id}`, { role, work_zones: zones }); toast('Access changed.'); }
      else if (mode === 'org') { await send('post', `/projects/${p.id}/members`, { user_id: Number(who), role, work_zones: zones }); toast('Added to the project.'); }
      else { const r = await send<Invite>('post', `/projects/${p.id}/invites`, { email, role, work_zones: zones }); toast(r.email_sent ? `Invitation sent to ${email}.` : `${email} is invited. ${r.email_problem ?? 'No email was sent.'} They can accept in the app once they have an account with this address.`, r.email_sent ? 'ok' : 'error'); }
      refresh(); onClose();
    } catch (x) { setError(explain(x)); setBusy(false); }
  };
  return <Dialog title={member ? `Access for ${member.name}` : 'Add a person'} onClose={onClose}><form className="space-y-4" onSubmit={save}>
    {!member && !!people?.length && <Choices label="Who" value={how} onChange={setHow} options={[{ id: 'org', label: 'Someone in the organisation' }, { id: 'email', label: 'Someone new, by email' }]} />}
    {mode === 'org' && <Field label="Person"><select required value={who} onChange={e => { setWho(e.target.value); const r = people!.find(x => x.user_id === Number(e.target.value))?.role; if (r && roles.some(x => x.id === r)) setRole(r); }}><option value="">Choose a person</option>{people!.map(x => <option key={x.user_id} value={x.user_id}>{x.name} ({x.role_label})</option>)}</select></Field>}
    {mode === 'email' && <Field label="Email address" hint="They join after signing in with this address."><input type="email" required value={email} onChange={e => setEmail(e.target.value)} /></Field>}
    <Field label="Role on this project" hint={roles.find(r => r.id === role)?.about}><select value={role} onChange={e => setRole(e.target.value)}>{(roles.length ? roles : meta?.roles ?? []).map(r => <option key={r.id} value={r.id}>{r.label}</option>)}</select></Field>
    {p.work_zones.length > 0 && <fieldset><legend className="text-[14px] font-medium">Work zones <span className="font-normal text-soft">(optional)</span></legend><div className="mt-1.5 grid gap-1.5 sm:grid-cols-2">{p.work_zones.map(z => <Check key={z} checked={zones.includes(z)} onChange={v => setZones(x => v ? [...x, z] : x.filter(y => y !== z))}>{z}</Check>)}</div></fieldset>}
    {error && <Notice tone="error">{error}</Notice>}
    <div className="flex justify-between gap-2">{member ? <Button kind="quiet" className="!text-critical hover:!bg-critical-tint" onClick={() => setRemoving(true)}>Remove from project</Button> : <span />}<span className="flex gap-2"><Button onClick={onClose}>Cancel</Button><Button type="submit" kind="primary" busy={busy}>{mode === 'edit' ? 'Save' : mode === 'org' ? 'Add to project' : 'Send invitation'}</Button></span></div></form>
    {removing && member && <Confirm danger title={`Remove ${member.name}?`} action="Remove from project" onClose={() => setRemoving(false)} onConfirm={async () => { try { await send('delete', `/projects/${p.id}/members/${member.user_id}`); } catch (e) { throw new Error(explain(e)); } refresh(); toast(`${member.name} was removed.`); onClose(); }}>They lose access to this project at once. Their records stay.</Confirm>}
  </Dialog>;
};
