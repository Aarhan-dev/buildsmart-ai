import React, { useState } from 'react';
import { Check, ChevronRight, X } from 'lucide-react';
import { useOrg, useOrgUrl } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { explain, invalidate, send, useApi } from '../lib/data';
import { addDays, ago, due, money, moneyShort, plural, shortDay, todayIso, utc } from '../lib/format';
import { href } from '../lib/router';
import type { Dashboard, Severity, Violation } from '../lib/types';
import { KindTag, STAGES, taskTag } from '../records/kinds';
import type { Row } from '../records/kinds';
import { AsTable, Bars, BudgetBars, Columns, severityRows, Share, Trend } from '../ui/charts';
import { Evidence } from '../ui/evidence';
import { Button, cx, Figures, More, PanelLoading, Progress, Section, SeverityTag, Skeleton, StatusTag, Tag, toast } from '../ui/kit';

/* Every block loads its own figures and shows nothing when the person may not see them. */
export interface OverviewProject { id: number; name: string; code: string; location: string; status: string; start_date: string; expected_end_date: string; progress: number; planned: number | null; role_label: string; next_milestone: { name: string; due_on: string } | null; budget?: number; spent?: number; invoiced?: number; received?: number }
export interface Overview { counts: Record<string, number>; projects: OverviewProject[]; certificates: { employee_id: number; name: string; certificate: string; expires_on: string }[] }
export interface FinanceFigures {
  budget: number; spent: number; waiting_approval: number; committed: number; invoiced: number; received: number; receivable: number; overdue_in: number; paid: number; payable: number; overdue_out: number; margin: number; net_cash: number; remaining: number;
  cash_flow: { month: string; in: number; out: number }[]; aging: Record<string, number>; categories: { category: string; budget: number; spent: number }[]; projects: { id: number; name: string; budget: number; spent: number; invoiced: number; received: number }[];
}
const scoped = (pid?: number | null) => pid ? `?project_id=${pid}` : '';
const useScope = () => useSafety().project?.id;
export const useOverview = (everything = false) => { const url = useOrgUrl(); const scope = useScope(); return useApi<Overview>(url(`overview${everything ? '' : scoped(scope)}`)); };
export const useFinance = () => { const url = useOrgUrl(); const { canAny } = useOrg(); const { project } = useSafety(); const may = project ? project.capabilities.includes('finance.view') : canAny('finance.view'); return useApi<FinanceFigures>(may ? url(`finance${scoped(project?.id)}`) : null); };
export const useSafetyFigures = () => { const { projects, project, withCap } = useSafety(); const { module } = useOrg(); return useApi<Dashboard>(module('safety') && projects.length && withCap('violations.view').length ? `/dashboard${scoped(project?.id)}` : null); };

