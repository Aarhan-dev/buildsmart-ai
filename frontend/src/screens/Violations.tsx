import { useState } from 'react';
import { useSafety } from '../app/SafetyContext';
import { explain, invalidate, send, useApi } from '../lib/data';
import { day, dayTime } from '../lib/format';
import { href, navigate, useRoute } from '../lib/router';
import type { Camera, Severity, Violation } from '../lib/types';
import { Evidence } from '../ui/evidence';
import { Button, Dialog, Empty, Field, Loading, Notice, Page, Pager, SEVERITY_LABEL, SeverityTag, STATUS_LABEL, StatusTag } from '../ui/kit';

export const SOURCE: Record<string, string> = { live: 'Webcam', cctv: 'CCTV', video: 'Video', photo: 'Photo', manual: 'Reported' };
const FILTERS = ['status', 'severity', 'category', 'source', 'camera_id', 'work_zone', 'assigned_to', 'overdue', 'search', 'date_from', 'date_to', 'sort', 'skip'];

export default function ViolationsScreen() {
  const { project, projects, meta, can } = useSafety();
  const { query } = useRoute();
  const q = Object.fromEntries(FILTERS.map(k => [k, query.get(k) || ''])) as Record<string, string>;
  const set = (changes: Record<string, string | number | null>) => navigate('violations', { ...q, skip: null, ...changes }, true);
  const params = new URLSearchParams({ limit: '25' });
  if (project) params.set('project_id', String(project.id));
  FILTERS.forEach(k => { if (q[k]) params.set(k, k === 'overdue' ? 'true' : q[k]); });
  const { data, error, loading, reload } = useApi<{ total: number; items: Violation[] }>(`/violations?${params}`);
  const { data: cameras } = useApi<Camera[]>(can('cameras.view', project?.id) && projects.length ? `/cameras${project ? `?project_id=${project.id}` : ''}` : null);
  const [text, setText] = useState(q.search);
  const [more, setMore] = useState(() => ['source', 'camera_id', 'work_zone', 'assigned_to', 'overdue', 'date_from', 'date_to'].some(k => q[k]));
  const zones = [...new Set((project ? [project] : projects).flatMap(p => p.work_zones))];
  const active = FILTERS.some(k => q[k] && !['sort', 'skip'].includes(k));
  const pick = (k: string, label: string, options: [string, string][]) => (
    <select aria-label={label} value={q[k]} onChange={e => set({ [k]: e.target.value })} className="field w-[calc(50%-4px)] sm:w-auto sm:max-w-[200px]"><option value="">{label}</option>{options.map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select>);

  return (
    <Page wide title="Violations" lead={data && `${data.total} ${active ? 'match these filters' : 'recorded'}${project ? ` in ${project.name}` : ''}`} actions={can('violations.report', project?.id) && <Button kind="primary" onClick={() => set({ report: 1 })}>Report a violation</Button>}>
      <div className="panel">
        <div className="flex flex-wrap items-center gap-2 border-b border-line p-3">
          <form role="search" onSubmit={e => { e.preventDefault(); set({ search: text }); }} className="w-full sm:w-56"><input aria-label="Search" type="search" placeholder="Search or enter a number" value={text} onChange={e => { setText(e.target.value); if (!e.target.value) set({ search: null }); }} className="field" /></form>
          {pick('status', 'Any status', [['open', 'All open'], ...Object.entries(STATUS_LABEL)])}
          {pick('severity', 'Any severity', (['critical', 'high', 'medium', 'low'] as Severity[]).map(s => [s, SEVERITY_LABEL[s]]))}
          {pick('category', 'Any type', (meta?.categories ?? []).map(c => [c.id, c.label]))}
          <Button kind="quiet" small aria-expanded={more} onClick={() => setMore(v => !v)}>{more ? 'Fewer filters' : 'More filters'}</Button>
          <span className="flex w-full items-center justify-between gap-2 sm:ml-auto sm:w-auto">{active && <Button kind="quiet" small onClick={() => { setText(''); navigate('violations', undefined, true); }}>Clear filters</Button>}
            <select aria-label="Sort" value={q.sort || 'newest'} onChange={e => set({ sort: e.target.value })} className="field sm:w-auto"><option value="newest">Newest first</option><option value="oldest">Oldest first</option><option value="severity">Most severe first</option><option value="due">Due date</option></select></span>
          {more && <div className="flex w-full flex-wrap items-center gap-2 border-t border-line pt-2.5">
          {pick('source', 'Any source', Object.entries(SOURCE))}
          {!!cameras?.length && pick('camera_id', 'Any camera', cameras.map(c => [String(c.id), c.name]))}
          {!!zones.length && pick('work_zone', 'Any work zone', zones.map(z => [z, z]))}
          {pick('assigned_to', 'Anyone responsible', [['me', 'Assigned to me']])}
          <label className="flex items-center gap-1.5 text-[14px] text-soft">From <input type="date" value={q.date_from} onChange={e => set({ date_from: e.target.value })} className="field w-auto" /></label>
          <label className="flex items-center gap-1.5 text-[14px] text-soft">to <input type="date" value={q.date_to} onChange={e => set({ date_to: e.target.value })} className="field w-auto" /></label>
          <label className="flex items-center gap-2"><input type="checkbox" checked={!!q.overdue} onChange={e => set({ overdue: e.target.checked ? 1 : null })} className="h-4 w-4 accent-accent" />Overdue</label>
          </div>}
        </div>
        {error && <div className="p-4"><Notice tone="error" onRetry={reload}>{error}</Notice></div>}
        {loading ? <div className="px-5"><Loading /></div> : data && (data.items.length ? (
          <>
            <div className="hidden overflow-x-auto lg:block"><table className="datatable">
              <thead><tr><th><span className="sr-only">Evidence</span></th><th>Violation</th><th>Severity</th><th>Status</th><th>Where</th><th>Responsible</th><th>First seen</th></tr></thead>
              <tbody>{data.items.map(v => (
                <tr key={v.id} onClick={e => { if (!(e.target as HTMLElement).closest('a')) navigate(`violations/${v.id}`); }} className="cursor-pointer hover:bg-sunken">
                  <td className="w-[88px]"><Evidence thumb src={v.evidence_url} boxes={v.boxes} severity={v.severity} label={v.label} className="h-12 w-[68px] rounded-sm" /></td>
                  <td><a href={href(`violations/${v.id}`)} className="font-semibold text-accent hover:underline">{v.label}</a><span className="block text-[13.5px] text-soft">#{v.id}, {SOURCE[v.source].toLowerCase()}{v.confidence !== null && `, ${Math.round(v.confidence * 100)}% confidence`}</span></td>
                  <td><SeverityTag value={v.severity} /></td><td><StatusTag value={v.status} overdue={v.overdue} />{v.escalated && <span className="block text-[13.5px] font-semibold text-critical">Escalated</span>}</td>
                  <td>{v.camera_name || v.work_zone || 'Not specified'}<span className="block text-[13.5px] text-soft">{!project ? v.project_name : v.camera_name ? v.work_zone : ''}</span></td>
                  <td>{v.assignee || <span className="text-soft">Nobody</span>}{v.due_date && <span className="block text-[13.5px] text-soft">Due {day(v.due_date)}</span>}</td><td className="whitespace-nowrap">{dayTime(v.first_seen_at)}</td>
                </tr>))}</tbody></table></div>
            <ul className="lg:hidden">{data.items.map(v => <li key={v.id} className="border-t border-line first:border-t-0"><a href={href(`violations/${v.id}`)} className="flex gap-3 px-4 py-3"><Evidence thumb src={v.evidence_url} boxes={v.boxes} severity={v.severity} label={v.label} className="h-16 w-20 shrink-0 rounded-sm" /><span className="min-w-0 flex-1"><span className="flex items-start justify-between gap-2"><strong className="font-semibold">{v.label}</strong><SeverityTag value={v.severity} /></span><StatusTag value={v.status} overdue={v.overdue} /><span className="block truncate text-[13.5px] text-soft">{[v.camera_name || v.work_zone, dayTime(v.first_seen_at)].filter(Boolean).join(', ')}</span></span></a></li>)}</ul>
            <Pager skip={Number(q.skip) || 0} limit={25} total={data.total} onChange={s => set({ skip: s || null })} />
          </>
        ) : <Empty title={active ? 'No violation matches these filters' : 'No violations recorded'}>{active ? 'Try a wider date range or clear the filters.' : 'Findings from cameras, photos and videos appear here, along with anything your team reports.'}</Empty>)}
      </div>
      {query.get('report') && <ReportDialog onClose={() => set({})} />}
    </Page>
  );
}

const ReportDialog: React.FC<{ onClose: () => void }> = ({ onClose }) => {
  const { meta, project, withCap } = useSafety();
  const options = withCap('violations.report');
  const [f, setF] = useState({ project_id: String(project?.id ?? options[0]?.id ?? ''), category: '', severity: '', work_zone: '', description: '' });
  const [photo, setPhoto] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<any>) => setF(v => ({ ...v, [k]: e.target.value, ...(k === 'category' ? { severity: meta?.categories.find(c => c.id === e.target.value)?.severity ?? v.severity } : {}), ...(k === 'project_id' ? { work_zone: '' } : {}) }));
  const zones = options.find(p => String(p.id) === f.project_id)?.work_zones ?? [];
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError('');
    const body = new FormData();
    Object.entries(f).forEach(([k, v]) => { if (v) body.append(k, v); });
    if (photo) body.append('photo', photo);
    try { const v = await send<Violation>('post', '/violations', body); invalidate('/violations', '/dashboard', '/projects', '/reports'); navigate(`violations/${v.id}`); } catch (err) { setError(explain(err)); setBusy(false); }
  };
  return (
    <Dialog title="Report a violation" onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        {options.length > 1 && <Field label="Project"><select required value={f.project_id} onChange={set('project_id')}>{options.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></Field>}
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="What did you see?"><select required value={f.category} onChange={set('category')}><option value="">Choose a type</option>{meta?.categories.map(c => <option key={c.id} value={c.id}>{c.label}</option>)}</select></Field>
          <Field label="Severity"><select required value={f.severity} onChange={set('severity')}><option value="">Choose</option>{(['critical', 'high', 'medium', 'low'] as Severity[]).map(s => <option key={s} value={s}>{SEVERITY_LABEL[s]}</option>)}</select></Field>
        </div>
        {zones.length > 0 && <Field label="Work zone" optional><select value={f.work_zone} onChange={set('work_zone')}><option value="">Not specified</option>{zones.map(z => <option key={z}>{z}</option>)}</select></Field>}
        <Field label="Description" hint="Where exactly, and what makes it unsafe?"><textarea required minLength={3} rows={3} value={f.description} onChange={set('description')} /></Field>
        <Field label="Photo" optional hint={`JPG, PNG or WebP up to ${meta?.limits.image_mb ?? 15} MB.`}><input type="file" accept="image/jpeg,image/png,image/webp" capture="environment" onChange={e => setPhoto(e.target.files?.[0] ?? null)} /></Field>
        {error && <Notice tone="error">{error}</Notice>}
        <div className="flex justify-end gap-2"><Button onClick={onClose}>Cancel</Button><Button type="submit" kind="primary" busy={busy}>Send report</Button></div>
      </form>
    </Dialog>
  );
};
