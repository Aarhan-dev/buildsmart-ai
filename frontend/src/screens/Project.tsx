import React, { useEffect, useState } from 'react';
import { Banknote, CalendarDays, Camera, ClipboardCheck, FileText, HardHat, ListChecks, MapPin, NotebookPen, Package, ShieldAlert } from 'lucide-react';
import { useOrg } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { explain, invalidate, send, useApi } from '../lib/data';
import { day, daysBetween, moneyShort, plural, todayIso } from '../lib/format';
import { href, navigate, useRoute } from '../lib/router';
import type { ProjectFull } from '../lib/types';
import { RefField } from '../records/RecordForm';
import { Pictogram } from '../ui/icons';
import { Button, cx, Field, Figures, LinkButton, Loading, Notice, Page, Section, Tabs, toast } from '../ui/kit';
import { Attention, BudgetBlock, MyTasks, ProgressCell, RecentActivity, SafetyBlock, Upcoming, useOverview } from './blocks';
import { BasicFields, blank, check, ConstructionFields, LocationFields, SafetyFields } from './projectForm';
import type { Errors, ProjectForm } from './projectForm';
import { PROJECT_STATUS, ProjectStatus } from './Projects';
import { ProjectTeam } from './ProjectTeam';

const facts = (rows: [string, React.ReactNode][]) => { const filled = rows.filter(([, v]) => v !== null && v !== undefined && v !== '' && v !== false); return filled.length ? <dl className="space-y-1.5">{filled.map(([k, v]) => <div key={k} className="grid grid-cols-[132px_minmax(0,1fr)] gap-3"><dt className="text-soft">{k}</dt><dd className="break-words">{v}</dd></div>)}</dl> : <p className="text-soft">Nothing entered yet.</p>; };

/** One project: where it stands, its team and its particulars. The modules open with this project selected. */
export default function ProjectScreen({ id, tab }: { id: number; tab?: string }) {
  const { data: p, error, reload } = useApi<ProjectFull>(`/projects/${id}`);
  const { project, selectProject } = useSafety();
  const { query } = useRoute();
  const [unsent] = useState(() => { const v = sessionStorage.getItem('safesite_invites_unsent'); sessionStorage.removeItem('safesite_invites_unsent'); return v; });
  const exists = !!p;
  useEffect(() => { if (exists && project?.id !== id) selectProject(id); }, [exists, id]); // eslint-disable-line react-hooks/exhaustive-deps
  const back = { href: href('projects'), label: 'Projects' };
  if (!p) return <Page title="Project" back={back}>{error ? <Notice tone="error" onRetry={reload}>{error}</Notice> : <Loading />}</Page>;
  const can = (c: string) => p.capabilities.includes(c);
  const tabs = [{ id: 'overview', label: 'Overview' }, { id: 'details', label: 'Details and safety rules' }, { id: 'team', label: 'Team' }, ...(can('project.edit') ? [{ id: 'settings', label: 'Settings' }] : [])];
  const at = tabs.some(t => t.id === tab) ? tab! : 'overview';
  return (
    <Page title={p.name} back={back} lead={<span className="flex flex-wrap items-center gap-x-3 gap-y-1"><ProjectStatus value={p.status} />{[p.code, p.location].filter(Boolean).join(', ')}</span>} actions={<LinkButton href={href('calendar')}><CalendarDays size={16} aria-hidden="true" />Calendar</LinkButton>}
      tabs={<Tabs value={at} items={tabs.map(t => ({ ...t, href: href(`projects/${id}${t.id === 'overview' ? '' : `/${t.id}`}`) }))} />}>
      {query.get('created') && <Notice tone="ok" className="mb-4"><strong className="font-semibold">{p.name} is ready.</strong> Next: <a className="underline" href={href('tasks/milestones', { new: 'milestones' })}>plan the milestones</a>, <a className="underline" href={href('finance/budgets')}>set a budget</a> or <a className="underline" href={href(`projects/${id}/team`)}>add your team</a>.</Notice>}
      {unsent && <Notice tone="warn" className="mb-4">No email could be sent to {unsent}. The invitation is saved: it waits in the app until they have an account with that address.</Notice>}
      {at === 'overview' && (project?.id === id ? <Overview p={p} /> : <Loading />)}{at === 'details' && <Details p={p} />}{at === 'team' && <ProjectTeam p={p} />}{at === 'settings' && <Settings p={p} />}
    </Page>);
}