/* ------------------------------------------------------------------ what needs a decision */
export const Attention = () => {
  const { data: o } = useOverview(); const { data: s } = useSafetyFigures(); const { can } = useSafety();
  if (!o) return <div className="panel mb-4 p-5"><Skeleton className="w-56" /><div className="mt-4 grid gap-3 sm:grid-cols-3"><Skeleton /><Skeleton /><Skeleton /></div></div>;
  const c = o.counts;
  const all: [number | undefined, string, string, string, boolean?][] = [
    [s?.open_by_severity.critical, 'critical violation open', 'critical violations open', href('violations', { status: 'open', severity: 'critical' }), true],
    [s?.overdue, 'corrective action overdue', 'corrective actions overdue', href('violations', { overdue: 1 }), true],
    [c.expenses_to_approve, 'expense to approve', 'expenses to approve', href('finance/expenses', { state: 'submitted' })],
    [c.orders_to_approve, 'purchase order to approve', 'purchase orders to approve', href('materials/orders', { status: 'draft' })],
    [c.requests_to_approve, 'material request to approve', 'material requests to approve', href('materials/requests', { status: 'requested' })],
    [c.tasks_submitted, 'finished task to accept', 'finished tasks to accept', href('tasks', { status: 'submitted' })],
    [c.findings_to_verify, 'audit fix to verify', 'audit fixes to verify', href('audits/findings', { status: 'fixed' })],
    [can('violations.review') ? s?.needs_review : 0, 'violation to review', 'violations to review', href('violations', { status: 'needs_review' })],
    [can('violations.assign') ? s?.unassigned : 0, 'violation without a responsible person', 'violations without a responsible person', href('violations', { status: 'confirmed' })],
    [can('violations.verify') ? s?.awaiting_verification : 0, 'violation fix to verify', 'violation fixes to verify', href('violations', { status: 'resolved' })],
    [s?.mine, 'violation assigned to you', 'violations assigned to you', href('violations', { assigned_to: 'me', status: 'assigned' })],
    [c.invoices_overdue, 'invoice overdue', 'invoices overdue', href('finance/invoices', { state: 'overdue' }), true],
    [c.bills_overdue, 'bill past its due date', 'bills past their due date', href('finance/expenses', { state: 'overdue' }), true],
    [c.tasks_overdue, 'task overdue', 'tasks overdue', href('tasks', { state: 'overdue' }), true],
    [c.tasks_blocked, 'task blocked', 'tasks blocked', href('tasks', { status: 'blocked' }), true],
    [c.milestones_overdue, 'milestone overdue', 'milestones overdue', href('tasks/milestones'), true],
    [c.low_stock, 'material low on stock', 'materials low on stock', href('materials/stock', { state: 'low' })],
    [c.orders_late, 'delivery late', 'deliveries late', href('materials/orders', { status: 'ordered,part_received' })],
    [c.follow_ups, 'lead to follow up', 'leads to follow up', href('sales/list', { state: 'follow_up' })],
    [c.invoices_draft, 'invoice draft to issue', 'invoice drafts to issue', href('finance/invoices', { state: 'draft' })],
  ];
  const rows = all.filter(r => r[0]).slice(0, 9);
  return (
    <section aria-labelledby="needs" className="panel mb-4 overflow-hidden">
      <h2 id="needs" className="px-5 pb-1 pt-4 text-[17.5px]">{rows.length ? 'Needs attention' : 'Nothing is waiting for a decision'}</h2>
      {rows.length ? <ul className="grid px-2 pb-2 sm:grid-cols-2 xl:grid-cols-3">{rows.map(([n, one, many, to, bad]) => <li key={one}><a href={to} className="group flex items-center gap-3 rounded-lg px-3 py-2 hover:bg-hover"><span className={cx('figure min-w-9 text-right text-[25px] leading-none', bad ? 'text-critical' : 'text-accent')}>{n}</span><span className="min-w-0 flex-1 leading-snug">{n === 1 ? one : many}</span><ChevronRight size={16} className="text-faint opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100" aria-hidden="true" /></a></li>)}</ul>
        : <p className="px-5 pb-4 text-soft">Approvals, overdue work and critical findings appear here.</p>}
    </section>);
};

/* ------------------------------------------------------------------ setup */
export const Onboarding = () => {
  const { org, can } = useOrg(); const url = useOrgUrl(); const [busy, setBusy] = useState(false); const [all, setAll] = useState(false);
  const { data } = useApi<{ dismissed: boolean; earlier_records?: { label: string; count: number }[]; steps: { id: string; label: string; to: string; done: boolean; skipped: boolean }[] }>(can('settings.manage') ? url('onboarding') : null);
  if (!data || !org) return null;
  const put = (body: object) => send('put', url('onboarding')!, body).then(() => invalidate(url('onboarding')!)).catch(e => toast(explain(e), 'error'));
  const bring = async () => { setBusy(true); try { const r = await send('post', url('import-earlier')!, undefined, { timeout: 0 }); toast(`Brought in ${Object.entries(r.created).filter(([, n]) => n).map(([k, n]) => `${n} ${k}`).join(', ') || 'nothing new'}.`); invalidate('/orgs/', '/projects', '/dashboard'); } catch (e) { toast(explain(e), 'error'); } finally { setBusy(false); } };
  const earlier = data.earlier_records?.filter(r => r.count) ?? [];
  const left = data.steps.filter(s => !s.done && !s.skipped); const done = data.steps.filter(s => s.done).length;
  return <>
    {earlier.length > 0 && <div className="mb-4 flex flex-wrap items-center justify-between gap-4 rounded-lg border border-accent/25 bg-tint px-5 py-4"><div className="min-w-0"><p className="font-semibold">Your earlier records are ready to move here</p><p className="text-[14.5px] text-soft">{earlier.map(r => `${r.count} ${r.label}`).join(', ')}. The originals stay untouched.</p></div><Button kind="primary" busy={busy} onClick={bring}>Bring them in</Button></div>}
    {!data.dismissed && left.length > 0 && (
      <section className="grid-plate mb-4 overflow-hidden rounded-lg text-white">
        <div className="flex items-start justify-between gap-4 px-5 pb-1 pt-4"><div><h2 className="text-[19px]">Set up {org.name}</h2><p className="text-[14.5px] text-plate-soft">{done} of {data.steps.length} done. Do these in any order.</p></div><button type="button" aria-label="Hide setup. You can show it again in the settings." title="Hide. You can show it again in the settings." onClick={() => put({ dismissed: true })} className="rounded p-1.5 text-plate-soft hover:bg-white/10 hover:text-white"><X size={18} /></button></div>
        <div className="mx-5 mt-2 h-1 rounded-full bg-white/10"><span className="grow-x block h-1 rounded-full bg-hivis" style={{ width: `${done / data.steps.length * 100}%` }} /></div>
        <ul className="grid gap-x-4 p-3 sm:grid-cols-2 xl:grid-cols-4">{(all ? data.steps : left.slice(0, 4)).map(s => <li key={s.id} className="group flex items-center rounded-md hover:bg-white/[.07]"><a href={`#/${s.to}`} className="flex min-w-0 flex-1 items-center gap-2.5 px-2.5 py-2.5"><span aria-hidden="true" className={cx('grid h-5 w-5 shrink-0 place-items-center rounded-full border', s.done ? 'border-hivis bg-hivis text-plate' : 'border-plate-soft/60')}>{s.done && <Check size={13} strokeWidth={3.2} />}</span><span className={cx('font-medium', (s.done || s.skipped) && 'text-plate-soft line-through decoration-plate-soft/50')}>{s.label}</span></a>{!s.done && !s.skipped && <button type="button" onClick={() => put({ skip: s.id })} className="px-2.5 text-[13px] text-plate-soft hover:text-white">Skip</button>}</li>)}</ul>
        {data.steps.length > left.slice(0, 4).length && <button type="button" onClick={() => setAll(v => !v)} className="px-5 pb-3.5 text-[14px] font-medium text-plate-soft hover:text-white">{all ? 'Show less' : 'Show all steps'}</button>}
      </section>)}
  </>;
};

