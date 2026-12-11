import React, { useMemo, useState } from 'react';
import { copyInvitation } from '../lib/invitation';
import { Check as Tick, Copy, Minus, Plus, Search, UserPlus } from 'lucide-react';
import { useOrg, useOrgUrl } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { explain, invalidate, send, useApi } from '../lib/data';
import { ago, day, plural } from '../lib/format';
import { href, navigate, useRoute } from '../lib/router';
import { RefField } from '../records/RecordForm';
import { Avatar, Button, Check, Confirm, cx, Dialog, Drawer, Empty, Field, Loading, Notice, Page, Tabs, Tag, toast } from '../ui/kit';

interface Role { id: string; label: string; everywhere: boolean; about: string; permissions: string[]; custom: boolean; people: number }
interface OnProject { project_id: number; name?: string; role: string; role_label?: string }
interface Person { user_id: number; name: string; email: string | null; phone: string | null; role: string; role_label: string; title: string; department: string; status: string; projects: OnProject[]; grants: string[]; revokes: string[]; last_active_at: string | null; joined_at: string; me: boolean; everywhere: boolean }
interface Invite { id: number; email: string; role: string; role_label: string; title: string; projects: OnProject[]; status: string; email_sent: boolean; email_problem: string | null; expires_at: string; created_at: string; link?: string }
interface Catalogue { modules: { id: string; label: string; permissions: { id: string; label: string; sensitive: boolean }[] }[] }
const refresh = () => invalidate('/orgs', '/projects');
const useRoles = () => { const url = useOrgUrl(); return useApi<Role[]>(url('roles')).data ?? []; };
const useCatalogue = () => useApi<Catalogue>('/orgs/permissions').data?.modules ?? [];

/** Which projects someone works on, and as what. */
const ProjectRoles: React.FC<{ value: OnProject[]; onChange: (v: OnProject[]) => void; roles: Role[]; fallback: string }> = ({ value, onChange, roles, fallback }) => {
  const { projects } = useSafety(); const project = roles.filter(r => !['owner', 'admin'].includes(r.id));
  if (!projects.length) return <p className="text-soft">There are no projects yet.</p>;
  const start = project.some(r => r.id === fallback) ? fallback : 'viewer';
  return <ul className="divide-y divide-line rounded-lg border border-line">{projects.map(p => { const on = value.find(x => x.project_id === p.id); const fixed = on?.role === 'owner'; return (
    <li key={p.id} className="flex min-h-[46px] flex-wrap items-center justify-between gap-2 px-3.5 py-1.5"><Check checked={!!on} disabled={fixed} onChange={v => onChange(v ? [...value, { project_id: p.id, role: start }] : value.filter(x => x.project_id !== p.id))}>{p.name}</Check>
      {on && (fixed ? <span className="text-[14px] text-soft">Project owner</span> : <select aria-label={`Role on ${p.name}`} value={on.role} onChange={e => onChange(value.map(x => x.project_id === p.id ? { ...x, role: e.target.value } : x))} className="field !min-h-[34px] !w-auto !py-1">{project.map(r => <option key={r.id} value={r.id}>{r.label}</option>)}</select>)}</li>); })}</ul>;
};

const RoleSelect: React.FC<{ roles: Role[]; value: string; onChange: (v: string) => void } & Record<string, any>> = ({ roles, value, onChange, ...rest }) => {
  const { org } = useOrg(); const shown = roles.filter(r => org?.role === 'owner' || r.id !== 'owner');
  return <select {...rest} value={value} onChange={e => onChange(e.target.value)}><optgroup label="Whole organisation">{shown.filter(r => r.everywhere).map(r => <option key={r.id} value={r.id}>{r.label}</option>)}</optgroup><optgroup label="Assigned projects only">{shown.filter(r => !r.everywhere).map(r => <option key={r.id} value={r.id}>{r.label}</option>)}</optgroup></select>;
};