const AREAS: [string, string, React.ElementType, string[], string][] = [
  ['tasks', 'Tasks', ListChecks, ['tasks.view', 'tasks.own'], 'tasks'], ['site', 'Site diary', NotebookPen, ['site.view', 'site.own'], 'site'], ['violations', 'Violations', ShieldAlert, ['violations.view'], 'safety'], ['monitoring', 'Safety Monitoring', Camera, ['cameras.view'], 'safety'],
  ['finance', 'Finance', Banknote, ['finance.view', 'finance.own', 'portal.view'], 'finance'], ['materials', 'Materials', Package, ['procurement.view'], 'materials'], ['workforce/crew', 'Attendance', HardHat, ['workforce.view'], 'workforce'], ['audits', 'Audits', ClipboardCheck, ['audits.view'], 'audits'], ['documents', 'Documents', FileText, ['documents.view', 'portal.view'], 'documents'],
];
const Overview: React.FC<{ p: ProjectFull }> = ({ p }) => {
  const { data: o } = useOverview(); const { module } = useOrg(); const f = o?.projects.find(x => x.id === p.id); const left = daysBetween(todayIso(), p.expected_end_date);
  const areas = AREAS.filter(([, , , perms, m]) => module(m) && perms.some(c => p.capabilities.includes(c)));
  return <>
    <section className="panel mb-4 overflow-hidden"><div className="grid gap-5 p-5 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)] lg:items-center"><div><div className="flex items-baseline gap-3"><span className="figure text-[40px] leading-none">{f?.progress ?? p.progress}%</span><span className="text-soft">of the work is done</span></div><div className="mt-3"><ProgressCell bare progress={f?.progress ?? p.progress} planned={f?.planned ?? null} status={p.status} /></div><p className="mt-2 text-[13.5px] text-soft">Counted from the progress of the project's tasks.</p></div>
      <dl className="grid grid-cols-2 gap-x-5 gap-y-3">{([['Start', day(p.start_date)], ['Completion', <>{day(p.expected_end_date)}{p.status !== 'completed' && <span className={cx('block text-[13.5px]', left < 0 ? 'font-medium text-critical' : 'text-soft')}>{left < 0 ? `${plural(-left, 'day')} past` : `${plural(left, 'day')} left`}</span>}</>], ...(f?.budget !== undefined ? [['Budget', f.budget ? moneyShort(f.budget) : 'Not set'], ['Spent', moneyShort(f.spent)]] : [['Phase', p.construction.phase || 'Not set'], ['Your role', p.role_label]])] as [string, React.ReactNode][]).map(([k, v]) => <div key={k}><dt className="text-[13.5px] text-soft">{k}</dt><dd className="font-medium">{v}</dd></div>)}</dl></div>
      <nav aria-label="Areas of this project" className="flex flex-wrap gap-1.5 border-t border-line bg-sunken px-4 py-3">{areas.map(([to, label, Icon]) => <a key={to} href={href(to)} className="flex items-center gap-2 rounded-md border border-line bg-panel px-3 py-1.5 text-[14.5px] font-medium hover:border-accent hover:text-accent"><Icon size={16} strokeWidth={1.9} aria-hidden="true" />{label}</a>)}</nav></section>
    <Attention />
    <div className="grid gap-4 xl:grid-cols-[minmax(0,1.9fr)_minmax(310px,1fr)]"><div className="min-w-0 space-y-4"><MyTasks all title="Open tasks" /><SafetyBlock /></div><div className="min-w-0 space-y-4"><Upcoming /><BudgetBlock by="categories" /><RecentActivity /></div></div></>;
};

const Details: React.FC<{ p: ProjectFull }> = ({ p }) => {
  const a = p.address; const c = p.construction; const s = p.safety; const { projects } = useSafety(); const counts = projects.find(x => x.id === p.id);
  return <div className="space-y-4"><Figures items={[{ label: 'Open violations', value: counts?.open_violations ?? 0, href: href('violations', { status: 'open' }), tone: counts?.open_by_severity.critical ? 'critical' : undefined }, { label: 'Cameras', value: counts?.cameras ?? 0, href: href('monitoring/live') }, { label: 'People on the project', value: counts?.members ?? 0, href: href(`projects/${p.id}/team`) }]} />
    <div className="grid gap-4 lg:grid-cols-2">
      <Section title="Project">{facts([['Type', p.project_type], ['Status', PROJECT_STATUS[p.status] ?? p.status], ['Start', day(p.start_date)], ['Completion', day(p.expected_end_date)], ['Client', p.organisation.client_name || p.client], ['Contractor', p.organisation.contractor], ['Project manager', p.organisation.project_manager], ['Site engineer', p.organisation.site_engineer], ['Site contact', [p.organisation.contact_name, p.organisation.contact_phone, p.organisation.contact_email].filter(Boolean).join(', ')]])}</Section>
      <Section title="Safety rules"><div className="mb-3 flex flex-wrap gap-2.5">{s.required_ppe.map(i => <Pictogram key={i} name={i} size={40} title={`${i} required`} />)}{!s.required_ppe.length && <span className="text-soft">No protective equipment is required.</span>}</div>{facts([['Hazards', s.hazards.join(', ')], ['Restricted areas', s.restricted_zones.join(', ')], ['First aid point', s.first_aid_location], ['Assembly point', s.assembly_point], ['Inspections', s.inspection_frequency_days && `Every ${plural(s.inspection_frequency_days, 'day')}`]])}
        {s.emergency_contacts.length > 0 && <><h3 className="mt-4 text-[16px]">Emergency contacts</h3><ul className="mt-1">{s.emergency_contacts.map((x, i) => <li key={i}>{x.name}{x.role && `, ${x.role}`}: <a href={`tel:${x.phone}`} className="font-semibold text-accent">{x.phone}</a></li>)}</ul></>}</Section>
      <Section title="Location" action={a.lat !== null && a.lng !== null && <a className="flex items-center gap-1 text-[14px] font-semibold text-accent hover:underline" target="_blank" rel="noreferrer" href={`https://www.openstreetmap.org/?mlat=${a.lat}&mlon=${a.lng}#map=17/${a.lat}/${a.lng}`}><MapPin size={15} aria-hidden="true" />Open the map</a>}>{facts([['Address', [a.line, a.city, a.state, a.postal_code, a.country].filter(Boolean).join(', ')], ['Landmark', a.landmark], ['Work zones', p.work_zones.join(', ')]])}</Section>
      <Section title="Construction">{facts([['Phase', c.phase], ['Site area', c.site_area && `${c.site_area} ${({ sqm: 'm²', sqft: 'sq ft', acre: 'acres', hectare: 'hectares' } as Record<string, string>)[c.area_unit]}`], ['Buildings', c.buildings], ['Floors', c.floors], ['Workforce', c.expected_workforce], ['Working hours', c.working_hours], ['Description', c.description]])}</Section>
    </div></div>;
};