/* ------------------------------------------------------------------ money */
const month = (m: string) => utc(`${m}-01`)!.toLocaleDateString(undefined, { month: 'short' });
const monthYear = (m: string) => utc(`${m}-01`)!.toLocaleDateString(undefined, { month: 'long', year: 'numeric' });
export const MoneyStrip = () => {
  const { data: f } = useFinance();
  if (!f) return null;
  return <Figures className="mb-4" items={[
    { label: 'Invoiced', value: moneyShort(f.invoiced), note: `${moneyShort(f.received)} received`, href: href('finance/invoices') },
    { label: 'Still to receive', value: moneyShort(f.receivable), note: f.overdue_in ? `${moneyShort(f.overdue_in)} overdue` : 'Nothing overdue', tone: f.overdue_in ? 'critical' : undefined, href: href('finance/invoices', { state: 'unpaid' }) },
    { label: 'Spent', value: moneyShort(f.spent), note: f.budget ? `${Math.round(f.spent / f.budget * 100)}% of ${moneyShort(f.budget)} budget` : 'No budget set', tone: f.budget && f.spent > f.budget ? 'critical' : undefined, href: href('finance/expenses') },
    { label: 'Still to pay', value: moneyShort(f.payable), note: f.overdue_out ? `${moneyShort(f.overdue_out)} overdue` : 'Nothing overdue', href: href('finance/expenses', { state: 'unpaid' }) },
    { label: 'Margin before tax', value: moneyShort(f.margin), note: 'Invoiced less spent', tone: f.margin < 0 ? 'critical' : undefined, href: href('finance') },
  ]} />;
};
export const CashFlow: React.FC<{ className?: string }> = ({ className }) => {
  const { data: f, loading } = useFinance();
  if (!f) return loading ? <PanelLoading className={className} /> : null;
  const any = f.cash_flow.some(m => m.in || m.out);
  return <Section title="Money in and out" note="Recorded payments per month" action={<More href={href('finance')}>Finance</More>} className={className}>
    {any ? <><Columns caption="Payments received and paid per month" series={[{ label: 'Received', values: f.cash_flow.map(m => m.in) }, { label: 'Paid out', values: f.cash_flow.map(m => m.out) }]} labels={f.cash_flow.map(m => month(m.month))} titles={f.cash_flow.map(m => monthYear(m.month))} format={money} axis={moneyShort} /><AsTable head={['Month', 'Received', 'Paid out', 'Difference']} rows={f.cash_flow.map(m => [monthYear(m.month), money(m.in), money(m.out), money(m.in - m.out)])} /></>
      : <p className="py-6 text-soft">Record a payment on an invoice or an approved expense to see the flow of money here.</p>}</Section>;
};
export const BudgetBlock: React.FC<{ by?: 'projects' | 'categories' }> = ({ by }) => {
  const { data: f } = useFinance(); const scope = useScope();
  if (!f) return null;
  const projects = by ? by === 'projects' : !scope;
  const rows = projects ? f.projects.map(p => ({ id: p.id, name: p.name, budget: p.budget, spent: p.spent, href: href(`projects/${p.id}`) })) : f.categories.map(c => ({ id: c.category, name: c.category, budget: c.budget, spent: c.spent, href: href('finance/expenses', { category: c.category }) }));
  const shown = rows.filter(r => r.budget || r.spent).slice(0, 7);
  return <Section title={projects ? 'Cost against budget' : 'Cost by category'} action={<More href={href('finance/budgets')}>Budgets</More>}>{shown.length ? <BudgetBars rows={shown} format={moneyShort} /> : <p className="text-soft">Set budgets and approve expenses to compare them here.</p>}</Section>;
};
export const Aging = () => {
  const { data: f } = useFinance();
  if (!f) return null;
  const label: Record<string, string> = { current: 'Not due yet', '1-30': '1 to 30 days late', '31-60': '31 to 60 days late', '60+': 'More than 60 days late' };
  return <Section title="Unpaid invoices by age" action={<More href={href('finance/invoices', { state: 'unpaid' })}>Open</More>}><Bars empty="Every invoice is paid." rows={Object.entries(f.aging).map(([k, v]) => ({ id: k, name: label[k], value: v, text: moneyShort(v), color: k === 'current' ? undefined : 'var(--color-critical)' }))} /></Section>;
};

