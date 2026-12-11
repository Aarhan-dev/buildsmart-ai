import React, { useMemo, useState } from 'react';
import { Plus } from 'lucide-react';
import { useOrg, useOrgUrl } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { explain, send, useApi } from '../lib/data';
import { addDays, daysBetween, due, shortDay, todayIso, utc } from '../lib/format';
import { href, navigate, useRoute } from '../lib/router';
import { levelTone, TASK_STATUS } from '../records/kinds';
import type { Row } from '../records/kinds';
import { RecordDrawer } from '../records/RecordDrawer';
import { RecordForm, refreshRecords } from '../records/RecordForm';
import { RecordList, useTabs } from '../records/RecordList';
import { Avatar, Button, cx, Empty, Loading, Notice, Page, Progress, Tabs, Tag, toast } from '../ui/kit';

interface List { items: Row[]; total: number; can_create: boolean; create_in: number[] }
const useAll = (extra = '') => { const url = useOrgUrl(); const { project } = useSafety(); return useApi<List>(url(`records/tasks?size=200&sort=due_on${extra}${project ? `&project_id=${project.id}` : ''}`)); };

/** Cards move between columns by dragging, or from the open task. The server decides what is allowed. */
const Board: React.FC<{ id?: number }> = ({ id }) => {
  const { project } = useSafety(); const url = useOrgUrl(); const { query } = useRoute();
  const { data, error, loading, reload } = useAll();
  const [drag, setDrag] = useState<Row | null>(null); const [over, setOver] = useState(''); const [moved, setMoved] = useState<Record<number, string>>({});
  const move = async (t: Row, status: string) => {
    if (t.status === status) return;
    setMoved(m => ({ ...m, [t.id]: status }));
    try { await send('patch', url(`records/tasks/${t.id}`)!, { status, ...(status === 'done' ? { progress: 100 } : {}) }); refreshRecords(); } catch (e) { toast(explain(e), 'error'); }
    setMoved(m => { const { [t.id]: _, ...rest } = m; return rest; });
  };
  if (error) return <Notice tone="error" onRetry={reload}>{error}</Notice>;
  if (loading || !data) return <Loading />;
  const recent = addDays(todayIso(), -30);
  return <>
    <div className="scroll-thin -mx-4 overflow-x-auto px-4 pb-3 sm:-mx-7 sm:px-7"><div className="grid min-w-[920px] grid-cols-5 gap-3">{TASK_STATUS.map(([s, label]) => {
      const cards = data.items.filter(t => (moved[t.id] ?? t.status) === s && (s !== 'done' || (t.done_at ?? t.updated_at ?? '9') >= recent));
      return <section key={s} aria-label={label} onDragOver={e => { if (drag) { e.preventDefault(); setOver(s); } }} onDragLeave={() => setOver(o => o === s ? '' : o)} onDrop={e => { e.preventDefault(); if (drag) void move(drag, s); setDrag(null); setOver(''); }} className={cx('flex min-h-[320px] flex-col rounded-xl p-2 transition-colors', over === s ? 'bg-tint ring-2 ring-accent/40' : 'bg-low-tint/70')}>
        <h2 className="flex items-center justify-between px-2 pb-2 pt-1 text-[15.5px]">{label}<span className="tabular text-[13.5px] font-medium text-soft">{cards.length}</span></h2>
        <ul className="space-y-2">{cards.map(t => <li key={t.id} draggable={t.can_edit} onDragStart={e => { setDrag(t); e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', t.title); }} onDragEnd={() => { setDrag(null); setOver(''); }} className={cx(t.can_edit && 'cursor-grab active:cursor-grabbing', drag?.id === t.id && 'opacity-40')}>
          <a href={href(`tasks/board/${t.id}`)} draggable={false} className="block rounded-lg border border-line bg-panel p-3 shadow-card transition-shadow hover:border-line-strong hover:shadow-pop">
            <span className="block font-medium leading-snug">{t.title}</span><span className="mt-0.5 block truncate text-[13.5px] text-soft">{[!project && t.project_name, t.work_zone].filter(Boolean).join(', ') || t.milestone_name}</span>
            {t.progress > 0 && t.status !== 'done' && <span className="mt-2 block"><Progress thin value={t.progress} /></span>}
            <span className="mt-2.5 flex flex-wrap items-center gap-x-2 gap-y-1.5">{['critical', 'high'].includes(t.priority) && <Tag tone={levelTone[t.priority]}>{t.priority === 'critical' ? 'Critical' : 'High'}</Tag>}{t.waiting_for?.length > 0 && <Tag>Waiting</Tag>}{t.due_on && s !== 'done' && <span className={cx('text-[13.5px]', t.overdue ? 'font-semibold text-critical' : 'text-soft')}>{t.status !== 'done' || t.due_on >= todayIso() ? due(t.due_on) : shortDay(t.due_on)}</span>}<span className="ml-auto shrink-0">{(t.assignee_name || t.employee_name || t.contractor_name) && <span title={t.assignee_name || t.employee_name || t.contractor_name}><Avatar name={t.assignee_name || t.employee_name || t.contractor_name} size={24} /></span>}</span></span>
          </a></li>)}
          {!cards.length && <li className="px-2 py-5 text-center text-[14px] text-soft">{s === 'done' ? 'Nothing finished in the last 30 days' : 'Empty'}</li>}</ul>
      </section>; })}</div></div>
    {data.total > 200 && <p className="mt-2 text-[14px] text-soft">The board shows the first 200 tasks by due date. Choose a project or use the list to see the rest.</p>}
    {id !== undefined && <RecordDrawer key={id} kind="tasks" id={id} onClose={() => navigate('tasks/board', Object.fromEntries(query))} />}
  </>;
};

const ROW = 38;
/** Tasks on a time axis, grouped by milestone, with the order they depend on each other. */
const Timeline: React.FC<{ id?: number }> = ({ id }) => {
  const { project } = useSafety(); const url = useOrgUrl(); const [zoom, setZoom] = useState<'week' | 'month'>('week');
  const { data, error, loading, reload } = useAll();
  const marks = useApi<{ items: Row[] }>(url(`records/milestones?size=200&sort=due_on${project ? `&project_id=${project.id}` : ''}`));
  const plan = useMemo(() => {
    const tasks = (data?.items ?? []).filter(t => t.start_on || t.due_on).map(t => { const b = t.due_on ?? addDays(t.start_on, 7); const a = t.start_on ?? addDays(b, -3); return { t, a, b }; });
    const stones = marks.data?.items ?? [];
    const all = [...tasks.flatMap(x => [x.a, x.b]), ...stones.map(m => m.due_on), todayIso()].sort();
    if (!tasks.length && !stones.length) return null;
    const from = addDays(all[0], -5); const days = Math.max(42, daysBetween(from, all[all.length - 1]) + 12);
    const rows: ({ kind: 'head'; label: string; stone?: Row } | { kind: 'task'; t: Row; a: string; b: string })[] = [];
    const groups = new Map<string, typeof tasks>(); tasks.forEach(x => { const k = String(x.t.milestone_id ?? `p${project ? '' : x.t.project_id}`); groups.set(k, [...(groups.get(k) ?? []), x]); });
    [...stones.map(m => [String(m.id), project ? m.name : `${m.project_name}: ${m.name}`, m] as const), ...[...groups.keys()].filter(k => k.startsWith('p')).map(k => [k, project ? 'Without a milestone' : groups.get(k)![0].t.project_name as string, undefined] as const)]
      .forEach(([k, label, stone]) => { rows.push({ kind: 'head', label, stone: stone as Row | undefined }); (groups.get(k) ?? []).sort((x, y) => x.a.localeCompare(y.a)).forEach(x => rows.push({ kind: 'task', ...x })); });
    return { from, days, rows, skipped: (data?.items.length ?? 0) - tasks.length };
  }, [data, marks.data, project]);
  if (error) return <Notice tone="error" onRetry={reload}>{error}</Notice>;
  if (loading || !data) return <Loading />;
  if (!plan) return <div className="panel"><Empty title="Nothing to draw yet">Give tasks a start and a due date, or add milestones, and they appear on this timeline.</Empty></div>;
  const px = zoom === 'week' ? 20 : 7; const x = (d: string) => daysBetween(plan.from, d) * px; const width = plan.days * px;
  const at = new Map<number, { i: number; a: string; b: string }>(); plan.rows.forEach((r, i) => { if (r.kind === 'task') at.set(r.t.id, { i, a: r.a, b: r.b }); });
  const ticks = Array.from({ length: plan.days }, (_, i) => addDays(plan.from, i)).filter(d => zoom === 'week' ? utc(d)!.getDay() === 1 : utc(d)!.getDate() === 1);
  const links = plan.rows.flatMap(r => r.kind === 'task' ? (r.t.depends_on ?? []).filter((d: number) => at.has(d)).map((d: number) => ({ from: at.get(d)!, to: at.get(r.t.id)!, key: `${d}-${r.t.id}` })) : []);
  return <div className="panel overflow-hidden">
    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-4 py-2.5"><p className="text-[14px] text-soft">Arrows show which task waits for another.{plan.skipped > 0 && ` ${plan.skipped} without dates ${plan.skipped === 1 ? 'is' : 'are'} not shown.`}</p><div className="flex gap-0.5 rounded-lg bg-page p-0.5">{(['week', 'month'] as const).map(z => <button key={z} type="button" aria-pressed={zoom === z} onClick={() => setZoom(z)} className={cx('rounded-md px-3 py-1 text-[14px] font-medium', zoom === z ? 'bg-panel shadow-card ring-1 ring-line' : 'text-soft')}>{z === 'week' ? 'Weeks' : 'Months'}</button>)}</div></div>
    <div className="scroll-thin flex max-h-[68vh] overflow-auto" ref={el => { if (el && !el.dataset.set) { el.dataset.set = '1'; el.scrollLeft = Math.max(0, x(todayIso()) - 180); } }}>
      <div className="sticky left-0 z-20 w-[150px] shrink-0 border-r border-line bg-panel sm:w-[250px]"><div className="sticky top-0 z-10 h-9 border-b border-line bg-sunken" />{plan.rows.map((r, i) => <div key={i} style={{ height: ROW }} className={cx('flex items-center px-3', r.kind === 'head' ? 'bg-sunken font-head text-[15px] font-semibold' : 'text-[14.5px]')}>{r.kind === 'head' ? <span className="truncate">{r.label}</span> : <a href={href(`tasks/timeline/${r.t.id}`)} className="truncate hover:text-accent hover:underline">{r.t.title}</a>}</div>)}</div>
      <div className="relative shrink-0" style={{ width }}>
        <div className="sticky top-0 z-10 h-9 border-b border-line bg-sunken">{ticks.map(d => <span key={d} className="tabular absolute top-2 border-l border-line-strong pl-1.5 text-[12.5px] text-soft" style={{ left: x(d) }}>{zoom === 'week' ? shortDay(d) : utc(d)!.toLocaleDateString(undefined, { month: 'short', year: '2-digit' })}</span>)}</div>
        <div className="relative" style={{ height: plan.rows.length * ROW }}>
          {plan.rows.map((r, i) => r.kind === 'head' && <span key={i} aria-hidden="true" className="absolute inset-x-0 bg-sunken" style={{ top: i * ROW, height: ROW }} />)}
          {ticks.map(d => <span key={d} aria-hidden="true" className="absolute inset-y-0 border-l border-line" style={{ left: x(d) }} />)}
          <span title="Today" className="absolute inset-y-0 w-[2px] bg-series-2" style={{ left: x(todayIso()) }} />
          <svg aria-hidden="true" className="pointer-events-none absolute inset-0" width={width} height={plan.rows.length * ROW}>{links.map(l => { const x1 = x(l.from.b) + px, y1 = l.from.i * ROW + ROW / 2, x2 = x(l.to.a), y2 = l.to.i * ROW + ROW / 2; const m = Math.max(x1 + 7, x2 - 9); return <g key={l.key} stroke="var(--color-faint)" fill="none" strokeWidth="1.3"><path d={x2 > x1 + 12 ? `M${x1} ${y1} H${m} V${y2} H${x2 - 3}` : `M${x1} ${y1} h7 V${y2 - ROW / 2 * Math.sign(y2 - y1)} H${x2 - 9} V${y2} H${x2 - 3}`} /><path d={`M${x2 - 7} ${y2 - 4} l5 4 l-5 4`} /></g>; })}</svg>
          {plan.rows.map((r, i) => r.kind === 'head' ? r.stone && <a key={i} href={href(`tasks/milestones/${r.stone.id}`)} title={`${r.stone.name}, ${shortDay(r.stone.due_on)}`} aria-label={`Milestone ${r.stone.name}`} className="absolute grid h-5 w-5 place-items-center" style={{ left: x(r.stone.due_on) + px / 2 - 10, top: i * ROW + 9 }}><span className={cx('h-3.5 w-3.5 rotate-45 rounded-[2px]', r.stone.state === 'done' ? 'bg-ok' : r.stone.state === 'overdue' ? 'bg-critical' : 'bg-plate')} /></a>
            : <a key={i} href={href(`tasks/timeline/${r.t.id}`)} aria-label={r.t.title} title={`${r.t.title}: ${shortDay(r.a)} to ${shortDay(r.b)}, ${r.t.progress}%`} className={cx('absolute overflow-hidden rounded-[5px]', r.t.status === 'done' ? 'bg-ok/25' : r.t.overdue ? 'bg-critical/25' : 'bg-accent/25')} style={{ left: x(r.a), top: i * ROW + 9, width: Math.max(px, (daysBetween(r.a, r.b) + 1) * px), height: ROW - 18 }}><span className={cx('grow-x block h-full', r.t.status === 'done' ? 'bg-ok' : r.t.overdue ? 'bg-critical' : 'bg-accent')} style={{ width: `${r.t.progress}%` }} /></a>)}
        </div>
      </div>
    </div>
    {id !== undefined && <RecordDrawer key={id} kind="tasks" id={id} onClose={() => navigate('tasks/timeline')} />}
  </div>;
};

export default function TasksScreen() {
  const { path, query } = useRoute(); const { canAny } = useOrg(); const { project } = useSafety(); const [adding, setAdding] = useState(false);
  const all = canAny('tasks.view');
  const tabs = all ? ['list', 'board', 'timeline', 'milestones'] : canAny('tasks.own') ? ['list', 'milestones'] : ['milestones'];
  const { tab, id } = useTabs(path, query, tabs);
  const label: Record<string, string> = { list: 'List', board: 'Board', timeline: 'Timeline', milestones: 'Milestones' };
  return (
    <Page title={all ? 'Tasks' : canAny('tasks.own') ? 'My tasks' : 'Milestones'} lead={project?.name ?? 'All your projects'} actions={['board', 'timeline'].includes(tab) && canAny('tasks.create') && <Button kind="primary" onClick={() => setAdding(true)}><Plus size={17} aria-hidden="true" />New task</Button>}
      tabs={tabs.length > 1 && <Tabs value={tab} items={tabs.map(t => ({ id: t, label: label[t], href: href(t === 'list' ? 'tasks' : `tasks/${t}`) }))} />}>
      {tab === 'list' && <RecordList kind="tasks" list="tasks" id={id} />}{tab === 'board' && <Board id={id} />}{tab === 'timeline' && <Timeline id={id} />}{tab === 'milestones' && <RecordList kind="milestones" list="tasks/milestones" id={id} />}
      {adding && <RecordForm kind="tasks" onClose={() => setAdding(false)} />}
    </Page>);
}