const InviteDialog: React.FC<{ onClose: () => void }> = ({ onClose }) => {
  const url = useOrgUrl(); const roles = useRoles(); const { project } = useSafety();
  const [f, setF] = useState({ email: '', role: 'site_engineer', title: '', department: '', projects: project ? [{ project_id: project.id, role: 'site_engineer' }] as OnProject[] : [], link: null as number | null });
  const [busy, setBusy] = useState(false); const [error, setError] = useState('');
  const set = (c: Partial<typeof f>) => setF(x => ({ ...x, ...c }));
  const role = roles.find(r => r.id === f.role);
  const tie = ({ contractor: ['contractors', 'contractor_id', 'Their company'], employee: ['employees', 'employee_id', 'Their employee record'], customer: ['customers', 'customer_id', 'Their customer record'] } as Record<string, [string, string, string]>)[f.role];
  const save = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError('');
    try {
      const r = await send<Invite>('post', url('invites')!, { email: f.email, role: f.role, title: f.title, department: f.department, projects: role?.everywhere ? [] : f.projects.map(p => ({ project_id: p.project_id, role: p.role })), ...(tie && f.link ? { [tie[1]]: f.link } : {}) });
      refresh(); onClose(); toast(r.email_sent ? `Invitation sent to ${r.email}.` : `${r.email} is invited. ${r.email_problem ?? 'No email was sent.'} They can accept in the app once they have an account with this address.`, r.email_sent ? 'ok' : 'error'); navigate('people/invitations');
    } catch (x) { setError(explain(x)); setBusy(false); }
  };
  return <Dialog title="Invite a person" wide onClose={onClose}><form onSubmit={save} className="space-y-4">
    <div className="grid gap-4 sm:grid-cols-2"><Field label="Email" hint="They can only join with this address."><input type="email" required autoFocus value={f.email} onChange={e => set({ email: e.target.value })} /></Field><Field label="Role" hint={role?.about}><RoleSelect roles={roles} value={f.role} onChange={r => set({ role: r, link: null, projects: f.projects.map(p => ({ ...p, role: p.role === f.role ? r : p.role })) })} /></Field>
      <Field label="Job title" optional><input maxLength={120} value={f.title} onChange={e => set({ title: e.target.value })} /></Field><Field label="Department" optional><input maxLength={120} value={f.department} onChange={e => set({ department: e.target.value })} /></Field></div>
    {tie && <Field label={tie[2]} optional hint="Links the sign-in to the records it should see, such as tasks, bills or invoices."><RefField to={tie[0]} value={f.link} onChange={link => set({ link })} /></Field>}
    {role && !role.everywhere && <fieldset><legend className="mb-1.5 text-[14px] font-medium">Projects</legend><ProjectRoles value={f.projects} onChange={projects => set({ projects })} roles={roles} fallback={f.role} /></fieldset>}
    {role?.everywhere && <Notice>This role works in every project of the organisation.</Notice>}
    {error && <Notice tone="error">{error}</Notice>}<div className="flex justify-end gap-2"><Button onClick={onClose}>Cancel</Button><Button type="submit" kind="primary" busy={busy}>Send invitation</Button></div></form></Dialog>;
};

/** Permissions by area. `fixed` ones come from the role. */
const Matrix: React.FC<{ value: Set<string>; onToggle?: (p: string, on: boolean) => void; role?: Set<string> }> = ({ value, onToggle, role }) => {
  const modules = useCatalogue(); const { org } = useOrg();
  return <div className="grid gap-3 sm:grid-cols-2">{modules.map(m => <fieldset key={m.id} className="min-w-0 rounded-lg border border-line px-3.5 pb-3 pt-2"><legend className="px-1 text-[14.5px] font-semibold">{m.label}</legend><div className="space-y-1">{m.permissions.map(p => { const on = value.has(p.id); const changed = role && on !== role.has(p.id); const beyond = p.sensitive && !org?.permissions.includes(p.id) && !on; return (
    <div key={p.id} className="flex items-start justify-between gap-2">{onToggle ? <Check checked={on} disabled={beyond} onChange={v => onToggle(p.id, v)}><span className="text-[14.5px] leading-snug">{p.label}</span></Check> : <span className={cx('flex gap-2 py-0.5 text-[14.5px] leading-snug', !on && 'text-soft')}>{on ? <Tick size={16} strokeWidth={2.6} className="mt-0.5 shrink-0 text-ok" aria-hidden="true" /> : <Minus size={16} className="mt-0.5 shrink-0 text-faint" aria-hidden="true" />}{p.label}<span className="sr-only">{on ? ', allowed' : ', not allowed'}</span></span>}{changed && <Tag tone={on ? 'accent' : 'high'}>{on ? 'Added' : 'Taken away'}</Tag>}</div>); })}</div></fieldset>)}</div>;
};

