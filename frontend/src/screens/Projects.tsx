import React, { useState } from 'react';
import { Building2, LayoutGrid, Plus, Rows3, Search } from 'lucide-react';
import { useOrg } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { explain, invalidate, send, useApi } from '../lib/data';
import { ago, day, due, moneyShort, plural, shortDay } from '../lib/format';
import { href, navigate } from '../lib/router';
import { Button, cx, Empty, LinkButton, Loading, Notice, Page, Tag } from '../ui/kit';
import type { Tone } from '../ui/kit';
import { ProgressCell, useOverview } from './blocks';

export const PROJECT_STATUS: Record<string, string> = { planning: 'Planning', active: 'Active', on_hold: 'On hold', completed: 'Completed' };

export const Invites = () => {
  const { invites } = useSafety();
  const [busy, setBusy] = useState(0);
  const [error, setError] = useState('');
  const answer = async (id: number, what: 'accept' | 'decline') => {
    setBusy(id); setError('');
    try { await send('post', `/invites/${id}/${what}`); invalidate('/projects', '/invites', '/dashboard', '/notifications'); } catch (e) { setError(explain(e)); } finally { setBusy(0); }
  };
  if (!invites.length) return null;
  return (
    <div className="mb-4 space-y-2">
      {error && <Notice tone="error">{error}</Notice>}
      {invites.map(i => (
        <div key={i.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-accent/25 bg-tint px-5 py-3.5">
          <p><strong className="font-semibold">{i.invited_by}</strong> invited you to <strong className="font-semibold">{i.project_name}</strong> as {i.role_label.toLowerCase()}.<span className="block text-[14px] text-soft">{i.location}. Valid until {day(i.expires_at)}.</span></p>
          <span className="flex gap-2"><Button small disabled={busy === i.id} onClick={() => answer(i.id, 'decline')}>Decline</Button><Button small kind="primary" busy={busy === i.id} onClick={() => answer(i.id, 'accept')}>Join project</Button></span>
        </div>))}
    </div>
  );
};
const STATUS_TONE: Record<string, Tone> = { planning: 'neutral', active: 'accent', on_hold: 'medium', completed: 'ok' };
export const ProjectStatus: React.FC<{ value: string }> = ({ value }) => <Tag tone={STATUS_TONE[value]}>{PROJECT_STATUS[value] ?? value}</Tag>;

export default function ProjectsScreen() {
  const { projects, ready, error, reload } = useSafety(); const { can } = useOrg();
  const { data: o } = useOverview(true);
  const { data: draft } = useApi<{ data: any; updated_at: string | null }>(can('project.create') ? '/projects/draft' : null);
  const [search, setSearch] = useState(''); const [status, setStatus] = useState(''); const [view, setView] = useState(() => localStorage.getItem('safesite_projects_view') || 'cards');
  const figures = new Map(o?.projects.map(p => [p.id, p]));
  const shown = projects.filter(p => (!status || p.status === status) && `${p.name} ${p.code} ${p.location} ${p.client}`.toLowerCase().includes(search.toLowerCase()));
  const choose = (v: string) => { setView(v); localStorage.setItem('safesite_projects_view', v); };
  const counts = (s: string) => projects.filter(p => p.status === s).length;
  return (
    <Page title="Projects" lead={projects.length ? `${plural(counts('active'), 'active project')}${counts('planning') ? `, ${counts('planning')} being planned` : ''}` : undefined} actions={can('project.create') && <LinkButton kind="primary" href={href('projects/new')}><Plus size={17} aria-hidden="true" />New project</LinkButton>}>
      <Invites />
      {draft?.data && <Notice className="mb-4">You have an unfinished project{draft.data.name ? `, ${draft.data.name}` : ''}, saved {ago(draft.updated_at)}. <a href={href('projects/new')} className="font-semibold underline">Continue</a></Notice>}
      {error && <Notice tone="error" onRetry={reload} className="mb-4">{error}</Notice>}
      {!ready ? !error && <Loading /> : !projects.length ? <div className="panel"><Empty icon={Building2} title="No projects yet" action={can('project.create') && <LinkButton kind="primary" href={href('projects/new')}>Create the first project</LinkButton>}>{can('project.create') ? 'A project holds the plan, the team, the budget and the safety records of one site.' : 'You will see projects here once you are added to one.'}</Empty></div> : <>
        <div className="mb-4 flex flex-wrap items-center gap-2"><div className="relative w-full sm:w-72"><Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-soft" aria-hidden="true" /><input type="search" aria-label="Find a project" placeholder="Name, code, client or place" value={search} onChange={e => setSearch(e.target.value)} className="field !pl-9" /></div>
          <select aria-label="Status" value={status} onChange={e => setStatus(e.target.value)} className="field !w-auto"><option value="">Any status</option>{Object.entries(PROJECT_STATUS).map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>
          <div role="group" aria-label="Show as" className="ml-auto flex gap-0.5 rounded-lg bg-low-tint p-0.5">{([['cards', LayoutGrid, 'Cards'], ['table', Rows3, 'Table']] as const).map(([v, Icon, label]) => <button key={v} type="button" aria-pressed={view === v} aria-label={label} title={label} onClick={() => choose(v)} className={cx('grid h-8 w-9 place-items-center rounded-md', view === v ? 'bg-panel text-accent shadow-card ring-1 ring-line' : 'text-soft')}><Icon size={17} aria-hidden="true" /></button>)}</div></div>
        {!shown.length ? <div className="panel"><Empty title="No project matches">Try another word or status.</Empty></div> : view === 'cards' ? (
          <ul className="grid gap-4 md:grid-cols-2 2xl:grid-cols-3">{shown.map(p => { const f = figures.get(p.id); const over = f?.budget && (f.spent ?? 0) > f.budget; return (
            <li key={p.id}><a href={href(`projects/${p.id}`)} className="panel group flex h-full flex-col p-5 transition-shadow hover:border-line-strong hover:shadow-pop">
              <span className="flex items-start justify-between gap-3"><span className="min-w-0"><span className="block font-head text-[20px] font-semibold leading-tight group-hover:text-accent">{p.name}</span><span className="mt-0.5 block truncate text-[14px] text-soft">{[p.code, p.location].filter(Boolean).join(', ')}</span></span><ProjectStatus value={p.status} /></span>
              <span className="mt-5 block"><ProgressCell progress={f?.progress ?? p.progress} planned={f?.planned ?? null} status={p.status} /></span>
              <span className="mt-5 grid grid-cols-3 gap-3 border-t border-line pt-3.5 text-[13.5px] text-soft">
                <span><span className="figure block text-[18px] leading-tight text-ink">{shortDay(p.expected_end_date)}</span>Completion</span>
                {f?.spent !== undefined ? <span><span className={cx('figure block text-[18px] leading-tight', over ? 'text-critical' : 'text-ink')}>{moneyShort(f.spent)}</span>{f.budget ? `of ${moneyShort(f.budget)}` : 'Spent, no budget'}</span> : <span><span className="figure block text-[18px] leading-tight text-ink">{p.members}</span>{p.members === 1 ? 'Member' : 'Members'}</span>}
                <span><span className={cx('figure block text-[18px] leading-tight', p.open_by_severity.critical ? 'text-critical' : 'text-ink')}>{p.open_violations}</span>{p.open_by_severity.critical ? `Open, ${p.open_by_severity.critical} critical` : 'Open violations'}</span>
              </span>
              {f?.next_milestone && <span className="mt-3 block truncate text-[13.5px] text-soft">Next: {f.next_milestone.name}, {due(f.next_milestone.due_on)}</span>}
            </a></li>); })}</ul>
        ) : <div className="panel overflow-x-auto"><table className="datatable"><thead><tr><th>Project</th><th>Status</th><th>Work done</th><th>Completion</th><th className="num">Spent</th><th className="num">Violations</th><th>Your role</th></tr></thead><tbody>{shown.map(p => { const f = figures.get(p.id); return <tr key={p.id} className="rowlink" onClick={() => navigate(`projects/${p.id}`)}><td><a href={href(`projects/${p.id}`)} className="font-semibold hover:text-accent">{p.name}</a><span className="block text-[13.5px] text-soft">{p.code}</span></td><td><ProjectStatus value={p.status} /></td><td><ProgressCell progress={f?.progress ?? p.progress} planned={f?.planned ?? null} status={p.status} /></td><td className="whitespace-nowrap">{day(p.expected_end_date)}</td><td className="num">{f?.spent === undefined ? '' : moneyShort(f.spent)}</td><td className="num">{p.open_violations || <span className="text-faint">None</span>}</td><td>{p.role_label}</td></tr>; })}</tbody></table></div>}
      </>}
    </Page>);
}