/* ------------------------------------------------------------------ projects and tasks */
export const ProgressCell: React.FC<{ progress: number; planned: number | null; status?: string; bare?: boolean }> = ({ progress, planned, status, bare }) => {
  const late = planned !== null && status !== 'completed' && planned - progress > 10;
  return <span className="block min-w-[112px]"><span className="mb-1 flex justify-between gap-2 text-[13.5px]"><span className="tabular font-semibold">{bare ? '' : `${progress}%`}</span><span className={late ? 'font-medium text-critical' : 'text-soft'}>{planned === null ? '' : late ? `${planned - progress} points behind` : status === 'completed' ? 'Completed' : 'On plan'}</span></span><Progress value={progress} planned={status === 'completed' ? null : planned} tone={late ? 'critical' : 'accent'} /></span>;
};
export const Portfolio: React.FC<{ className?: string }> = ({ className }) => {
  const { data: o, loading } = useOverview(); const { projects } = useSafety();
  if (!o) return loading ? <PanelLoading className={className} /> : null;
  if (!o.projects.length) return null;
  const open = new Map(projects.map(p => [p.id, p]));
  const cost = o.projects.some(p => p.spent !== undefined); const safety = projects.some(p => p.capabilities.includes('violations.view'));
  const rows = [...o.projects].sort((a, b) => Number(a.status !== 'active') - Number(b.status !== 'active')).slice(0, 8);
  return (
    <Section flush title={rows.length === 1 ? 'Progress' : 'Projects'} note="The dark tick marks where the calendar says each project should be." action={<More href={href('projects')}>All projects</More>} className={className}>
      <div className="overflow-x-auto"><table className="datatable"><thead><tr><th>Project</th><th>Work done</th><th className="hidden md:table-cell">Next milestone</th>{cost && <th className="num hidden lg:table-cell">Spent of budget</th>}{safety && <th className="num hidden sm:table-cell">Violations</th>}</tr></thead>
        <tbody>{rows.map(p => { const v = open.get(p.id); const over = p.budget && (p.spent ?? 0) > p.budget; return (
          <tr key={p.id}><td><a href={href(`projects/${p.id}`)} className="font-semibold hover:text-accent hover:underline">{p.name}</a><span className="block max-w-[150px] truncate text-[13.5px] text-soft 2xl:max-w-[280px]" title={p.location}>{p.location}</span></td><td><ProgressCell {...p} /></td>
            <td className="hidden md:table-cell">{p.next_milestone ? <>{p.next_milestone.name}<span className={cx('block text-[13.5px]', p.next_milestone.due_on < todayIso() ? 'font-medium text-critical' : 'text-soft')}>{due(p.next_milestone.due_on)}</span></> : <span className="text-faint">None planned</span>}</td>
            {cost && <td className="num hidden lg:table-cell">{p.spent === undefined ? '' : <><span className={cx('font-semibold', over && 'text-critical')}>{moneyShort(p.spent)}</span><span className="block text-[13.5px] text-soft">{p.budget ? `of ${moneyShort(p.budget)}` : 'No budget'}</span></>}</td>}
            {safety && <td className="num hidden sm:table-cell">{v?.open_violations ? <span className={cx('font-semibold', v.open_by_severity.critical && 'text-critical')}>{v.open_violations}</span> : <span className="text-faint">None</span>}</td>}</tr>); })}</tbody></table></div>
    </Section>);
};