const PersonDrawer: React.FC<{ p: Person; manage: boolean; onClose: () => void }> = ({ p, manage, onClose }) => {
  const url = useOrgUrl(); const { org } = useOrg(); const roles = useRoles();
  const [f, setF] = useState({ role: p.role, title: p.title, department: p.department, projects: p.projects, grants: p.grants, revokes: p.revokes });
  const [busy, setBusy] = useState(false); const [error, setError] = useState(''); const [ask, setAsk] = useState<'' | 'suspend' | 'remove'>(''); const [fine, setFine] = useState(p.grants.length + p.revokes.length > 0);
  const access = manage && !p.me && (org?.role === 'owner' || !['owner', 'admin'].includes(p.role));
  const role = roles.find(r => r.id === f.role); const base = useMemo(() => new Set(role?.permissions ?? []), [role]);
  const effective = useMemo(() => new Set([...base, ...f.grants].filter(x => !f.revokes.includes(x))), [base, f.grants, f.revokes]);
  const toggle = (id: string, on: boolean) => setF(x => ({ ...x, grants: on && !base.has(id) ? [...x.grants, id] : x.grants.filter(g => g !== id), revokes: !on && base.has(id) ? [...x.revokes, id] : x.revokes.filter(g => g !== id) }));
  const patch = (body: object) => send('patch', url(`people/${p.user_id}`)!, body);
  const save = async () => {
    setBusy(true); setError('');
    const same = (a: string[], b: string[]) => a.length === b.length && a.every(x => b.includes(x));
    try {
      await patch({ title: f.title, department: f.department, ...(access && f.role !== p.role ? { role: f.role } : {}), ...(access && !same(f.grants, p.grants) ? { grants: f.grants } : {}), ...(access && !same(f.revokes, p.revokes) ? { revokes: f.revokes } : {}), ...(access && !role?.everywhere ? { projects: f.projects.filter(x => x.role !== 'owner').map(x => ({ project_id: x.project_id, role: x.role })) } : {}) });
      refresh(); toast('Changes saved.'); onClose();
    } catch (x) { setError(explain(x)); setBusy(false); }
  };
  return (
    <Drawer wide label={p.name} onClose={onClose} title={<div className="flex items-center gap-3.5"><Avatar name={p.name} size={46} /><div className="min-w-0"><h2 className="truncate text-[22px] leading-tight">{p.name}{p.me && <span className="font-normal text-soft"> (you)</span>}</h2><p className="truncate text-soft">{p.email ?? p.role_label}</p></div></div>}
      footer={manage && <><span className="mr-auto flex gap-1">{access && <><Button kind="quiet" small onClick={() => p.status === 'suspended' ? patch({ status: 'active' }).then(() => { refresh(); toast('Access restored.'); onClose(); }).catch(e => setError(explain(e))) : setAsk('suspend')}>{p.status === 'suspended' ? 'Restore access' : 'Suspend'}</Button><Button kind="quiet" small className="!text-critical hover:!bg-critical-tint" onClick={() => setAsk('remove')}>Remove</Button></>}</span><Button onClick={onClose}>Cancel</Button><Button kind="primary" busy={busy} onClick={save}>Save</Button></>}>
      <div className="space-y-6">
        {error && <Notice tone="error">{error}</Notice>}{p.status === 'suspended' && <Notice tone="warn">Suspended. This person cannot open the organisation until you restore access.</Notice>}
        <dl className="grid grid-cols-[110px_minmax(0,1fr)] gap-y-1.5">{[['Phone', p.phone], ['Joined', day(p.joined_at)], ['Last active', p.last_active_at ? ago(p.last_active_at) : manage ? 'Not yet' : null]].filter(x => x[1]).map(([a, b]) => <React.Fragment key={a}><dt className="text-soft">{a}</dt><dd>{b}</dd></React.Fragment>)}</dl>
        {manage ? <>
          <div className="grid gap-4 sm:grid-cols-2"><Field label="Role" hint={role?.about}><RoleSelect roles={roles} value={f.role} disabled={!access} onChange={r => setF(x => ({ ...x, role: r, grants: [], revokes: [], projects: x.projects.map(y => y.role === x.role ? { ...y, role: r } : y) }))} /></Field><div className="space-y-4"><Field label="Job title" optional><input maxLength={120} value={f.title} onChange={e => setF({ ...f, title: e.target.value })} /></Field><Field label="Department" optional><input maxLength={120} value={f.department} onChange={e => setF({ ...f, department: e.target.value })} /></Field></div></div>
          {role?.everywhere ? <p className="text-soft">Works in every project of the organisation.</p> : <section><h3 className="mb-2 text-[16.5px]">Projects</h3>{access ? <ProjectRoles value={f.projects} onChange={projects => setF({ ...f, projects })} roles={roles} fallback={f.role} /> : <p>{f.projects.map(x => `${x.name} (${x.role_label})`).join(', ') || 'None'}</p>}</section>}
          {access && f.role !== 'owner' && <section><div className="mb-2 flex items-center justify-between"><h3 className="text-[16.5px]">Permissions</h3><button type="button" aria-expanded={fine} onClick={() => setFine(v => !v)} className="text-[14px] font-semibold text-accent hover:underline">{fine ? 'Hide' : 'Adjust for this person'}</button></div>{fine ? <Matrix value={effective} role={base} onToggle={toggle} /> : <p className="text-soft">{f.grants.length || f.revokes.length ? `${f.grants.length} added to and ${f.revokes.length} taken away from the role.` : 'Exactly what the role allows.'}</p>}</section>}
        </> : <p>{p.role_label}{p.projects.length > 0 && `, ${p.projects.map(x => x.name).join(', ')}`}</p>}
      </div>
      {ask && <Confirm danger title={ask === 'suspend' ? `Suspend ${p.name}?` : `Remove ${p.name}?`} action={ask === 'suspend' ? 'Suspend access' : 'Remove'} onClose={() => setAsk('')} onConfirm={async () => { try { await (ask === 'suspend' ? patch({ status: 'suspended' }) : send('delete', url(`people/${p.user_id}`)!)); } catch (e) { throw new Error(explain(e)); } refresh(); toast(ask === 'suspend' ? 'Access suspended.' : `${p.name} was removed.`); onClose(); }}>{ask === 'suspend' ? 'They lose access at once. Their assignments and records stay, and you can restore access later.' : 'They lose access to the organisation and all its projects. Records they made stay, with their name.'}</Confirm>}
    </Drawer>);
};

