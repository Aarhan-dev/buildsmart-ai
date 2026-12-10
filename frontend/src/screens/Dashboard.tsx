import { useSafety } from '../app/SafetyContext';
import { useBuilderData } from '../context/BuilderDataContext';
import { useApi } from '../lib/data';
import { ago, day } from '../lib/format';
import { href } from '../lib/router';
import type { Dashboard, Violation } from '../lib/types';
import { Bars, severityRows, Trend } from '../ui/charts';
import { Evidence } from '../ui/evidence';
import { cx, Empty, LinkButton, Loading, Notice, Page, Section, SeverityTag, StatusTag, STATUS_LABEL } from '../ui/kit';
import { Invites } from './Projects';

export const ACTION_TEXT: Record<string, string> = {
  detected: 'was detected', reported: 'was reported', confirm: 'was confirmed', reject: 'was marked a false positive', inspect: 'needs a site check', assign: 'was assigned',
  resolve: 'was marked resolved', close: 'was verified and closed', return: 'was sent back', reopen: 'was reopened', comment: 'has a new comment', escalate: 'was escalated', overdue: 'is overdue',
  severity: 'changed severity', evidence_deleted: 'had its image removed',
};

export const ViolationLine: React.FC<{ v: Violation; project?: boolean }> = ({ v, project }) => (
  <a href={href(`violations/${v.id}`)} className="flex items-center gap-3.5 border-t border-line px-4 py-2.5 first:border-t-0 hover:bg-sunken sm:px-5">
    <Evidence thumb src={v.evidence_url} boxes={v.boxes} severity={v.severity} label={v.label} className="h-12 w-16 shrink-0 rounded-sm" />
    <span className="min-w-0 flex-1"><span className="block truncate font-semibold">{v.label}</span><span className="block truncate text-[14px] text-soft">{[project && v.project_name, v.work_zone, ago(v.created_at)].filter(Boolean).join(', ')}</span></span>
    <span className="flex flex-col items-end gap-1"><SeverityTag value={v.severity} /><span className="hidden sm:block"><StatusTag value={v.status} overdue={v.overdue} /></span></span>
  </a>
);