export const TaskLine: React.FC<{ t: Row; project?: boolean }> = ({ t, project }) => (
  <a href={href(`tasks/${t.id}`)} className="flex items-center gap-3 border-t border-line px-4 py-2.5 first:border-t-0 hover:bg-hover sm:px-5"><span className="min-w-0 flex-1"><span className="line-clamp-2 font-medium leading-snug">{t.title}</span><span className="block truncate text-[13.5px] text-soft">{[project && t.project_name, t.work_zone, t.progress ? `${t.progress}%` : ''].filter(Boolean).join(', ')}</span></span><Tag tone={taskTag(t)[0]}>{taskTag(t)[1]}</Tag>{t.due_on && <span className={cx('shrink-0 text-right text-[14px] sm:w-[92px]', t.overdue ? 'font-semibold text-critical' : 'text-soft')}>{due(t.due_on)}</span>}</a>
);
export const MyTasks: React.FC<{ all?: boolean; title?: string }> = ({ all, title = 'My tasks' }) => {
  const url = useOrgUrl(); const { canAny, module } = useOrg(); const scope = useScope();
  const { data, loading } = useApi<{ items: Row[]; total: number }>(module('tasks') && canAny('tasks.view', 'tasks.own') ? url(`records/tasks?state=${all ? 'open' : 'mine'}&sort=due_on&size=${all ? 8 : 20}${scope ? `&project_id=${scope}` : ''}`) : null);
  if (!data) return loading ? <PanelLoading /> : null;
  const rows = data.items.filter(t => t.status !== 'done').slice(0, 8);
  return <Section flush title={title} action={rows.length > 0 && <More href={href('tasks', all ? { state: 'open' } : { state: 'mine' })} />}>{rows.length ? <div className="pb-1">{rows.map(t => <TaskLine key={t.id} t={t} project={!scope} />)}</div> : <p className="px-5 pb-5 text-soft">{all ? 'No open tasks.' : 'Nothing is assigned to you right now.'}</p>}</Section>;
};

/** A person who only sees their own work: what is open, the days recorded, and what is owed to them. */
export const OwnStrip = () => {
  const url = useOrgUrl(); const { canAny, module } = useOrg(); const scope = useScope(); const at = scope ? `&project_id=${scope}` : '';
  const tasks = useApi<{ items: Row[] }>(module('tasks') && canAny('tasks.view', 'tasks.own') ? url(`records/tasks?state=mine&sort=due_on&size=20${at}`) : null).data?.items.filter(t => t.status !== 'done');
  const days = useApi<{ items: Row[] }>(canAny('workforce.own') ? url(`records/attendance?size=100&date_from=${todayIso().slice(0, 8)}01${at}`) : null).data?.items;
  const bills = useApi<{ items: Row[] }>(canAny('finance.own') ? url(`records/expenses?size=100${at}`) : null).data?.items;
  if (!tasks && !days && !bills) return null;
  const late = tasks?.filter(t => t.overdue).length ?? 0; const week = addDays(todayIso(), 7); const owed = bills?.reduce((s, b) => s + (b.balance ?? 0), 0) ?? 0; const waiting = bills?.filter(b => b.status === 'submitted') ?? [];
  return <Figures className="mb-4" items={[
    tasks && { label: 'Open tasks', value: tasks.length, note: late ? `${late} overdue` : 'None overdue', tone: late ? 'critical' : undefined, href: href('tasks', { state: 'mine' }) },
    tasks && { label: 'Due in 7 days', value: tasks.filter(t => t.due_on && !t.overdue && t.due_on <= week).length, href: href('tasks', { state: 'week' }) },
    !!days?.length && { label: 'Days worked this month', value: days.reduce((s, d) => s + (d.status === 'present' ? 1 : d.status === 'half_day' ? .5 : 0), 0), note: `${days.reduce((s, d) => s + (d.hours ?? 0), 0)} hours`, href: href('workforce/attendance') },
    !!bills?.length && { label: 'To be paid to you', value: moneyShort(owed), note: 'Approved bills', href: href('finance/expenses') },
    !!bills?.length && { label: 'Waiting for approval', value: moneyShort(waiting.reduce((s, b) => s + b.amount, 0)), note: plural(waiting.length, 'bill'), href: href('finance/expenses') }]} />;
};
/** A client: where the work stands and what is open between both sides. */
export const ClientStrip = () => {
  const url = useOrgUrl(); const { canAny } = useOrg(); const scope = useScope(); const at = scope ? `&project_id=${scope}` : ''; const { data: o } = useOverview();
  const invoices = useApi<{ items: Row[] }>(canAny('portal.view') ? url(`records/invoices?size=100${at}`) : null).data?.items;
  const asked = useApi<{ items: Row[] }>(canAny('site.own') ? url(`records/site-notes?size=100${at}`) : null).data?.items;
  const p = o?.projects.length === 1 ? o.projects[0] : null; const owed = invoices?.reduce((s, i) => s + (i.balance ?? 0), 0) ?? 0; const late = invoices?.filter(i => i.state === 'overdue').length ?? 0;
  return <Figures className="mb-4" items={[
    p && { label: 'Work done', value: `${p.progress}%`, note: p.planned === null ? undefined : p.planned - p.progress > 10 ? `${p.planned - p.progress} points behind plan` : 'On plan' }, p?.next_milestone && { label: 'Next milestone', value: shortDay(p.next_milestone.due_on), note: p.next_milestone.name, href: href('tasks/milestones') },
    invoices && { label: 'Invoices to pay', value: moneyShort(owed), note: late ? plural(late, 'invoice') + ' overdue' : 'Nothing overdue', tone: late ? 'critical' : undefined, href: href('finance/invoices') }, asked && { label: 'Open requests', value: asked.filter(n => n.status !== 'closed').length, note: 'Sent to the team', href: href('site/notes') }]} />;
};