const TABS = [['basic', 'Basics'], ['location', 'Location'], ['construction', 'Construction'], ['safety', 'Safety and detection']] as const;
const Settings: React.FC<{ p: ProjectFull }> = ({ p }) => {
  const [f, setF] = useState<ProjectForm>(() => { const b = blank(); return { ...b, ...Object.fromEntries(Object.keys(b).filter(k => k in p).map(k => [k, (p as any)[k]])), budget: p.budget ?? 0 } as ProjectForm; });
  const [tab, setTab] = useState<(typeof TABS)[number][0]>('basic');
  const [errors, setErrors] = useState<Errors>({});
  const [problem, setProblem] = useState('');
  const [busy, setBusy] = useState(false);
  const [archive, setArchive] = useState(''); const { canAny } = useOrg(); const [customer, setCustomer] = useState(p.customer_id);
  const set = (c: Partial<ProjectForm>) => { setF(x => ({ ...x, ...c })); setProblem(''); };
  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    for (const [k] of TABS) { const bad = check(k, f); if (Object.keys(bad).length) { setTab(k); setErrors(bad); return; } }
    setErrors({}); setBusy(true);
    const { code: _code, budget: _budget, ...body } = f;
    try { await send('patch', `/projects/${p.id}`, { ...body, ...(canAny('customers.view') ? { customer_id: customer } : {}) }); invalidate('/projects', '/dashboard', '/orgs/'); toast('Project saved.'); } catch (err) { setProblem(explain(err)); } finally { setBusy(false); }
  };
  const remove = async () => { try { await send('delete', `/projects/${p.id}`); invalidate('/projects', '/dashboard', '/cameras'); navigate('projects'); } catch (err) { setProblem(explain(err)); } };
  const shared = { f, set, errors };
  return (
    <div className="max-w-[860px] space-y-4">
      <form onSubmit={save} noValidate className="panel">
        <div className="flex flex-wrap gap-1.5 border-b border-line px-4 py-3 sm:px-6">{TABS.map(([k, label]) => <button key={k} type="button" aria-pressed={tab === k} onClick={() => setTab(k)} className={cx('rounded-full px-3.5 py-1.5 text-[14.5px] font-medium', tab === k ? 'bg-accent text-white' : 'bg-low-tint text-soft hover:text-ink')}>{label}</button>)}</div>
        <div className="p-4 sm:p-6">{tab === 'basic' && <>{canAny('customers.view') && <Field label="Customer" optional hint="Links the project to a customer record, so its invoices and portal access belong together." className="mb-4"><RefField to="customers" value={customer} onChange={v => setCustomer(v)} /></Field>}<BasicFields {...shared} editing /></>}{tab === 'location' && <LocationFields {...shared} />}{tab === 'construction' && <ConstructionFields {...shared} />}{tab === 'safety' && <SafetyFields {...shared} detection />}</div>
        <div className="flex items-center justify-end gap-3 border-t border-line px-4 py-3 sm:px-6">{problem && <Notice tone="error" className="mr-auto">{problem}</Notice>}<LinkButton href={href(`projects/${p.id}`)}>Close</LinkButton><Button type="submit" kind="primary" busy={busy}>Save changes</Button></div>
      </form>
      {p.capabilities.includes('project.delete') && <Section title="Archive this project"><p className="text-soft">The project disappears for the whole team and monitoring stops. Its safety records are kept. Type <strong className="font-semibold text-ink">{p.name}</strong> to confirm.</p><div className="mt-3 flex gap-2"><input aria-label="Project name" value={archive} onChange={e => setArchive(e.target.value)} className="field max-w-xs" /><Button kind="danger" disabled={archive !== p.name} onClick={remove}>Archive project</Button></div></Section>}
    </div>);
};
