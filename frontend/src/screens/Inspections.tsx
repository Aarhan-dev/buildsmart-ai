import { useState } from 'react';
import { useSafety } from '../app/SafetyContext';
import { explain, invalidate, send, useApi } from '../lib/data';
import { day, dayTime } from '../lib/format';
import { href, navigate } from '../lib/router';
import type { Inspection, Member, Meta } from '../lib/types';
import { Button, cx, Dialog, Empty, Field, Loading, Notice, Page } from '../ui/kit';

const CHECKLIST = ['Protective equipment worn in all work areas', 'Edges and openings protected', 'Scaffolds tagged and in date', 'Ladders secured', 'Access routes clear', 'Electrical panels closed and dry', 'Fire extinguishers reachable', 'Restricted zones marked'];

export default function InspectionsScreen({ id }: { id?: number }) {
  const { project, can, withCap } = useSafety();
  const { data, error, loading, reload } = useApi<Inspection[]>(`/inspections${project ? `?project_id=${project.id}` : ''}`);
  const [creating, setCreating] = useState(false);
  const open = data?.find(i => i.id === id);
  if (id && data) return open ? <Sheet i={open} key={open.id + open.status} /> : <Page title="Inspection" back={{ href: href('inspections'), label: 'Inspections' }}><Notice tone="error">This inspection was not found in the selected project.</Notice></Page>;
  const groups: [string, Inspection[]][] = data ? [['Scheduled', data.filter(i => i.status === 'scheduled').reverse()], ['Finished', data.filter(i => i.status !== 'scheduled')]] : [];
  return (
    <Page title="Inspections" lead="Planned walk-rounds with a checklist." actions={withCap('inspections.manage').length > 0 && can('inspections.manage', project?.id) && <Button kind="primary" onClick={() => setCreating(true)}>Schedule an inspection</Button>}>
      {error && <Notice tone="error" onRetry={reload}>{error}</Notice>}{loading && <Loading />}
      {data && !data.length && <div className="panel"><Empty title="No inspections yet" action={can('inspections.manage', project?.id) && <Button kind="primary" onClick={() => setCreating(true)}>Schedule an inspection</Button>}>Plan a regular check, assign it to someone and keep the result on file.</Empty></div>}
      {groups.filter(([, l]) => l.length).map(([title, list]) => <section key={title} className="mb-6"><h2 className="mb-2 text-[17px]">{title}</h2><ul className="panel">{list.map(i => <li key={i.id} className="border-t border-line first:border-t-0"><a href={href(`inspections/${i.id}`)} className="flex flex-wrap items-center justify-between gap-x-6 gap-y-0.5 px-4 py-3 hover:bg-sunken sm:px-5"><span className="min-w-0 flex-1"><span className="font-semibold text-accent">{i.title}</span><span className="block text-[14px] text-soft">{[!project && i.project_name, i.work_zone, i.assignee ?? 'Not assigned'].filter(Boolean).join(', ')}</span></span><span className="text-right text-[14.5px]">{i.status === 'completed' ? <>{i.failed ? <strong className="font-semibold text-critical">{i.failed} failed</strong> : <strong className="font-semibold text-ok">All passed</strong>}<span className="block text-[14px] text-soft">{day(i.completed_at)}</span></> : i.status === 'cancelled' ? <span className="text-soft">Cancelled</span> : <span className={cx(i.overdue && 'font-semibold text-critical')}>{i.overdue && 'Overdue: '}{day(i.scheduled_for)}</span>}</span></a></li>)}</ul></section>)}
      {creating && <Schedule onClose={() => setCreating(false)} />}
    </Page>);
}

const Schedule: React.FC<{ onClose: () => void }> = ({ onClose }) => {
  const { project, withCap, meta } = useSafety();
  const options = withCap('inspections.manage');
  const [f, setF] = useState({ project_id: String(project?.id ?? options[0]?.id), title: 'Weekly safety walk', work_zone: '', date: new Date(Date.now() + 86400000).toLocaleDateString('sv'), assigned_to: '', list: CHECKLIST.join('\n') });
  const { data: team } = useApi<{ members: Member[] }>(`/projects/${f.project_id}/members`);
  const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<any>) => setF(x => ({ ...x, [k]: e.target.value }));
  const able = (m: Member) => (meta as Meta)?.roles.find(r => r.id === m.role)?.capabilities.includes('inspections.perform');
  const save = async (e: React.FormEvent) => { e.preventDefault(); setBusy(true); setError(''); try { await send('post', '/inspections', { project_id: Number(f.project_id), title: f.title, work_zone: f.work_zone || null, scheduled_for: new Date(`${f.date}T09:00:00`).toISOString(), assigned_to: f.assigned_to ? Number(f.assigned_to) : null, checklist: f.list.split('\n').map(s => s.trim()).filter(Boolean) }); invalidate('/inspections', '/dashboard'); onClose(); } catch (err) { setError(explain(err)); setBusy(false); } };
  return <Dialog title="Schedule an inspection" onClose={onClose}><form onSubmit={save} className="space-y-4">
    {options.length > 1 && <Field label="Project"><select value={f.project_id} onChange={set('project_id')}>{options.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></Field>}
    <Field label="Title"><input required minLength={2} maxLength={200} value={f.title} onChange={set('title')} /></Field>
    <div className="grid gap-4 sm:grid-cols-2"><Field label="Date"><input type="date" required value={f.date} onChange={set('date')} /></Field><Field label="Work zone" optional><select value={f.work_zone} onChange={set('work_zone')}><option value="">Whole site</option>{options.find(p => String(p.id) === f.project_id)?.work_zones.map(z => <option key={z}>{z}</option>)}</select></Field></div>
    <Field label="Carried out by" optional><select value={f.assigned_to} onChange={set('assigned_to')}><option value="">Not assigned</option>{team?.members.filter(able).map(m => <option key={m.user_id} value={m.user_id}>{m.name}</option>)}</select></Field>
    <Field label="Checklist" hint="One item per line."><textarea required rows={8} value={f.list} onChange={set('list')} /></Field>{error && <Notice tone="error">{error}</Notice>}
    <div className="flex justify-end gap-2"><Button onClick={onClose}>Cancel</Button><Button type="submit" kind="primary" busy={busy}>Schedule</Button></div></form></Dialog>;
};