/* ------------------------------------------------------------------ what comes next */
interface Event { kind: string; id: number; day: string; title: string; project_id: number | null; project_name: string | null; done: boolean }
export type { Event as CalendarEvent };
export const EVENT: Record<string, { label: string; to: (id: number) => string; color: string }> = {
  task: { label: 'Task', to: id => `tasks/${id}`, color: 'var(--color-accent)' }, milestone: { label: 'Milestone', to: id => `tasks/milestones/${id}`, color: 'var(--color-series-2)' }, audit: { label: 'Audit', to: id => `audits/${id}`, color: 'var(--color-teal)' }, inspection: { label: 'Inspection', to: id => `inspections/${id}`, color: 'var(--color-teal)' },
  invoice: { label: 'Invoice due', to: id => `finance/invoices/${id}`, color: 'var(--color-steel)' }, delivery: { label: 'Delivery', to: id => `materials/orders/${id}`, color: 'var(--color-violet)' }, follow_up: { label: 'Follow-up', to: id => `sales/${id}`, color: '#9d2449' },
};
export const Upcoming: React.FC<{ days?: number }> = ({ days = 14 }) => {
  const url = useOrgUrl(); const scope = useScope(); const from = todayIso();
  const { data, loading } = useApi<Event[]>(url(`calendar?date_from=${from}&date_to=${addDays(from, days)}${scope ? `&project_id=${scope}` : ''}`));
  if (!data) return loading ? <PanelLoading /> : null;
  const rows = data.filter(e => !e.done).slice(0, 8);
  return <Section flush title={`Next ${days} days`} action={<More href={href('calendar')}>Calendar</More>}>{rows.length ? <ul className="pb-2">{rows.map((e, i) => { const first = i === 0 || rows[i - 1].day !== e.day; const d = utc(e.day)!; return (
    <li key={`${e.kind}${e.id}`}><a href={href(EVENT[e.kind].to(e.id))} className="flex items-center gap-3.5 px-5 py-1.5 hover:bg-hover"><span className={cx('w-9 shrink-0 text-center leading-none', !first && 'invisible')}><span className="figure block text-[19px]">{d.getDate()}</span><span className="text-[12px] text-soft">{d.toLocaleDateString(undefined, { weekday: 'short' })}</span></span><span aria-hidden="true" className="h-8 w-[3px] shrink-0 rounded-full" style={{ background: EVENT[e.kind].color }} /><span className="min-w-0 flex-1"><span className="block truncate font-medium leading-snug">{e.title}</span><span className="block truncate text-[13.5px] leading-snug text-soft">{[EVENT[e.kind].label, !scope && e.project_name].filter(Boolean).join(', ')}</span></span></a></li>); })}</ul> : <p className="px-5 pb-5 text-soft">Nothing is due in the next {days} days.</p>}</Section>;
};

