import { useState } from 'react';
import { useSafety } from '../app/SafetyContext';
import { explain, invalidate, send, useApi } from '../lib/data';
import { ago, day, plural } from '../lib/format';
import { href } from '../lib/router';
import { Button, cx, Empty, LinkButton, Loading, Notice, Page } from '../ui/kit';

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
        <div key={i.id} className="panel flex flex-wrap items-center justify-between gap-3 border-accent/40 px-5 py-3.5">
          <p><strong className="font-semibold">{i.invited_by}</strong> invited you to <strong className="font-semibold">{i.project_name}</strong> as {i.role_label.toLowerCase()}.<span className="block text-[14px] text-soft">{i.location}. Valid until {day(i.expires_at)}.</span></p>
          <span className="flex gap-2"><Button small disabled={busy === i.id} onClick={() => answer(i.id, 'decline')}>Decline</Button><Button small kind="primary" busy={busy === i.id} onClick={() => answer(i.id, 'accept')}>Join project</Button></span>
        </div>))}
    </div>
  );
};

export default function ProjectsScreen() {
  const { projects, ready, error, reload } = useSafety();
  const { data: draft } = useApi<{ data: any; updated_at: string | null }>('/projects/draft');
  const [search, setSearch] = useState('');
  const shown = projects.filter(p => `${p.name} ${p.code} ${p.location}`.toLowerCase().includes(search.toLowerCase()));
  return (
    <Page wide title="Projects" actions={<LinkButton kind="primary" href={href('projects/new')}>Register a project</LinkButton>}>
      <Invites />
      {draft?.data && <Notice className="mb-4">You have an unfinished registration{draft.data.name ? ` for ${draft.data.name}` : ''}, saved {ago(draft.updated_at)}. <a href={href('projects/new')} className="font-semibold underline">Continue</a></Notice>}
      {error && <Notice tone="error" onRetry={reload} className="mb-4">{error}</Notice>}
      {!ready ? !error && <Loading /> : !projects.length ? <div className="panel"><Empty title="No projects yet" action={<LinkButton kind="primary" href={href('projects/new')}>Register a project</LinkButton>}>Register a site, or ask a project owner to invite you.</Empty></div> : (
        <div className="panel">
          {projects.length > 5 && <div className="border-b border-line p-3"><input aria-label="Search projects" placeholder="Search by name, code or location" value={search} onChange={e => setSearch(e.target.value)} className="field max-w-sm" /></div>}
          <ul>
            {shown.map(p => (
              <li key={p.id} className="border-t border-line first:border-t-0">
                <a href={href(`projects/${p.id}`)} className="grid gap-x-6 gap-y-1 px-4 py-4 hover:bg-sunken sm:px-5 md:grid-cols-[minmax(0,1fr)_170px_150px_130px] md:items-center">
                  <span className="min-w-0"><span className="block truncate text-[17px] font-semibold">{p.name}</span><span className="block truncate text-[14px] text-soft">{p.code}, {p.location}</span></span>
                  <span className="text-[14.5px]">{p.role_label}<span className="block text-soft">{plural(p.members, 'member')}, {plural(p.cameras, 'camera')}</span></span>
                  <span className="text-[14.5px]">{PROJECT_STATUS[p.status] ?? p.status}<span className="block text-soft">Until {day(p.expected_end_date)}</span></span>
                  <span className={cx('text-[14.5px]', p.open_violations ? '' : 'text-soft')}><strong className="tabular text-[19px] font-semibold">{p.open_violations}</strong> open{p.open_by_severity.critical ? <span className="block font-semibold text-critical">{p.open_by_severity.critical} critical</span> : null}</span>
                </a>
              </li>))}
            {!shown.length && <li className="px-5 py-6 text-soft">No project matches this search.</li>}
          </ul>
        </div>)}
    </Page>
  );
}