const PeopleList: React.FC<{ people: Person[]; manage: boolean }> = ({ people, manage }) => {
  const [q, setQ] = useState(''); const [role, setRole] = useState(''); const [status, setStatus] = useState(''); const { project } = useSafety();
  const { path } = useRoute(); const open = people.find(p => p.user_id === Number(path[1])); const all = new Map(people.map(p => [p.role, p.role_label]));
  const shown = people.filter(p => (!role || p.role === role) && (!status || p.status === status) && `${p.name} ${p.email ?? ''} ${p.title} ${p.department}`.toLowerCase().includes(q.toLowerCase()));
  return <div className="panel">
    <div className="flex flex-wrap gap-2 border-b border-line p-3"><div className="relative w-full sm:w-64"><Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-soft" aria-hidden="true" /><input type="search" aria-label="Find a person" placeholder="Find a person" value={q} onChange={e => setQ(e.target.value)} className="field !min-h-[36px] !py-1.5 !pl-9" /></div><select aria-label="Role" value={role} onChange={e => setRole(e.target.value)} className="field !min-h-[36px] !w-auto !py-1.5"><option value="">Any role</option>{[...all].map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>{manage && <select aria-label="Status" value={status} onChange={e => setStatus(e.target.value)} className="field !min-h-[36px] !w-auto !py-1.5"><option value="">Any status</option><option value="active">Active</option><option value="suspended">Suspended</option></select>}</div>
    {shown.length ? <div className="overflow-x-auto"><table className="datatable"><thead><tr><th>Person</th><th>Role</th><th className="hidden md:table-cell">Projects</th>{manage && <th className="hidden lg:table-cell">Last active</th>}</tr></thead><tbody>{shown.map(p => <tr key={p.user_id} className="rowlink" onClick={() => navigate(`people/${p.user_id}`)}><td><button type="button" className="flex items-center gap-3 text-left"><Avatar name={p.name} size={36} /><span className="min-w-0"><span className="block font-semibold">{p.name}{p.me && <span className="font-normal text-soft"> (you)</span>}</span><span className="block text-[13.5px] text-soft">{p.title || p.email || p.department}</span></span></button></td><td>{p.role_label}{p.status === 'suspended' && <span className="ml-2"><Tag tone="critical">Suspended</Tag></span>}{p.grants.length + p.revokes.length > 0 && <span className="block text-[13.5px] text-soft">Permissions adjusted</span>}</td><td className="hidden md:table-cell">{p.everywhere ? 'All projects' : p.projects.length > 2 ? plural(p.projects.length, 'project') : p.projects.map(x => x.name).join(', ') || <span className="text-faint">None</span>}</td>{manage && <td className="hidden whitespace-nowrap text-soft lg:table-cell">{p.last_active_at ? ago(p.last_active_at) : 'Not yet'}</td>}</tr>)}</tbody></table></div> : <Empty title="Nobody matches">Try another name or role.</Empty>}
    {open && <PersonDrawer key={open.user_id} p={open} manage={manage} onClose={() => navigate('people')} />}
    {project && <p className="border-t border-line px-4 py-2.5 text-[14px] text-soft">This list shows the whole organisation. The team of {project.name} is on its <a href={href(`projects/${project.id}/team`)} className="font-semibold text-accent hover:underline">project page</a>.</p>}
  </div>;
};