/* ------------------------------------------------------------------ safety */
export const ACTION_TEXT: Record<string, string> = {
  detected: 'was detected', reported: 'was reported', confirm: 'was confirmed', reject: 'was marked a false positive', inspect: 'needs a site check', assign: 'was assigned', resolve: 'was marked resolved', close: 'was verified and closed', return: 'was sent back',
  reopen: 'was reopened', comment: 'has a new comment', escalate: 'was escalated', overdue: 'is overdue', severity: 'changed severity', evidence_deleted: 'had its image removed',
};
export const ViolationLine: React.FC<{ v: Violation; project?: boolean }> = ({ v, project }) => (
  <a href={href(`violations/${v.id}`)} className="flex items-center gap-3.5 border-t border-line px-4 py-2.5 first:border-t-0 hover:bg-hover sm:px-5">
    <Evidence thumb src={v.evidence_url} boxes={v.boxes} severity={v.severity} label={v.label} className="h-12 w-16 shrink-0 rounded-md" />
    <span className="min-w-0 flex-1"><span className="block truncate font-medium">{v.label}</span><span className="block truncate text-[13.5px] text-soft">{[project && v.project_name, v.work_zone, ago(v.created_at)].filter(Boolean).join(', ')}</span></span>
    <span className="flex shrink-0 flex-col items-end gap-1"><SeverityTag value={v.severity} /><span className="hidden sm:block"><StatusTag value={v.status} overdue={v.overdue} /></span></span>
  </a>
);
export const SafetyBlock: React.FC<{ trend?: boolean }> = ({ trend }) => {
  const { data: d, loading } = useSafetyFigures(); const scope = useScope(); const { can } = useSafety();
  if (!d) return loading ? <PanelLoading /> : null;
  const sev: Severity[] = ['critical', 'high', 'medium', 'low'];
  return <Section flush title="Safety" note={d.open ? plural(d.open, 'open violation') : undefined} action={<More href={href('violations', { status: 'open', sort: 'severity' })}>All violations</More>}>
    {d.open > 0 && <div className="px-5 pb-4"><Share parts={severityRows(d.open_by_severity, s => href('violations', { status: 'open', severity: s })).map(r => ({ id: r.id, label: r.name, value: r.value, color: r.color, href: r.href })).filter((_, i) => sev[i])} /></div>}
    {d.urgent.length ? <div className="border-t border-line">{d.urgent.slice(0, trend ? 4 : 5).map(v => <ViolationLine key={v.id} v={v} project={!scope} />)}</div> : <p className="px-5 pb-5 text-soft">{d.cameras.total || !can('cameras.manage') ? 'No open violations.' : 'Add a camera, analyse a photo or report something you saw to get started.'}</p>}
    {trend && d.last_30_days.total > 0 && <div className="border-t border-line px-5 py-4"><h3 className="mb-2 text-[16px]">Last 30 days</h3><Trend stats={d.last_30_days} /></div>}
  </Section>;
};
export const SafetyStrip = () => {
  const { data: d } = useSafetyFigures();
  if (!d) return null;
  return <Figures className="mb-4" items={[
    { label: 'Open violations', value: d.open, note: d.open_by_severity.critical ? `${d.open_by_severity.critical} critical` : 'None critical', tone: d.open_by_severity.critical ? 'critical' : undefined, href: href('violations', { status: 'open' }) },
    { label: 'Waiting for review', value: d.needs_review, href: href('violations', { status: 'needs_review' }) }, { label: 'Overdue fixes', value: d.overdue, tone: d.overdue ? 'critical' : undefined, href: href('violations', { overdue: 1 }) },
    { label: 'Fixes to verify', value: d.awaiting_verification, href: href('violations', { status: 'resolved' }) }, { label: 'Cameras sending video', value: `${d.cameras.online} of ${d.cameras.total}`, note: d.cameras.offline ? `${d.cameras.offline} offline` : undefined, tone: d.cameras.offline ? 'high' : undefined, href: href('monitoring/live') }]} />;
};
export const SafetyActivity = () => {
  const { data: d } = useSafetyFigures();
  if (!d?.activity.length) return null;
  return <Section title="Latest on safety"><ul className="space-y-2.5">{d.activity.slice(0, 7).map(e => <li key={e.id}><a href={href(`violations/${e.violation_id}`)} className="group block leading-snug"><span className="group-hover:text-accent">{e.label} {ACTION_TEXT[e.action] ?? ''}</span><span className="block text-[13.5px] text-soft">{e.actor}, {ago(e.at)}</span></a></li>)}</ul></Section>;
};