const ANSWERS = [['pass', 'Pass'], ['fail', 'Fail'], ['na', 'Not applicable']] as const;
const Sheet: React.FC<{ i: Inspection }> = ({ i }) => {
  const { can } = useSafety();
  const [list, setList] = useState(i.checklist); const [summary, setSummary] = useState(i.summary ?? ''); const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  const editable = i.status === 'scheduled' && can('inspections.perform', i.project_id);
  const up = (k: number, c: Partial<(typeof list)[number]>) => setList(l => l.map((x, j) => j === k ? { ...x, ...c } : x));
  const act = async (path: string, body?: unknown) => { setBusy(true); setError(''); try { await send('post', `/inspections/${i.id}/${path}`, body); invalidate('/inspections', '/dashboard', '/reports'); if (path === 'cancel') navigate('inspections'); } catch (e) { setError(explain(e)); } finally { setBusy(false); } };
  const left = list.filter(c => !c.result).length;
  return (
    <Page title={i.title} back={{ href: href('inspections'), label: 'Inspections' }} lead={[i.project_name, i.work_zone, i.status === 'completed' ? `completed by ${i.completed_by}, ${dayTime(i.completed_at)}` : `${day(i.scheduled_for)}, ${i.assignee ?? 'not assigned'}`].filter(Boolean).join(', ')} actions={i.status === 'scheduled' && can('inspections.manage', i.project_id) && <Button disabled={busy} onClick={() => act('cancel')}>Cancel inspection</Button>}>
      <div className="panel max-w-[860px]"><ol>{list.map((c, k) => <li key={k} className="border-t border-line px-4 py-3.5 first:border-t-0 sm:px-5"><div className="flex flex-wrap items-center justify-between gap-3"><span className="min-w-0 flex-1 basis-60 font-medium">{c.text}</span>{editable ? <span role="radiogroup" aria-label={c.text} className="flex rounded border border-line-strong">{ANSWERS.map(([v, t]) => <button key={v} type="button" role="radio" aria-checked={c.result === v} onClick={() => up(k, { result: v })} className={cx('border-l border-line-strong px-3 py-1.5 text-[14.5px] first:border-l-0', c.result === v ? (v === 'fail' ? 'bg-critical text-white' : v === 'pass' ? 'bg-ok text-white' : 'bg-low text-white') : 'hover:bg-sunken')}>{t}</button>)}</span> : <span className={cx('font-semibold', c.result === 'fail' ? 'text-critical' : c.result === 'pass' ? 'text-ok' : 'text-soft')}>{ANSWERS.find(a => a[0] === c.result)?.[1] ?? 'Not checked'}</span>}</div>
        {editable && c.result === 'fail' && <input aria-label={`Note for ${c.text}`} placeholder="What is wrong?" value={c.note} onChange={e => up(k, { note: e.target.value })} className="field mt-2" />}{!editable && c.note && <p className="mt-1 text-soft">{c.note}</p>}</li>)}</ol>
        <div className="space-y-3 border-t border-line p-4 sm:p-5">{editable ? <><Field label="Summary" optional><textarea rows={3} value={summary} onChange={e => setSummary(e.target.value)} /></Field>{error && <Notice tone="error">{error}</Notice>}<div className="flex flex-wrap items-center justify-between gap-3"><a href={href('violations', { report: 1 })} className="font-medium text-accent hover:underline">Report a violation</a><span className="flex items-center gap-3"><span className="text-soft">{left ? `${left} left to answer` : 'All answered'}</span><Button kind="primary" busy={busy} disabled={left > 0} onClick={() => act('complete', { checklist: list, summary })}>Complete inspection</Button></span></div></> : i.summary ? <p className="whitespace-pre-line">{i.summary}</p> : <p className="text-soft">{i.status === 'cancelled' ? 'This inspection was cancelled.' : i.status === 'completed' ? 'No summary was written.' : 'Your role cannot complete inspections.'}</p>}</div></div>
    </Page>);
};