const INVITE_TONE: Record<string, ['accent' | 'critical' | 'neutral' | 'medium', string]> = { pending: ['accent', 'Waiting'], expired: ['medium', 'Expired'], revoked: ['neutral', 'Withdrawn'], declined: ['critical', 'Declined'] };
const Invitations: React.FC<{ invites: Invite[] }> = ({ invites }) => {
  const url = useOrgUrl(); const { org } = useOrg(); const [busy, setBusy] = useState(0);
  const run = async (id: number, fn: () => Promise<any>, text: (r: any) => [string, ('ok' | 'error')?]) => { setBusy(id); try { const r = await fn(); refresh(); toast(...text(r)); } catch (e) { toast(explain(e), 'error'); } finally { setBusy(0); } };
  if (!invites.length) return <div className="panel"><Empty icon={UserPlus} title="No open invitations">Invitations you send appear here until they are accepted. Each link works once, only for the invited address, and expires.</Empty></div>;
  return <div className="panel overflow-x-auto"><table className="datatable"><thead><tr><th>Invited</th><th>Role</th><th>Status</th><th className="hidden md:table-cell">Projects</th><th /></tr></thead><tbody>{invites.map(i => <tr key={i.id}><td><span className="block font-semibold">{i.email}</span><span className="text-[13.5px] text-soft">{ago(i.created_at)}</span></td><td>{i.role_label}</td><td><Tag tone={INVITE_TONE[i.status]?.[0]}>{INVITE_TONE[i.status]?.[1] ?? i.status}</Tag><span className="block text-[13.5px] text-soft">{i.status === 'pending' && (i.email_sent ? `Until ${day(i.expires_at)}` : 'No email could be sent')}</span></td><td className="hidden md:table-cell">{i.projects.length ? plural(i.projects.length, 'project') : ''}</td><td className="num whitespace-nowrap">{i.status !== 'revoked' && <span className="inline-flex gap-2"><Button small busy={busy === i.id} onClick={() => run(i.id, () => send('post', url(`invites/${i.id}/resend`)!), r => r.email_sent ? [`Sent again to ${i.email}. The old link no longer works.`] : [`The invitation is renewed. ${r.email_problem ?? 'No email was sent.'} They can accept in the app once they have an account with this address.`, 'error'])}>Send again</Button>{i.status === 'pending' && <Button small onClick={() => copyInvitation(org!.name, i)}>Copy</Button>}{i.status === 'pending' && <Button small kind="quiet" className="!text-critical" disabled={busy === i.id} onClick={() => run(i.id, () => send('delete', url(`invites/${i.id}`)!), () => ['Invitation withdrawn.'])}>Withdraw</Button>}</span>}</td></tr>)}</tbody></table></div>;
};

