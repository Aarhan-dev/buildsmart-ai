import { useEffect, useRef, useState } from 'react';
import { Check as Tick } from 'lucide-react';
import { useOrg } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { RefField } from '../records/RecordForm';
import api from '../services/api';
import { explain, invalidate, send } from '../lib/data';
import { day } from '../lib/format';
import { href, navigate } from '../lib/router';
import type { Camera, ProjectFull } from '../lib/types';
import { Button, cx, Field, Loading, Notice, Page } from '../ui/kit';
import { BasicFields, blank, check, ConstructionFields, LocationFields, SafetyFields } from './projectForm';
import type { Errors, ProjectForm } from './projectForm';

interface Cam { name: string; source_type: Camera['source_type']; location: string; work_zone: string; stream_url: string; username: string; password: string }
interface Inv { email: string; role: string }
interface Draft extends ProjectForm { cameras: Cam[]; invites: Inv[]; step: number; customer_id: number | null }
const STEPS = ['Basic information', 'Location', 'Construction', 'Safety rules', 'Cameras', 'Team and access', 'Review'];
const CHECKS = ['basic', 'location', 'construction', 'safety'] as const;
const empty = (): Draft => ({ ...blank(), cameras: [], invites: [], step: 0, customer_id: null });
const EMAIL = /^\S+@\S+\.\S+$/;

const validate = (step: number, d: Draft): Errors => {
  if (step < 4) return check(CHECKS[step], d);
  const e: Errors = {};
  if (step === 4) d.cameras.forEach((c, i) => { if (!c.name.trim()) e[`cam${i}name`] = 'Name this camera.'; if (c.source_type !== 'webcam' && !/^(rtsps?|https?):\/\/.+/i.test(c.stream_url.trim())) e[`cam${i}url`] = 'Enter the full stream address, starting with rtsp:// or http://.'; });
  if (step === 5) d.invites.forEach((v, i) => { if (!EMAIL.test(v.email.trim())) e[`inv${i}`] = 'Enter a valid email address.'; else if (d.invites.findIndex(x => x.email.trim().toLowerCase() === v.email.trim().toLowerCase()) !== i) e[`inv${i}`] = 'This person is already on the list.'; });
  return e;
};

