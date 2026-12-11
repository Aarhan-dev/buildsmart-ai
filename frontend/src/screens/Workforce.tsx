import { useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { useOrg, useOrgUrl } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { explain, invalidate, send, useApi } from '../lib/data';
import { addDays, day, plural, todayIso } from '../lib/format';
import { href, navigate, useRoute } from '../lib/router';
import { ProjectField } from '../records/RecordForm';
import { RecordList, useTabs } from '../records/RecordList';
import { Avatar, Button, cx, Empty, LinkButton, Loading, Notice, Page, Tabs, toast } from '../ui/kit';

interface CrewRow { employee_id: number; name: string; code: string; duty: string; on_leave: boolean; status: string | null; hours: number | null; note: string }
const STATUS: [string, string, string][] = [['present', 'Present', 'bg-ok text-white'], ['half_day', 'Half day', 'bg-[#d39b00] text-plate'], ['absent', 'Absent', 'bg-critical text-white'], ['leave', 'Leave', 'bg-soft text-white']];

/** One sheet for the whole crew: tap a status per person and save once. */
const Crew = () => {
  const url = useOrgUrl(); const { project, projects } = useSafety(); const { query } = useRoute();
  const on = query.get('day') || todayIso(); const pid = Number(query.get('project')) || project?.id || (projects.length === 1 ? projects[0].id : null);
  const { data, error, loading, reload } = useApi<{ rows: CrewRow[]; can_edit: boolean }>(pid ? url(`crew?project_id=${pid}&day=${on}`) : null);
  const [rows, setRows] = useState<CrewRow[]>([]); const [busy, setBusy] = useState(false); const [touched, setTouched] = useState(false);
  useEffect(() => { if (data) { setRows(data.rows); setTouched(false); } }, [data]);
  const go = (c: object) => navigate('workforce/crew', { day: on, project: pid, ...c }, true);
  const put = (id: number, c: Partial<CrewRow>) => { setTouched(true); setRows(r => r.map(x => x.employee_id === id ? { ...x, ...c } : x)); };
  const set = (r: CrewRow, status: string) => put(r.employee_id, { status, hours: status === 'present' ? r.hours && r.hours > 4 ? r.hours : 8 : status === 'half_day' ? 4 : null });
  const marked = rows.filter(r => r.status); const count = (s: string) => rows.filter(r => r.status === s).length;
  const save = async () => { setBusy(true); try { await send('put', url('crew')!, { project_id: pid, day: on, rows: marked.map(r => ({ employee_id: r.employee_id, status: r.status, hours: r.hours, note: r.note ?? '' })) }); invalidate('/orgs/'); toast(`Attendance saved for ${day(on)}.`); } catch (e) { toast(explain(e), 'error'); } finally { setBusy(false); } };
  return (
    <div className="panel">
      <div className="flex flex-wrap items-center gap-2 border-b border-line p-3"><ProjectField aria-label="Project" required value={pid} onChange={p => go({ project: p })} className="!w-auto max-w-[260px]" />
        <span className="flex items-center"><button type="button" aria-label="Previous day" onClick={() => go({ day: addDays(on, -1) })} className="btn btn-plain rounded-r-none !px-2"><ChevronLeft size={17} /></button><input type="date" aria-label="Day" max={todayIso()} value={on} onChange={e => e.target.value && go({ day: e.target.value })} className="field !w-[150px] !rounded-none !border-x-0" /><button type="button" aria-label="Next day" disabled={on >= todayIso()} onClick={() => go({ day: addDays(on, 1) })} className="btn btn-plain rounded-l-none !px-2"><ChevronRight size={17} /></button></span>
        {data?.can_edit && rows.length > 0 && <Button onClick={() => { setTouched(true); setRows(r => r.map(x => x.status || x.on_leave ? x : { ...x, status: 'present', hours: 8 })); }}>Mark the rest present</Button>}
        {rows.length > 0 && <p className="ml-auto text-[14px] text-soft">{count('present') + count('half_day')} of {rows.length} on site{count('absent') ? `, ${count('absent')} absent` : ''}</p>}</div>
      {error && <div className="p-4"><Notice tone="error" onRetry={reload}>{error}</Notice></div>}
      {!pid ? <Empty title="Choose a project">Attendance is kept per project and day.</Empty> : loading ? <div className="px-4"><Loading /></div> : rows.length ? <>
        <ul>{rows.map(r => <li key={r.employee_id} className="flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-line px-4 py-2.5 first:border-t-0"><a href={href(`workforce/${r.employee_id}`)} className="flex min-w-[190px] flex-1 items-center gap-3"><Avatar name={r.name} size={34} /><span className="min-w-0"><span className="block truncate font-medium">{r.name}</span><span className="block truncate text-[13.5px] text-soft">{[r.duty, r.code].filter(Boolean).join(', ')}{r.on_leave && ' (on leave)'}</span></span></a>
          <span role="radiogroup" aria-label={`Attendance of ${r.name}`} className="flex overflow-hidden rounded-md border border-line-strong">{STATUS.map(([s, label, look]) => <button key={s} type="button" role="radio" aria-checked={r.status === s} disabled={!data?.can_edit} onClick={() => set(r, s)} className={cx('border-l border-line px-2.5 py-1.5 text-[14px] font-medium first:border-l-0', r.status === s ? look : 'bg-panel text-soft enabled:hover:bg-page')}>{label}</button>)}</span>
          <label className="flex items-center gap-1.5 text-[14px] text-soft"><input type="number" aria-label={`Hours of ${r.name}`} min={0} max={24} step="0.5" disabled={!data?.can_edit || !r.status || ['absent', 'leave'].includes(r.status)} value={r.hours ?? ''} onChange={e => put(r.employee_id, { hours: e.target.value === '' ? null : Number(e.target.value) })} className="field tabular !min-h-[34px] !w-[68px] !py-1" />hours</label>
          <input aria-label={`Note about ${r.name}`} placeholder="Note" maxLength={200} disabled={!data?.can_edit || !r.status} value={r.note ?? ''} onChange={e => put(r.employee_id, { note: e.target.value })} className="field !min-h-[34px] !w-full !py-1 lg:!w-[180px]" /></li>)}</ul>
        {data?.can_edit && <div className="sticky bottom-0 flex items-center justify-end gap-4 rounded-b-lg border-t border-line bg-panel px-4 py-3"><span className="text-[14px] text-soft">{touched ? 'Not saved yet' : marked.length ? `${plural(marked.length, 'person', 'people')} recorded` : ''}</span><Button kind="primary" busy={busy} disabled={!touched || !marked.length} onClick={save}>Save attendance</Button></div>}
      </> : !error && <Empty title="Nobody is assigned on this day" action={<LinkButton kind="primary" href={href('workforce/assignments')}>Assign people</LinkButton>}>People appear here from the first to the last day of their assignment to the project.</Empty>}
    </div>);
};

export default function WorkforceScreen() {
  const { path, query } = useRoute(); const { canAny } = useOrg(); const { project } = useSafety(); const full = canAny('workforce.view');
  const tabs: [string, string][] = full ? [['list', 'Employees'], ['crew', 'Daily attendance'], ['assignments', 'Assignments'], ['attendance', 'Attendance history']] : [['attendance', 'Attendance'], ['assignments', 'Schedule'], ['list', 'My details']];
  const { tab, id } = useTabs(path, query, tabs.map(t => t[0]));
  // `workforce/12` is an employee, whichever tab comes first.
  const at = full || path[1] === tab || !id ? tab : 'list';
  return (
    <Page title={full ? 'Workforce' : 'My attendance'} lead={full ? project?.name ?? 'Employees, crews and certificates' : undefined} tabs={<Tabs value={at} items={tabs.map(([t, label]) => ({ id: t, label, href: href(`workforce/${t}`) }))} />}>
      {at === 'list' && <RecordList kind="employees" list="workforce/list" id={id} />}{at === 'crew' && <Crew />}{at === 'assignments' && <RecordList kind="assignments" list="workforce/assignments" id={id} />}{at === 'attendance' && <RecordList kind="attendance" list="workforce/attendance" id={id} />}
    </Page>);
}
