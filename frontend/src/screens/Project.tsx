import { useEffect, useState } from 'react';
import { useSafety } from '../app/SafetyContext';
import { explain, invalidate, send, useApi } from '../lib/data';
import { day, plural } from '../lib/format';
import { href, navigate, useRoute } from '../lib/router';
import type { ProjectFull } from '../lib/types';
import { Pictogram } from '../ui/icons';
import { Button, cx, LinkButton, Loading, Notice, Page, Section } from '../ui/kit';
import { BasicFields, blank, check, ConstructionFields, LocationFields, SafetyFields } from './projectForm';
import type { Errors, ProjectForm } from './projectForm';
import { PROJECT_STATUS } from './Projects';

export default function ProjectScreen({ id, tab }: { id: number; tab?: string }) {
  const { data: p, error, reload } = useApi<ProjectFull>(`/projects/${id}`);
  const { projects, project, selectProject } = useSafety();
  const { query } = useRoute();
  const [unsent] = useState(() => { const v = sessionStorage.getItem('safesite_invites_unsent'); sessionStorage.removeItem('safesite_invites_unsent'); return v; });
  const exists = !!p;
  useEffect(() => { if (exists && project?.id !== id) selectProject(id); }, [exists, id]); // eslint-disable-line react-hooks/exhaustive-deps
  const back = { href: href('projects'), label: 'Projects' };
  if (!p) return <Page title="Project" back={back}>{error ? <Notice tone="error" onRetry={reload}>{error}</Notice> : <Loading />}</Page>;
  const counts = projects.find(x => x.id === id);
  const can = (c: string) => p.capabilities.includes(c as any);
  const settings = tab === 'settings' && can('project.edit');
  const a = p.address; const c = p.construction; const s = p.safety;
  const list = (rows: [string, React.ReactNode][]) => { const filled = rows.filter(([, v]) => v !== null && v !== undefined && v !== ''); return filled.length ? <dl className="space-y-1.5">{filled.map(([k, v]) => <div key={k} className="grid grid-cols-[130px_minmax(0,1fr)] gap-3"><dt className="text-soft">{k}</dt><dd className="break-words">{v}</dd></div>)}</dl> : <p className="text-soft">Nothing entered yet.</p>; };
  return (
    <Page wide title={p.name} back={back} lead={`${p.code}, ${p.location}`} actions={!settings && <>{can('project.edit') && <LinkButton href={href(`projects/${id}/settings`)}>Edit project</LinkButton>}<LinkButton kind="primary" href={href('dashboard')}>Project dashboard</LinkButton></>}>
      {query.get('created') && <Notice tone="ok" className="mb-4"><strong className="font-semibold">{p.name} is registered.</strong> {counts?.cameras ? <>Next: <a className="underline" href={href('cameras')}>connect your cameras</a></> : <>Next: <a className="underline" href={href('cameras')}>add a camera</a></>} or <a className="underline" href={href('team')}>invite your team</a>.</Notice>}
      {unsent && <Notice tone="warn" className="mb-4">No email could be sent to {unsent}. The invitation is saved: it waits in the app until they have an account with that address.</Notice>}
      {settings ? <Settings p={p} /> : (
        <div className="grid gap-4 lg:grid-cols-2">
          <section className="panel grid grid-cols-3 divide-x divide-line lg:col-span-2">{([['Open violations', counts?.open_violations, 'violations?status=open'], ['Cameras', counts?.cameras, 'cameras'], ['Team members', counts?.members, 'team']] as [string, number | undefined, string][]).map(([label, n, to]) => <a key={label} href={`#/${to}`} className="px-4 py-3.5 hover:bg-sunken sm:px-5"><span className="tabular block font-head text-[30px] font-semibold leading-none">{n ?? 0}</span><span className="text-[14px] text-soft">{label}</span></a>)}</section>
          <Section title="Project">{list([['Type', p.project_type], ['Status', PROJECT_STATUS[p.status] ?? p.status], ['Start', day(p.start_date)], ['Completion', day(p.expected_end_date)], ['Client', p.organisation.client_name || p.client], ['Contractor', p.organisation.contractor], ['Project manager', p.organisation.project_manager], ['Site engineer', p.organisation.site_engineer], ['Site contact', [p.organisation.contact_name, p.organisation.contact_phone, p.organisation.contact_email].filter(Boolean).join(', ')], ['Your role', p.role_label]])}</Section>
          <Section title="Safety rules"><div className="mb-3 flex flex-wrap gap-2.5">{s.required_ppe.map(i => <Pictogram key={i} name={i} size={40} title={`${i} required`} />)}{!s.required_ppe.length && <span className="text-soft">No protective equipment is required.</span>}</div>{list([['Hazards', s.hazards.join(', ')], ['Restricted areas', s.restricted_zones.join(', ')], ['First aid point', s.first_aid_location], ['Assembly point', s.assembly_point], ['Inspections', s.inspection_frequency_days && `Every ${plural(s.inspection_frequency_days, 'day')}`]])}
            {s.emergency_contacts.length > 0 && <><h3 className="mt-4 text-[16px]">Emergency contacts</h3><ul className="mt-1">{s.emergency_contacts.map((x, i) => <li key={i}>{x.name}{x.role && `, ${x.role}`}: <a href={`tel:${x.phone}`} className="font-semibold text-accent">{x.phone}</a></li>)}</ul></>}</Section>
          <Section title="Location">{list([['Address', [a.line, a.city, a.state, a.postal_code, a.country].filter(Boolean).join(', ')], ['Work zones', p.work_zones.join(', ')], ['Coordinates', a.lat !== null && a.lng !== null && <a className="text-accent underline" target="_blank" rel="noreferrer" href={`https://www.openstreetmap.org/?mlat=${a.lat}&mlon=${a.lng}#map=17/${a.lat}/${a.lng}`}>{a.lat}, {a.lng}</a>]].filter(r => r[1]) as [string, React.ReactNode][])}</Section>
          <Section title="Construction">{list([['Phase', c.phase], ['Site area', c.site_area && `${c.site_area} ${({ sqm: 'm²', sqft: 'sq ft', acre: 'acres', hectare: 'hectares' } as Record<string, string>)[c.area_unit]}`], ['Buildings', c.buildings], ['Floors', c.floors], ['Workforce', c.expected_workforce], ['Working hours', c.working_hours], ['Description', c.description]])}</Section>
        </div>)}
    </Page>);
}