export default function RegisterScreen() {
  const { meta, selectProject } = useSafety(); const { org, canAny } = useOrg();
  const [d, setD] = useState<Draft | null>(null);
  const [errors, setErrors] = useState<Errors>({});
  const [saved, setSaved] = useState<'' | 'saving' | 'saved' | 'failed'>('');
  const [problem, setProblem] = useState<{ text: string; duplicate?: boolean } | null>(null);
  const [busy, setBusy] = useState(false);
  const [reached, setReached] = useState(0);
  const dirty = useRef(false);
  const done = useRef(false);
  const top = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let live = true;
    api.get('/projects/draft').then(r => {
      if (!live) return;
      const base = empty(); const x = r.data.data;
      // Merge section by section so a draft from an older version still opens.
      setD(x ? { ...base, ...x, organisation: { ...base.organisation, ...x.organisation }, address: { ...base.address, ...x.address }, construction: { ...base.construction, ...x.construction }, safety: { ...base.safety, ...x.safety }, monitoring: { ...base.monitoring, ...x.monitoring }, cameras: (x.cameras ?? []).map((c: Cam) => ({ ...c, stream_url: '', password: '' })), invites: x.invites ?? [] } : base);
      setReached(x?.step ?? 0);
    }).catch(() => { if (live) { setD(empty()); setProblem({ text: 'Your saved draft could not be loaded. You can still create a project.' }); } });
    return () => { live = false; };
  }, []);

  useEffect(() => {
    if (!d || !dirty.current) return;
    setSaved('saving');
    const t = setTimeout(() => { if (!done.current) send('put', '/projects/draft', { data: d }).then(() => setSaved('saved')).catch(() => setSaved('failed')); }, 900);
    return () => clearTimeout(t);
  }, [d]);

  if (!d) return <Page title="New project"><Loading /></Page>;
  const set = (change: Partial<Draft>) => { dirty.current = true; setD(x => ({ ...x!, ...change })); };
  const go = (step: number) => { set({ step }); setReached(r => Math.max(r, step)); setErrors({}); setProblem(null); top.current?.scrollIntoView({ block: 'start' }); };
  const next = () => { const e = validate(d.step, d); setErrors(e); if (Object.keys(e).length) { setTimeout(() => document.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus()); return; } go(d.step + 1); };
  const jump = (i: number) => { if (i <= d.step) { go(i); return; } for (let s = d.step; s < i; s++) { const e = validate(s, d); if (Object.keys(e).length) { go(s); setErrors(e); return; } } go(i); };

  const submit = async (allow_duplicate = false) => {
    for (let s = 0; s < 6; s++) { const e = validate(s, d); if (Object.keys(e).length) { go(s); setErrors(e); return; } }
    setBusy(true); setProblem(null); done.current = true;
    const { step: _step, cameras, invites, ...project } = d;
    try {
      const p = await send<ProjectFull>('post', '/projects', { ...project, org_id: org?.id, allow_duplicate, cameras: cameras.map(c => ({ name: c.name, source_type: c.source_type, location: c.location, work_zone: c.work_zone || null, ...(c.source_type === 'webcam' ? {} : { stream_url: c.stream_url.trim(), username: c.username || null, password: c.password || null }) })), invites: invites.map(i => ({ email: i.email.trim(), role: i.role })) });
      invalidate('/projects', '/dashboard', '/cameras', '/orgs/'); selectProject(p.id);
      if (p.invites_not_emailed?.length) sessionStorage.setItem('safesite_invites_unsent', p.invites_not_emailed.join(', '));
      navigate(`projects/${p.id}`, { created: 1 });
    } catch (e: any) {
      done.current = false; const detail = e?.response?.data?.detail;
      if (typeof detail === 'string' && detail.includes('project code')) { go(0); setErrors({ code: detail }); } else setProblem({ text: explain(e), duplicate: detail?.code === 'duplicate_name' });
    } finally { setBusy(false); }
  };
  const discard = async () => { done.current = true; await send('delete', '/projects/draft').catch(() => undefined); invalidate('/projects/draft'); dirty.current = false; setD(empty()); setReached(0); setErrors({}); setSaved(''); done.current = false; };

  const shared = { f: d as ProjectForm, set, errors };
  const row = (k: string, v: React.ReactNode) => <div key={k} className="grid grid-cols-[130px_minmax(0,1fr)] gap-3 py-1 sm:grid-cols-[190px_minmax(0,1fr)]"><dt className="text-soft">{k}</dt><dd className="break-words">{v || <span className="text-soft">Not specified</span>}</dd></div>;
  const cats = (ids: string[]) => ids.join(', ');
  return (
    <Page title="New project" back={{ href: href('projects'), label: 'Projects' }} lead={<span role="status">{saved === 'saving' ? 'Saving draft.' : saved === 'saved' ? 'Draft saved. You can leave and continue later.' : saved === 'failed' ? 'The draft could not be saved. Keep this page open.' : 'Your entries are saved as a draft while you type.'}</span>} actions={(dirty.current || reached > 0) && <Button kind="quiet" onClick={discard}>Start over</Button>}>
      <div ref={top} className="grid gap-5 lg:grid-cols-[220px_minmax(0,1fr)]">
        <nav aria-label="Registration steps">
          <p className="mb-2 font-medium lg:hidden">Step {d.step + 1} of 7: {STEPS[d.step]}</p>
          <div className="h-1.5 rounded-sm bg-line lg:hidden"><div className="h-1.5 rounded-sm bg-accent" style={{ width: `${(d.step + 1) / 7 * 100}%` }} /></div>
          <ol className="hidden lg:block">{STEPS.map((s, i) => <li key={s}><button type="button" disabled={i > reached} aria-current={i === d.step ? 'step' : undefined} onClick={() => jump(i)} className={cx('flex w-full items-center gap-3 rounded-md px-2.5 py-2 text-left', i === d.step ? 'bg-panel font-semibold shadow-card ring-1 ring-line' : i > reached ? 'text-soft' : 'hover:bg-panel')}><span className={cx('grid h-6 w-6 shrink-0 place-items-center rounded-full border text-[13px] font-semibold', i < reached || i === d.step ? 'border-accent bg-accent text-white' : 'border-line-strong')}>{i < d.step ? <Tick size={13} strokeWidth={3} aria-hidden="true" /> : i + 1}</span>{s}</button></li>)}</ol>
        </nav>
        <form className="panel" noValidate onSubmit={e => { e.preventDefault(); if (d.step === 6) void submit(); else next(); }}>
          <div className="p-4 sm:p-6"><h2 className="mb-4 hidden text-[21px] lg:block">{STEPS[d.step]}</h2>
            {d.step === 0 && <>{canAny('customers.view') && <Field label="Customer" optional hint="From your customer list. Its invoices and portal access then belong to this project." className="mb-4"><RefField to="customers" value={d.customer_id} onChange={(v, row) => set({ customer_id: v, ...(row && !d.organisation.client_name ? { organisation: { ...d.organisation, client_name: row.company || row.name } } : {}) })} /></Field>}<BasicFields {...shared} /></>}{d.step === 1 && <LocationFields {...shared} />}{d.step === 2 && <ConstructionFields {...shared} />}{d.step === 3 && <SafetyFields {...shared} />}
            {d.step === 4 && <CameraStep d={d} set={set} errors={errors} />}
            {d.step === 5 && <div className="space-y-4"><p className="text-soft">You become the project owner. Invited people get an email and join after they sign in with that address. You can also do this later.</p>
              {d.invites.map((v, i) => <div key={i} className="grid gap-2 sm:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)_auto] sm:items-start"><Field label="Email" error={errors[`inv${i}`]}><input type="email" value={v.email} onChange={e => set({ invites: d.invites.map((x, j) => j === i ? { ...x, email: e.target.value } : x) })} /></Field><Field label="Role"><select value={v.role} onChange={e => set({ invites: d.invites.map((x, j) => j === i ? { ...x, role: e.target.value } : x) })}>{meta?.roles.filter(r => r.id !== 'owner').map(r => <option key={r.id} value={r.id}>{r.label}</option>)}</select></Field><Button kind="quiet" className="sm:mt-[26px]" onClick={() => set({ invites: d.invites.filter((_, j) => j !== i) })}>Remove</Button></div>)}
              <Button onClick={() => set({ invites: [...d.invites, { email: '', role: 'site_engineer' }] })}>Invite a person</Button></div>}
            {d.step === 6 && <div className="space-y-5">{([[0, [row('Name', d.name), row('Code', d.code || 'Created automatically'), row('Type', d.project_type), row('Dates', `${day(d.start_date)} to ${day(d.expected_end_date)}`), row('Client', d.organisation.client_name), row('Contractor', d.organisation.contractor), row('Site contact', [d.organisation.contact_name, d.organisation.contact_phone, d.organisation.contact_email].filter(Boolean).join(', '))]],
              [1, [row('Address', [d.address.line, d.address.city, d.address.state, d.address.postal_code, d.address.country].filter(Boolean).join(', ')), row('Work zones', d.work_zones.join(', '))]],
              [2, [row('Phase', d.construction.phase), row('Workforce', d.construction.expected_workforce), row('Working hours', d.construction.working_hours)]],
              [3, [row('Required equipment', cats(d.safety.required_ppe)), row('Hazards', cats(d.safety.hazards)), row('Restricted areas', cats(d.safety.restricted_zones)), row('Emergency contacts', d.safety.emergency_contacts.map(c => `${c.name} ${c.phone}`).join(', ')), row('Inspections', `Every ${d.safety.inspection_frequency_days} days`)]],
              [4, [row('Cameras', d.cameras.map(c => c.name).join(', ') || 'None for now')]], [5, [row('Invitations', d.invites.map(i => `${i.email} (${meta?.roles.find(r => r.id === i.role)?.label})`).join(', ') || 'None for now')]]] as [number, React.ReactNode[]][]).map(([i, rows]) => <section key={i} className="border-b border-line pb-4 last:border-0 last:pb-0"><div className="flex items-center justify-between"><h3 className="text-[17px]">{STEPS[i]}</h3><Button kind="quiet" small onClick={() => go(i)}>Change</Button></div><dl>{rows}</dl></section>)}</div>}
            {problem && <Notice tone="error" className="mt-5">{problem.text} {problem.duplicate && <button type="button" onClick={() => submit(true)} className="font-semibold underline">Register it anyway</button>}</Notice>}
          </div>
          <div className="flex justify-between border-t border-line px-4 py-3 sm:px-6"><Button disabled={d.step === 0} onClick={() => go(d.step - 1)}>Back</Button><Button type="submit" kind="primary" busy={busy}>{d.step === 6 ? 'Create project' : d.step === 4 && !d.cameras.length || d.step === 5 && !d.invites.length ? 'Skip for now' : 'Continue'}</Button></div>
        </form>
      </div>
    </Page>);
}

