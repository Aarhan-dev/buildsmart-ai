import { useMemo } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { useOrgUrl } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { useApi } from '../lib/data';
import { day, iso, todayIso, utc } from '../lib/format';
import { href, navigate, useRoute } from '../lib/router';
import { Button, cx, Empty, Loading, Notice, Page } from '../ui/kit';
import { EVENT } from './blocks';
import type { CalendarEvent } from './blocks';

/** Everything with a date, in one month. */
export default function CalendarScreen() {
  const { query } = useRoute(); const url = useOrgUrl(); const { project } = useSafety();
  const at = query.get('month') || todayIso().slice(0, 7);
  const first = utc(`${at}-01`)!;
  const start = new Date(first); start.setDate(1 - (first.getDay() + 6) % 7);
  const days = Array.from({ length: 42 }, (_, i) => { const d = new Date(start); d.setDate(start.getDate() + i); return d; });
  const weeks = days[35].getMonth() === first.getMonth() ? 6 : 5;
  const shown = days.slice(0, weeks * 7);
  const { data, error, loading, reload } = useApi<CalendarEvent[]>(url(`calendar?date_from=${iso(shown[0])}&date_to=${iso(shown[shown.length - 1])}${project ? `&project_id=${project.id}` : ''}`));
  const kinds = [...new Set((data ?? []).map(e => e.kind))];
  const only = query.get('kind');
  const by = useMemo(() => { const m = new Map<string, CalendarEvent[]>(); (data ?? []).filter(e => !only || e.kind === only).forEach(e => m.set(e.day, [...(m.get(e.day) ?? []), e])); return m; }, [data, only]);
  const go = (n: number) => { const d = new Date(first); d.setMonth(d.getMonth() + n); navigate('calendar', { month: iso(d).slice(0, 7), kind: only }, true); };
  const today = todayIso(); const pick = query.get('day');
  const agenda = [...by.entries()].filter(([d]) => d.startsWith(at) && (!pick || d === pick)).sort(([a], [b]) => a.localeCompare(b));
  const Chip = ({ e }: { e: CalendarEvent }) => <a href={href(EVENT[e.kind].to(e.id))} title={`${EVENT[e.kind].label}: ${e.title}${e.project_name ? `, ${e.project_name}` : ''}`} className={cx('flex items-center gap-1.5 rounded px-1.5 py-[2px] text-[13px] leading-tight hover:bg-low-tint', e.done && 'text-soft line-through', !e.done && e.day < today && 'text-critical')}><span aria-hidden="true" className="h-2 w-2 shrink-0 rounded-[2px]" style={{ background: EVENT[e.kind].color }} /><span className="truncate">{e.title}</span></a>;
  return (
    <Page title={first.toLocaleDateString(undefined, { month: 'long', year: 'numeric' })} lead={project?.name ?? 'Tasks, milestones, audits, deliveries and invoices from all your projects'}
      actions={<><Button onClick={() => navigate('calendar', { kind: only }, true)}>Today</Button><span className="flex"><button type="button" aria-label="Previous month" onClick={() => go(-1)} className="btn btn-plain rounded-r-none !px-2.5"><ChevronLeft size={18} /></button><button type="button" aria-label="Next month" onClick={() => go(1)} className="btn btn-plain -ml-px rounded-l-none !px-2.5"><ChevronRight size={18} /></button></span></>}>
      {error && <Notice tone="error" onRetry={reload} className="mb-4">{error}</Notice>}
      {kinds.length > 1 && <div role="group" aria-label="Show" className="mb-3 flex flex-wrap gap-1.5">{kinds.map(k => <button key={k} type="button" aria-pressed={only === k} onClick={() => navigate('calendar', { month: at, kind: only === k ? null : k }, true)} className={cx('flex items-center gap-1.5 rounded-full border px-3 py-1 text-[14px]', only === k ? 'border-accent bg-tint font-medium' : 'border-line bg-panel hover:border-line-strong')}><span aria-hidden="true" className="h-2.5 w-2.5 rounded-[3px]" style={{ background: EVENT[k].color }} />{EVENT[k].label}</button>)}</div>}
      <div className="panel hidden overflow-hidden md:block">
        <div className="grid grid-cols-7 border-b border-line bg-sunken text-[13px] text-soft">{shown.slice(0, 7).map(d => <div key={+d} className="px-3 py-2">{d.toLocaleDateString(undefined, { weekday: 'short' })}</div>)}</div>
        <div className={cx('grid grid-cols-7 gap-px bg-line', loading && 'opacity-60')}>{shown.map(d => { const k = iso(d); const list = by.get(k) ?? []; const out = d.getMonth() !== first.getMonth(); return (
          <div key={k} className={cx('min-h-[112px] min-w-0 px-1.5 pb-1.5 pt-1', out ? 'bg-sunken' : 'bg-panel')}><div className="flex justify-end"><span className={cx('tabular grid h-6 min-w-6 place-items-center rounded-full px-1 text-[13.5px]', k === today ? 'bg-accent font-semibold text-white' : out ? 'text-faint' : 'text-soft')}>{d.getDate()}</span></div>
            {list.slice(0, 4).map(e => <Chip key={`${e.kind}${e.id}`} e={e} />)}{list.length > 4 && <button type="button" onClick={() => navigate('calendar', { month: at, kind: only, day: k })} className="px-1.5 text-[13px] font-medium text-accent hover:underline">{list.length - 4} more</button>}</div>); })}</div>
      </div>
      <div className={cx('panel mt-4', !pick && 'md:hidden')}>
        {pick && <div className="flex items-center justify-between border-b border-line px-5 py-3"><h2 className="text-[17.5px]">{day(pick)}</h2><button type="button" onClick={() => navigate('calendar', { month: at, kind: only }, true)} className="text-[14px] font-semibold text-accent hover:underline">Close</button></div>}
        {loading ? <div className="px-4"><Loading /></div> : agenda.length ? <ul className="divide-y divide-line">{agenda.map(([d, list]) => <li key={d} className="grid grid-cols-[62px_minmax(0,1fr)] px-4 py-3"><span className="leading-tight"><span className="figure block text-[21px]">{utc(d)!.getDate()}</span><span className="text-[13px] text-soft">{utc(d)!.toLocaleDateString(undefined, { weekday: 'short' })}</span></span><span className="space-y-1">{list.map(e => <Chip key={`${e.kind}${e.id}`} e={e} />)}</span></li>)}</ul> : <Empty title="Nothing planned this month">Anything with a due date appears here by itself.</Empty>}
      </div>
    </Page>);
}