const TABS = [['basic', 'Basics'], ['location', 'Location'], ['construction', 'Construction'], ['safety', 'Safety and detection']] as const;
const Settings: React.FC<{ p: ProjectFull }> = ({ p }) => {
  const [f, setF] = useState<ProjectForm>(() => { const b = blank(); return { ...b, ...Object.fromEntries(Object.keys(b).filter(k => k in p).map(k => [k, (p as any)[k]])), budget: p.budget ?? 0 } as ProjectForm; });
  const [tab, setTab] = useState<(typeof TABS)[number][0]>('basic');
  const [errors, setErrors] = useState<Errors>({});
  const [message, setMessage] = useState<{ tone: 'ok' | 'error'; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [archive, setArchive] = useState('');
  const set = (c: Partial<ProjectForm>) => { setF(x => ({ ...x, ...c })); setMessage(null); };
  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    for (const [k] of TABS) { const bad = check(k, f); if (Object.keys(bad).length) { setTab(k); setErrors(bad); return; } }
    setErrors({}); setBusy(true);
    const { code: _code, budget: _budget, ...body } = f;
    try { await send('patch', `/projects/${p.id}`, body); invalidate('/projects', '/dashboard'); setMessage({ tone: 'ok', text: 'Changes saved.' }); } catch (err) { setMessage({ tone: 'error', text: explain(err) }); } finally { setBusy(false); }
  };
  const remove = async () => { try { await send('delete', `/projects/${p.id}`); invalidate('/projects', '/dashboard', '/cameras'); navigate('projects'); } catch (err) { setMessage({ tone: 'error', text: explain(err) }); } };
  const shared = { f, set, errors };
  return (
    <div className="max-w-[860px] space-y-4">
      <form onSubmit={save} noValidate className="panel">
        <div role="tablist" aria-label="Project settings" className="flex overflow-x-auto border-b border-line px-2">{TABS.map(([k, label]) => <button key={k} type="button" role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className={cx('-mb-px whitespace-nowrap border-b-2 px-3.5 py-3', tab === k ? 'border-accent font-semibold text-accent-strong' : 'border-transparent text-soft hover:text-ink')}>{label}</button>)}</div>
        <div className="p-4 sm:p-6">{tab === 'basic' && <BasicFields {...shared} editing />}{tab === 'location' && <LocationFields {...shared} />}{tab === 'construction' && <ConstructionFields {...shared} />}{tab === 'safety' && <SafetyFields {...shared} detection />}</div>
        <div className="flex items-center justify-end gap-3 border-t border-line px-4 py-3 sm:px-6">{message && <Notice tone={message.tone} className="mr-auto">{message.text}</Notice>}<LinkButton href={href(`projects/${p.id}`)}>Close</LinkButton><Button type="submit" kind="primary" busy={busy}>Save changes</Button></div>
      </form>
      {p.capabilities.includes('project.delete') && <Section title="Archive this project"><p className="text-soft">The project disappears for the whole team and monitoring stops. Its safety records are kept. Type <strong className="font-semibold text-ink">{p.name}</strong> to confirm.</p><div className="mt-3 flex gap-2"><input aria-label="Project name" value={archive} onChange={e => setArchive(e.target.value)} className="field max-w-xs" /><Button kind="danger" disabled={archive !== p.name} onClick={remove}>Archive project</Button></div></Section>}
    </div>);
};
