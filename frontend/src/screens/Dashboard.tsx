import React from 'react';
import { Check } from 'lucide-react';
import { OrgInvites } from '../app/NoOrganisation';
import { useOrg, useOrgUrl } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { explain, invalidate, send } from '../lib/data';
import { due, money, shortDay } from '../lib/format';
import { FOCUS } from '../lib/options';
import { href } from '../lib/router';
import { useUser } from '../lib/session';
import { Caret, Empty, LinkButton, Loading, Menu, menuItem, Notice, Page, toast } from '../ui/kit';
import { Aging, Attention, BudgetBlock, CashFlow, Certificates, ClientStrip, MoneyStrip, MyTasks, Onboarding, OwnStrip, Pipeline, Portfolio, RecentActivity, SafetyActivity, SafetyBlock, SafetyStrip, SalesStrip, ShortList, SiteStrip, Upcoming } from './blocks';
import { Invites } from './Projects';

/** What each focus puts first. Blocks a person may not see leave no gap. */
const LAYOUT: Record<string, { top: React.ElementType[]; main: React.ReactNode[]; side: React.ReactNode[] }> = {
  business: { top: [Attention, MoneyStrip], main: [<Portfolio />, <CashFlow />, <SafetyBlock />, <RecentActivity />], side: [<Upcoming />, <BudgetBlock />, <Pipeline />] },
  project: { top: [Attention, SiteStrip], main: [<Portfolio />, <MyTasks all title="Open tasks" />, <SafetyBlock />, <RecentActivity />], side: [<Upcoming />, <BudgetBlock />, <Certificates />] },
  site: { top: [SiteStrip, Attention], main: [<MyTasks />, <MyTasks all title="Open on site" />, <SafetyBlock />, <Portfolio />], side: [<Upcoming days={7} />, <Certificates />] },
  safety: { top: [SafetyStrip, Attention], main: [<SafetyBlock trend />, <MyTasks />], side: [<SafetyActivity />, <Upcoming />, <Certificates />] },
  finance: { top: [MoneyStrip, Attention], main: [<CashFlow />, <ShortList kind="expenses" title="To pay next" at="finance/expenses" query="&state=unpaid&sort=due_on" perms={['finance.view']} name={r => r.description} right={r => money(r.balance)} empty="No approved bill is waiting." />, <Portfolio />], side: [<Aging />, <BudgetBlock />, <Upcoming />] },
  sales: { top: [SalesStrip, Attention], main: [<ShortList kind="leads" title="Follow up next" at="sales" query="&state=open&sort=follow_up_on" perms={['sales.view']} name={r => r.title} right={r => r.follow_up_on ? due(r.follow_up_on) : money(r.value)} empty="No open leads." />, <ShortList kind="quotes" title="Quotations waiting for an answer" at="sales/quotes" query="&status=sent" perms={['sales.view']} name={r => `${r.number}, ${r.title}`} right={r => money(r.total)} empty="No quotation is waiting." />], side: [<Pipeline />, <Upcoming />] },
};
const OF_ROLE: Record<string, string> = { owner: 'business', admin: 'business', builder: 'business', project_manager: 'project', finance_manager: 'finance', sales_manager: 'sales', workforce_manager: 'site', safety_officer: 'safety', inspector: 'safety', site_engineer: 'site', site_supervisor: 'site' };
const NEEDS: Record<string, string[]> = { finance: ['finance.view'], sales: ['sales.view'], safety: ['violations.view'], project: ['tasks.view', 'finance.view'], site: ['tasks.view', 'site.view'], business: ['finance.view', 'tasks.view'] };

const Columns: React.FC<{ main: React.ReactNode[]; side: React.ReactNode[] }> = ({ main, side }) => (
  <div className="grid gap-4 xl:grid-cols-[minmax(0,1.9fr)_minmax(310px,1fr)]"><div className="min-w-0 space-y-4">{main.map((b, i) => <React.Fragment key={i}>{b}</React.Fragment>)}</div><div className="min-w-0 space-y-4">{side.map((b, i) => <React.Fragment key={i}>{b}</React.Fragment>)}</div></div>
);