/* ------------------------------------------------------------------ site, sales, people */
export const SiteStrip = () => {
  const { data: o } = useOverview(); const { data: s } = useSafetyFigures();
  if (!o) return null; const c = o.counts;
  return <Figures className="mb-4" items={[
    c.present_today !== undefined && { label: 'On site today', value: c.recorded_today ? c.present_today : 'Not recorded', note: c.employees ? `${c.employees} assigned` : undefined, href: href('workforce/crew') },
    c.tasks_open !== undefined && { label: 'Open tasks', value: c.tasks_open, note: c.tasks_overdue ? `${c.tasks_overdue} overdue` : 'None overdue', tone: c.tasks_overdue ? 'critical' : undefined, href: href('tasks', { state: 'open' }) },
    c.site_issues !== undefined && { label: 'Open issues and requests', value: c.site_issues, href: href('site/notes', { status: 'open' }) },
    s && { label: 'Open violations', value: s.open, note: s.open_by_severity.critical ? `${s.open_by_severity.critical} critical` : undefined, tone: s.open_by_severity.critical ? 'critical' : undefined, href: href('violations', { status: 'open' }) },
    c.findings_open !== undefined && { label: 'Open audit findings', value: c.findings_open, href: href('audits/findings', { status: 'open' }) }]} />;
};
export interface SalesFigures { stages: { stage: string; count: number; value: number }[]; units: Record<string, { count: number; value: number }>; win_rate: number | null; sources: { source: string; leads: number; won: number }[] }
export const useSales = () => { const url = useOrgUrl(); const { canAny, module } = useOrg(); return useApi<SalesFigures>(module('sales') && canAny('sales.view') ? url('sales') : null); };
export const SalesStrip = () => {
  const { data: s } = useSales(); const { data: o } = useOverview();
  if (!s) return null;
  const open = s.stages.filter(x => !['won', 'lost'].includes(x.stage)); const won = s.stages.find(x => x.stage === 'won')!;
  return <Figures className="mb-4" items={[{ label: 'Open pipeline', value: moneyShort(open.reduce((t, x) => t + x.value, 0)), note: plural(open.reduce((t, x) => t + x.count, 0), 'lead'), href: href('sales') }, { label: 'Won in 12 months', value: moneyShort(won.value), note: plural(won.count, 'lead'), href: href('sales/list', { stage: 'won' }) }, { label: 'Win rate', value: s.win_rate === null ? 'No result yet' : `${s.win_rate}%`, note: 'Of leads won or lost' }, { label: 'To follow up', value: o?.counts.follow_ups ?? 0, tone: o?.counts.follow_ups ? 'high' : undefined, href: href('sales/list', { state: 'follow_up' }) }]} />;
};
export const Pipeline = () => {
  const { data: s } = useSales();
  if (!s) return null;
  return <Section title="Pipeline" action={<More href={href('sales')}>Open board</More>}><Bars empty="Add your first lead to see the pipeline." rows={s.stages.filter(x => x.stage !== 'lost').map(x => ({ id: x.stage, name: STAGES.find(y => y[0] === x.stage)![1], value: x.value, text: moneyShort(x.value), note: `(${x.count})`, href: href('sales/list', { stage: x.stage }) }))} /></Section>;
};
export const Certificates = () => {
  const { data: o } = useOverview();
  if (!o?.certificates.length) return null;
  return <Section title="Certificates to renew" action={<More href={href('workforce')}>Workforce</More>}><ul className="space-y-2">{o.certificates.slice(0, 6).map((c, i) => <li key={i}><a href={href(`workforce/${c.employee_id}`)} className="group flex justify-between gap-3"><span className="min-w-0 truncate group-hover:text-accent">{c.name}<span className="text-soft">, {c.certificate}</span></span><span className={cx('shrink-0', c.expires_on < todayIso() ? 'font-semibold text-critical' : 'text-soft')}>{c.expires_on < todayIso() ? 'Expired' : due(c.expires_on)}</span></a></li>)}</ul></Section>;
};
export const RecentActivity = () => {
  const { can } = useOrg(); const url = useOrgUrl(); const scope = useScope();
  const { data } = useApi<{ id: number; user: string; action: string; description: string; at: string; project_name: string | null }[]>(can('audit.view') ? url(`activity?limit=7${scope ? `&project_id=${scope}` : ''}`) : null);
  if (!data?.length) return null;
  return <Section title="Latest changes" action={<More href={href('activity')}>Activity log</More>}><ul className="space-y-2.5">{data.map(a => <li key={a.id} className="leading-snug"><span className="font-medium">{a.action}</span>{a.description && <span className="text-soft"> {a.description}</span>}<span className="block text-[13.5px] text-soft">{a.user}, {ago(a.at)}</span></li>)}</ul></Section>;
};
/** A short list of any record type, for people who only see their own. */
export const ShortList: React.FC<{ kind: string; title: string; at: string; query?: string; perms: string[]; right: (r: Row) => React.ReactNode; name: (r: Row) => string; empty: string }> = ({ kind, title, at, query = '', perms, right, name, empty }) => {
  const url = useOrgUrl(); const { canAny } = useOrg(); const scope = useScope();
  const { data, loading } = useApi<{ items: Row[] }>(canAny(...perms) ? url(`records/${kind}?size=6${query}${scope ? `&project_id=${scope}` : ''}`) : null);
  if (!data) return loading ? <PanelLoading /> : null;
  return <Section flush title={title} action={<More href={href(at)} />}>{data.items.length ? <ul className="pb-1">{data.items.map(r => <li key={r.id} className="border-t border-line first:border-t-0"><a href={href(`${at}/${r.id}`)} className="flex items-center gap-3 px-5 py-2.5 hover:bg-hover"><span className="min-w-0 flex-1 truncate font-medium">{name(r)}</span><KindTag kind={kind} r={r} /><span className="tabular shrink-0 text-right">{right(r)}</span></a></li>)}</ul> : <p className="px-5 pb-5 text-soft">{empty}</p>}</Section>;
};