export default function DashboardScreen() {
  const { project, projects, ready, error, reload, invites, can } = useSafety();
  const { currentUser } = useBuilderData();
  const { data: d, error: failed, reload: again } = useApi<Dashboard>(ready && projects.length ? `/dashboard${project ? `?project_id=${project.id}` : ''}` : null);
  const first = currentUser?.full_name?.split(' ')[0] ?? '';

  if (error && !projects.length) return <Page title="Dashboard"><Notice tone="error" onRetry={reload}>{error}</Notice></Page>;
  if (!ready) return <Page title="Dashboard"><Loading /></Page>;
  if (!projects.length) {
    return (
      <Page title={`Welcome, ${first}`}>
        <Invites />
        <div className="panel max-w-[640px] p-6"><h2 className="text-[21px]">{invites.length ? 'Or register your own project' : 'Register your first project'}</h2><p className="mt-1 text-soft">A project holds your site details, work zones, safety rules, cameras and team. It takes about five minutes, and an unfinished registration is saved as a draft.</p><LinkButton kind="primary" className="mt-4" href={href('projects/new')}>Register a project</LinkButton>{!invites.length && <p className="mt-4 text-[14px] text-soft">Expecting an invitation? It appears here when someone invites {currentUser?.email}.</p>}</div>
      </Page>);
  }

  const mine = project?.role === 'contractor' || (!project && projects.every(p => p.role === 'contractor'));
  const pid = project ? { project_id: project.id } : {};
  // What this person has to act on, in order of urgency. Zero rows are left out.
  const todo = d ? [
    { n: d.overdue, label: 'overdue corrective actions', to: href('violations', { overdue: 1 }), bad: true },
    { n: d.mine, label: 'assigned to you', to: href('violations', { assigned_to: 'me', status: 'assigned' }) },
    ...(can('violations.review', project?.id) ? [{ n: d.needs_review, label: 'waiting for review', to: href('violations', { status: 'needs_review' }) }] : []),
    { n: d.needs_inspection, label: 'need a check on site', to: href('violations', { status: 'needs_inspection' }) },
    ...(can('violations.assign', project?.id) ? [{ n: d.unassigned, label: 'confirmed but not assigned', to: href('violations', { status: 'confirmed' }) }] : []),
    ...(can('violations.verify', project?.id) ? [{ n: d.awaiting_verification, label: 'fixed, waiting for your verification', to: href('violations', { status: 'resolved' }) }] : []),
  ].filter(t => t.n > 0) : [];

  return (
    <Page wide title={mine ? 'My work' : project ? project.name : 'All projects'} lead={project ? `${project.location}. You are the ${project.role_label.toLowerCase()}.` : `${d?.active_projects ?? projects.length} active of ${projects.length} projects`}
      actions={<>{can('violations.report', project?.id) && <LinkButton href={href('violations', { report: 1 })}>Report a violation</LinkButton>}{can('monitoring.run', project?.id) && <LinkButton kind="primary" href={href('cameras')}>Open cameras</LinkButton>}</>}>
      <Invites />
      {failed && <Notice tone="error" onRetry={again} className="mb-4">{failed}</Notice>}
      {!d ? !failed && <Loading /> : (
        <div className="grid gap-4 lg:grid-cols-[minmax(0,1.65fr)_minmax(0,1fr)]">
          <div className="min-w-0 space-y-4">
            <section className="panel grid sm:grid-cols-[210px_minmax(0,1fr)]">
              <a href={href('violations', { status: 'open' })} className="border-b border-line px-5 py-4 hover:bg-sunken sm:border-b-0 sm:border-r"><span className="block text-soft">Open violations</span><span className="tabular block font-head text-[46px] font-semibold leading-none">{d.open}</span></a>
              <div className="px-5 py-3.5">
                {todo.length ? <ul className="grid gap-x-6 gap-y-1.5 md:grid-cols-2">{todo.map(t => <li key={t.label}><a href={t.to} className="group flex items-baseline gap-2"><strong className={cx('tabular min-w-6 text-right text-[19px] font-semibold', t.bad && 'text-critical')}>{t.n}</strong><span className="group-hover:underline">{t.label}</span></a></li>)}</ul>
                  : <p className="flex h-full items-center text-soft">Nothing is waiting for you right now.</p>}
              </div>
            </section>
            <Section flush title={mine ? 'Assigned to you' : 'Most urgent'} action={d.open > 0 && <a href={href('violations', { status: 'open', sort: 'severity' })} className="font-medium text-accent hover:underline">All open violations</a>}>
              {d.urgent.length ? d.urgent.map(v => <ViolationLine key={v.id} v={v} project={!project} />) : <Empty title="No open violations">{d.cameras.total || mine ? 'New findings and reports appear here.' : 'Add a camera, analyse a photo or report something you saw to get started.'}</Empty>}
            </Section>
            {!mine && <Section title="Last 30 days"><Trend stats={d.last_30_days} /></Section>}
            {!project && projects.length > 1 && <Section flush title="Projects"><div className="overflow-x-auto"><table className="datatable"><thead><tr><th>Project</th><th>Your role</th><th className="num">Open</th><th className="num">Critical</th><th className="num">Cameras</th></tr></thead><tbody>
              {[...projects].sort((a, b) => b.open_violations - a.open_violations).map(p => <tr key={p.id}><td><a href={href(`projects/${p.id}`)} className="font-semibold text-accent hover:underline">{p.name}</a></td><td>{p.role_label}</td><td className="num">{p.open_violations}</td><td className={cx('num', p.open_by_severity.critical && 'font-semibold text-critical')}>{p.open_by_severity.critical ?? 0}</td><td className="num">{p.cameras}</td></tr>)}</tbody></table></div></Section>}
          </div>
          <div className="min-w-0 space-y-4">
            <Section title="Open by severity"><Bars rows={severityRows(d.open_by_severity, s => href('violations', { status: 'open', severity: s, ...pid }))} empty="No open violations." /></Section>
            {!mine && <Section title="Cameras" action={<a href={href('cameras')} className="font-medium text-accent hover:underline">Manage</a>}>
              {d.cameras.total ? <p>{d.cameras.online} of {d.cameras.total} sending video{d.cameras.offline > 0 && <>, <strong className="font-semibold text-critical">{d.cameras.offline} offline</strong></>}{d.cameras.untested > 0 && `, ${d.cameras.untested} never connected`}.</p> : <p className="text-soft">No cameras yet.</p>}
            </Section>}
            <Section title="Upcoming inspections" action={<a href={href('inspections')} className="font-medium text-accent hover:underline">All</a>}>
              {d.inspections.length ? <ul className="space-y-2">{d.inspections.map(i => <li key={i.id}><a href={href(`inspections/${i.id}`)} className="group flex justify-between gap-3"><span className="min-w-0 truncate group-hover:underline">{i.title}</span><span className={cx('shrink-0', i.overdue ? 'font-semibold text-critical' : 'text-soft')}>{i.overdue ? 'Overdue' : day(i.scheduled_for)}</span></a></li>)}</ul> : <p className="text-soft">None scheduled.</p>}
            </Section>
            <Section title="Recent activity">
              {d.activity.length ? <ul className="space-y-2.5 text-[14.5px]">{d.activity.slice(0, 8).map(e => <li key={e.id}><a href={href(`violations/${e.violation_id}`)} className="group block"><span className="group-hover:underline">{e.label} {ACTION_TEXT[e.action] ?? STATUS_LABEL[e.to]?.toLowerCase()}</span><span className="block text-[13.5px] text-soft">{e.actor}, {ago(e.at)}</span></a></li>)}</ul> : <p className="text-soft">Nothing has happened yet.</p>}
            </Section>
          </div>
        </div>)}
    </Page>
  );
}
