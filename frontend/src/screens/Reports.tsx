import { useState } from 'react';
import { useSafety } from '../app/SafetyContext';
import { download, useApi } from '../lib/data';
import { day, plural } from '../lib/format';
import { href, navigate, useRoute } from '../lib/router';
import type { Row, Stats } from '../lib/types';
import { Bars, severityRows, Trend } from '../ui/charts';
import { Button, cx, DateRange, Figures, Loading, Notice, Page, Section } from '../ui/kit';

const iso = (d: Date) => d.toLocaleDateString('sv');
const RANGES: [string, number][] = [['Last 7 days', 7], ['Last 30 days', 30], ['Last 90 days', 90], ['Last 12 months', 365]];

const Table: React.FC<{ title: string; rows: Row[]; note?: string }> = ({ title, rows, note }) => rows.length ? (
  <Section flush title={title} note={note}><div className="overflow-x-auto"><table className="datatable"><thead><tr><th>Name</th><th className="num">Total</th><th className="num">Open</th><th className="num">Resolved</th><th className="num">Overdue</th></tr></thead><tbody>{rows.map(r => <tr key={r.id}><td>{r.name}</td><td className="num">{r.total}</td><td className="num">{r.open}</td><td className="num">{r.resolved}</td><td className={cx('num', r.overdue > 0 && 'font-semibold text-critical')}>{r.overdue}</td></tr>)}</tbody></table></div></Section>) : null;

export default function ReportsScreen() {
  const { project, withCap } = useSafety();
  const { query } = useRoute();
  const to = query.get('to') || iso(new Date()); const from = query.get('from') || iso(new Date(Date.now() - 29 * 86400000));
  const params = `${project ? `project_id=${project.id}&` : ''}date_from=${from}&date_to=${to}`;
  const { data: s, error, loading, reload } = useApi<Stats>(withCap('reports.view').length ? `/reports/summary?${params}` : null);
  const [busy, setBusy] = useState(''); const [problem, setProblem] = useState('');
  const set = (f: string, t: string) => { if (f && t) navigate('reports', { from: f, to: t }, true); };
  const get = async (kind: 'safety.pdf' | 'violations.csv') => { setBusy(kind); setProblem(''); try { await download(`/reports/${kind}?${params}`, kind === 'safety.pdf' ? `safety-report-${from}-${to}.pdf` : `violations-${from}-${to}.csv`); } catch (e: any) { setProblem(e.message); } finally { setBusy(''); } };
  const active = RANGES.find(([, n]) => to === iso(new Date()) && from === iso(new Date(Date.now() - (n - 1) * 86400000)))?.[1];
  const c = s?.corrective; const i = s?.inspections;
  return (
    <Page title="Safety reports" lead={project?.name ?? 'All projects you can report on'} actions={<><Button busy={busy === 'violations.csv'} disabled={!s} onClick={() => get('violations.csv')}>Download CSV</Button><Button kind="primary" busy={busy === 'safety.pdf'} disabled={!s} onClick={() => get('safety.pdf')}>Download PDF</Button></>}>
      <div className="mb-4 flex flex-wrap items-center gap-2"><div role="group" aria-label="Period" className="scroll-thin flex max-w-full gap-0.5 overflow-x-auto rounded-lg border border-line bg-panel p-0.5">{RANGES.map(([t, n]) => <button key={n} type="button" aria-pressed={active === n} className={cx('whitespace-nowrap rounded-md px-3 py-1.5 text-[14px] font-medium transition-colors', active === n ? 'bg-accent text-white' : 'text-soft hover:text-ink')} onClick={() => set(iso(new Date(Date.now() - (n - 1) * 86400000)), iso(new Date()))}>{t}</button>)}</div>
        <DateRange label="Other period" from={active ? '' : from} to={active ? '' : to} future={false} onChange={(a, b) => a || b ? set(a || from, b || to) : navigate('reports', undefined, true)} /></div>
      {(error || problem) && <Notice tone="error" onRetry={error ? reload : undefined} className="mb-4">{error || problem}</Notice>}{loading && <Loading />}
      {s && c && i && <div className="grid gap-4 lg:grid-cols-2">
        <Figures className="lg:col-span-2" items={[{ label: 'Violations recorded', value: s.total, href: href('violations', { date_from: from, date_to: to }) }, { label: 'Still open', value: s.open, href: href('violations', { status: 'open', date_from: from, date_to: to }) }, { label: 'Overdue', value: s.overdue, tone: s.overdue ? 'critical' : undefined, href: href('violations', { overdue: 1, date_from: from, date_to: to }) }, { label: 'Resolved', value: s.resolved }, { label: 'Inspections completed', value: i.scheduled ? `${i.completed} of ${i.scheduled}` : '0' }]} />
        <Section title="Over time" className="lg:col-span-2"><Trend stats={s} /></Section>
        <Section title="By severity"><Bars rows={severityRows(s.by_severity, x => href('violations', { severity: x, date_from: from, date_to: to }))} /></Section>
        <Section title="By type"><Bars rows={s.by_category.map(x => ({ id: x.id, name: x.name, value: x.total, href: href('violations', { category: x.id, date_from: from, date_to: to }) }))} /></Section>
        <Section title="Corrective action"><ul className="space-y-1.5"><li>{c.median_hours_to_resolve === null ? 'Nothing was resolved in this period.' : <>Half of the resolved violations were fixed within <strong className="font-semibold">{c.median_hours_to_resolve < 1 ? 'an hour' : c.median_hours_to_resolve < 48 ? `${c.median_hours_to_resolve} hours` : `${(c.median_hours_to_resolve / 24).toFixed(1)} days`}</strong>.</>}</li>{c.with_due_date > 0 && <li><strong className="font-semibold">{c.on_time} of {c.with_due_date}</strong> were resolved by their due date.</li>}</ul></Section>
        <Section title="Inspections and review"><ul className="space-y-1.5"><li>{i.scheduled ? <><strong className="font-semibold">{i.completed} of {i.scheduled}</strong> planned inspections completed{i.completed > 0 && `, with ${plural(i.items_failed, 'failed item')}`}.</> : 'No inspections were planned.'}</li><li>{s.ai_review.reviewed ? <>Reviewers confirmed <strong className="font-semibold">{s.ai_review.confirmed} of {s.ai_review.reviewed}</strong> automatic findings. {s.false_positives > 0 && `${s.false_positives} ${s.false_positives === 1 ? 'was a false positive and is' : 'were false positives and are'} not counted above.`}</> : 'No automatic findings were reviewed.'}</li></ul></Section>
        {!project && <Table title="By project" rows={s.by_project} />}<Table title="By camera" rows={s.by_camera} /><Table title="By contractor" rows={s.by_contractor} note="Violations assigned to members with the contractor role." /><Table title="By responsible person" rows={s.by_assignee} />
        <p className="text-[14px] text-soft lg:col-span-2">Figures count records created from {day(from)} to {day(to)}. A low number can mean a safe site, or little monitoring. This is not a compliance certificate.</p>
      </div>}
    </Page>);
}