const RoleDialog: React.FC<{ from?: Role; edit?: boolean; onClose: () => void }> = ({ from, edit, onClose }) => {
  const url = useOrgUrl(); const [f, setF] = useState({ name: edit ? from!.label : from ? `${from.label} (copy)` : '', description: from?.about ?? '', all_projects: from?.everywhere ?? false, permissions: new Set(from?.permissions ?? []) });
  const [busy, setBusy] = useState(false); const [error, setError] = useState('');
  const save = async (e: React.FormEvent) => { e.preventDefault(); if (!f.permissions.size) { setError('Choose at least one permission.'); return; } setBusy(true); setError(''); try { const body = { ...f, permissions: [...f.permissions] }; await (edit ? send('put', url(`roles/${from!.id.split(':')[1]}`)!, body) : send('post', url('roles')!, body)); refresh(); toast(edit ? 'Role changed.' : 'Role created.'); onClose(); } catch (x) { setError(explain(x)); setBusy(false); } };
  return <Dialog wide title={edit ? `Edit ${from!.label}` : 'New role'} onClose={onClose}><form onSubmit={save} className="space-y-4"><div className="grid gap-4 sm:grid-cols-2"><Field label="Name"><input required minLength={2} maxLength={80} value={f.name} onChange={e => setF({ ...f, name: e.target.value })} /></Field><Field label="What is it for?" optional><input maxLength={400} value={f.description} onChange={e => setF({ ...f, description: e.target.value })} /></Field></div>
    <Check checked={f.all_projects} onChange={all_projects => setF({ ...f, all_projects })}>Works in every project, not only in assigned ones</Check>
    <Matrix value={f.permissions} onToggle={(p, on) => setF(x => { const s = new Set(x.permissions); if (on) s.add(p); else s.delete(p); return { ...x, permissions: s }; })} />
    {error && <Notice tone="error">{error}</Notice>}<div className="sticky bottom-0 -mx-5 -mb-5 flex items-center justify-end gap-2 border-t border-line bg-panel px-5 py-3.5"><span className="mr-auto text-[14px] text-soft">{plural(f.permissions.size, 'permission')}</span><Button onClick={onClose}>Cancel</Button><Button type="submit" kind="primary" busy={busy}>{edit ? 'Save' : 'Create role'}</Button></div></form></Dialog>;
};
const Roles = () => {
  const roles = useRoles(); const { can } = useOrg(); const url = useOrgUrl(); const manage = can('settings.manage') && can('users.manage');
  const [open, setOpen] = useState<string>('project_manager'); const [dialog, setDialog] = useState<{ from?: Role; edit?: boolean } | null>(null); const [drop, setDrop] = useState<Role | null>(null);
  if (!roles.length) return <Loading />;
  const r = roles.find(x => x.id === open) ?? roles[0];
  return <div className="panel grid overflow-hidden lg:grid-cols-[290px_minmax(0,1fr)]">
    <div className="border-b border-line bg-sunken p-2 lg:border-b-0 lg:border-r"><ul className="scroll-thin max-h-[240px] overflow-y-auto lg:max-h-none">{roles.map(x => <li key={x.id}><button type="button" aria-pressed={x.id === r.id} onClick={() => setOpen(x.id)} className={cx('flex w-full items-center justify-between gap-2 rounded-md px-3 py-2 text-left', x.id === r.id ? 'bg-panel font-semibold shadow-card ring-1 ring-line' : 'hover:bg-low-tint')}><span className="truncate">{x.label}{x.custom && <span className="font-normal text-soft"> (own)</span>}</span>{x.people > 0 && <span className="tabular text-[13.5px] font-normal text-soft">{x.people}</span>}</button></li>)}</ul>{manage && <Button className="mt-2 w-full" onClick={() => setDialog({})}><Plus size={16} aria-hidden="true" />New role</Button>}</div>
    <div className="p-4 sm:p-5"><div className="mb-4 flex flex-wrap items-start justify-between gap-3"><div><h2 className="text-[20px]">{r.label}</h2><p className="max-w-[60ch] text-soft">{r.about} {r.everywhere ? 'Works in every project.' : 'Works in assigned projects only.'}</p></div>{manage && <span className="flex gap-2">{r.custom && <><Button small onClick={() => setDialog({ from: r, edit: true })}>Edit</Button><Button small kind="quiet" className="!text-critical" onClick={() => setDrop(r)}>Delete</Button></>}<Button small onClick={() => setDialog({ from: r })}><Copy size={14} aria-hidden="true" />Copy to a new role</Button></span>}</div><Matrix value={new Set(r.permissions)} /></div>
    {dialog && <RoleDialog {...dialog} onClose={() => setDialog(null)} />}
    {drop && <Confirm danger title={`Delete ${drop.label}?`} action="Delete role" onClose={() => setDrop(null)} onConfirm={async () => { try { await send('delete', url(`roles/${drop.id.split(':')[1]}`)!); } catch (e) { throw new Error(explain(e)); } refresh(); setOpen('project_manager'); toast('Role deleted.'); }}>A role can only be deleted when nobody holds it.</Confirm>}
  </div>;
};