export default function DashboardScreen() {
  const { org, canAny, can } = useOrg(); const url = useOrgUrl(); const user = useUser();
  const { project, projects, ready, error, reload } = useSafety();
  const first = user?.full_name.split(' ')[0] ?? '';
  if (!org) return null;
  if (!ready) return <Page title={org.name}>{error ? <Notice tone="error" onRetry={reload}>{error}</Notice> : <Loading />}</Page>;
  const today = new Date().toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long' });
  const invites = <><OrgInvites /><Invites /></>;
  const own = !canAny('tasks.view', 'finance.view', 'sales.view', 'violations.review', 'site.view');

  if (!projects.length && !canAny('sales.view', 'finance.view')) return (
    <Page title={`Hello ${first}`} lead={today}>{invites}<Onboarding /><div className="panel"><Empty title={can('project.create') ? 'Create your first project' : 'You are not on a project yet'} action={can('project.create') && <LinkButton kind="primary" href={href('projects/new')}>Create a project</LinkButton>}>{can('project.create') ? 'A project holds the plan, the team, the budget, the cameras and the records of one site.' : `Your organisation's administrator decides which projects you work on. They appear here as soon as you are added.`}</Empty></div></Page>);

  if (org.role === 'customer') return (
    <Page title={project?.name ?? `Hello ${first}`} lead={today} actions={<LinkButton kind="primary" href={href('site/notes', { new: 'site-notes' })}>Send a request</LinkButton>}>{invites}<ClientStrip />
      <Columns main={[<Portfolio />, <ShortList kind="milestones" title="Milestones" at="tasks/milestones" query="&sort=due_on" perms={['portal.view']} name={r => r.name} right={r => shortDay(r.due_on)} empty="No milestones have been shared with you yet." />]}
        side={[<ShortList kind="invoices" title="Your invoices" at="finance/invoices" perms={['portal.view']} name={r => r.number} right={r => money(r.balance || r.total)} empty="No invoices yet." />, <ShortList kind="site-notes" title="Your requests" at="site/notes" perms={['site.own']} name={r => r.title} right={() => ''} empty="Questions and requests you send to the team appear here." />]} /></Page>);

  if (own) return (
    <Page title={`Hello ${first}`} lead={today}>{invites}<OwnStrip />
      <Columns main={[<MyTasks />, <SafetyBlock />]} side={[<Upcoming />,
        <ShortList kind="attendance" title="Your attendance" at="workforce/attendance" perms={['workforce.own']} name={r => r.project_name} right={r => shortDay(r.day)} empty="Nothing recorded yet." />, <ShortList kind="expenses" title="Your bills" at="finance/expenses" perms={['finance.own']} name={r => r.description} right={r => money(r.amount)} empty="No bills recorded yet." />]} /></Page>);

  const allowed = FOCUS.filter(f => canAny(...NEEDS[f.id]));
  const wanted = org.focus || OF_ROLE[org.role] || 'project';
  const focus = allowed.some(f => f.id === wanted) ? wanted : allowed[0]?.id ?? 'site';
  const view = LAYOUT[focus];
  const pick = (id: string) => send('patch', url('me')!, { focus: id }).then(() => invalidate('/orgs')).catch(e => toast(explain(e), 'error'));
  return (
    <Page title={project?.name ?? org.name} lead={<>{today}{project?.location && `, ${project.location}`}</>}
      actions={<>{allowed.length > 1 && <Menu label="Choose what the dashboard shows first" className="btn btn-plain" trigger={<>{FOCUS.find(f => f.id === focus)?.label} view<Caret /></>}>{close => allowed.map(f => <button key={f.id} type="button" onClick={() => { close(); void pick(f.id); }} className={menuItem}><span className="flex-1"><span className="block font-medium leading-snug">{f.label}</span><span className="block text-[13px] leading-snug text-soft">{f.note}</span></span>{f.id === focus && <Check size={16} className="text-accent" aria-hidden="true" />}</button>)}</Menu>}
        {project ? <LinkButton href={href(`projects/${project.id}`)}>Open project</LinkButton> : canAny('cameras.view') ? <LinkButton href={href('monitoring')}>Safety Monitoring</LinkButton> : null}</>}>
      {invites}<Onboarding />
      {view.top.map((T, i) => <T key={i} />)}
      <Columns main={view.main} side={view.side} />
    </Page>);
}