const CameraStep: React.FC<{ d: Draft; set: (c: Partial<Draft>) => void; errors: Errors }> = ({ d, set, errors }) => {
  const [test, setTest] = useState<Record<number, { ok?: boolean; busy?: boolean; text: string }>>({});
  const up = (i: number, c: Partial<Cam>) => { set({ cameras: d.cameras.map((x, j) => j === i ? { ...x, ...c } : x) }); setTest(t => { const n = { ...t }; delete n[i]; return n; }); };
  const run = async (i: number, c: Cam) => {
    setTest(t => ({ ...t, [i]: { busy: true, text: 'Connecting.' } }));
    try { const r = await send('post', '/cameras/test', { source_type: c.source_type, stream_url: c.stream_url.trim(), username: c.username || null, password: c.password || null }); setTest(t => ({ ...t, [i]: r.ok ? { ok: true, text: `Connected: ${r.width} by ${r.height}.` } : { ok: false, text: r.error } })); } catch (e) { setTest(t => ({ ...t, [i]: { ok: false, text: explain(e) } })); }
  };
  return (
    <div className="space-y-4"><p className="text-soft">Optional. Cameras can be added at any time. Stream addresses and passwords are not kept in the draft.</p>
      {d.cameras.map((c, i) => <fieldset key={i} className="space-y-3 rounded-lg border border-line p-4"><legend className="px-1 font-medium">{c.name || `Camera ${i + 1}`}</legend>
        <div className="grid gap-3 sm:grid-cols-2"><Field label="Name" error={errors[`cam${i}name`]}><input value={c.name} onChange={e => up(i, { name: e.target.value })} /></Field><Field label="Type"><select value={c.source_type} onChange={e => up(i, { source_type: e.target.value as Cam['source_type'] })}><option value="webcam">Laptop, tablet or phone camera</option><option value="rtsp">IP camera or recorder (RTSP)</option><option value="http">IP camera (HTTP)</option></select></Field>
          <Field label="Location" optional><input value={c.location} onChange={e => up(i, { location: e.target.value })} /></Field>{d.work_zones.length > 0 && <Field label="Work zone" optional><select value={c.work_zone} onChange={e => up(i, { work_zone: e.target.value })}><option value="">Not specified</option>{d.work_zones.map(z => <option key={z}>{z}</option>)}</select></Field>}</div>
        {c.source_type !== 'webcam' && <><Field label="Stream address" error={errors[`cam${i}url`]}><input spellCheck={false} autoComplete="off" placeholder={c.source_type === 'rtsp' ? 'rtsp://203.0.113.10:554/stream1' : 'http://203.0.113.10/video.mjpg'} value={c.stream_url} onChange={e => up(i, { stream_url: e.target.value })} /></Field><div className="grid gap-3 sm:grid-cols-2"><Field label="User name" optional><input autoComplete="off" value={c.username} onChange={e => up(i, { username: e.target.value })} /></Field><Field label="Password" optional><input type="password" autoComplete="new-password" value={c.password} onChange={e => up(i, { password: e.target.value })} /></Field></div>
          <div className="flex flex-wrap items-center gap-3"><Button small busy={test[i]?.busy} disabled={!c.stream_url} onClick={() => run(i, c)}>Test connection</Button>{test[i] && <span role="status" className={cx('text-[14px]', test[i].ok ? 'text-ok' : test[i].busy ? 'text-soft' : 'text-critical')}>{test[i].text}</span>}</div></>}
        <Button kind="quiet" small onClick={() => set({ cameras: d.cameras.filter((_, j) => j !== i) })}>Remove this camera</Button></fieldset>)}
      <Button onClick={() => set({ cameras: [...d.cameras, { name: '', source_type: 'webcam', location: '', work_zone: '', stream_url: '', username: '', password: '' }] })}>Add a camera</Button></div>);
};