export default function PeopleScreen() {
  const { path, query } = useRoute(); const url = useOrgUrl(); const { org, can } = useOrg(); const [invite, setInvite] = useState(query.get('invite') === '1');
  const { data, error, reload } = useApi<{ people: Person[]; invites: Invite[]; can_manage: boolean }>(url('people'));
  const manage = can('users.manage'); const tab = path[1] === 'invitations' && manage ? 'invitations' : path[1] === 'roles' ? 'roles' : 'list';
  const waiting = data?.invites.filter(i => i.status === 'pending').length;
  return (
    <Page title="People and roles" lead={org?.name} actions={manage && <Button kind="primary" onClick={() => setInvite(true)}><UserPlus size={17} aria-hidden="true" />Invite a person</Button>}
      tabs={<Tabs value={tab} items={[{ id: 'list', label: 'People', href: href('people'), count: data?.people.length }, ...(manage ? [{ id: 'invitations', label: 'Invitations', href: href('people/invitations'), count: waiting }] : []), { id: 'roles', label: 'Roles and permissions', href: href('people/roles') }]} />}>
      {error && <Notice tone="error" onRetry={reload}>{error}</Notice>}
      {tab === 'roles' ? <Roles /> : !data ? !error && <Loading /> : tab === 'invitations' ? <Invitations invites={data.invites} /> : <PeopleList people={data.people} manage={manage} />}
      {invite && <InviteDialog onClose={() => setInvite(false)} />}
    </Page>);
}
