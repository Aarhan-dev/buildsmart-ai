import React, { useEffect, useState } from 'react';
import { ArrowDown, ArrowUp, Download, Plus, Search, X } from 'lucide-react';
import { useOrg, useOrgUrl } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { download, useApi } from '../lib/data';
import { navigate, useRoute } from '../lib/router';
import { Button, cx, DateRange, Empty, Loading, Notice, Pager, toast } from '../ui/kit';
import { KINDS } from './kinds';
import type { Row } from './kinds';
import { RecordDrawer } from './RecordDrawer';
import { RecordForm } from './RecordForm';

const EXPORTS: Record<string, string> = { invoices: 'finance.export', expenses: 'finance.export', payments: 'finance.export', budgets: 'finance.export', leads: 'sales.export', quotes: 'sales.export', units: 'sales.export' };
const FROM = { md: 'hidden md:table-cell', lg: 'hidden lg:table-cell', xl: 'hidden xl:table-cell' };
const SIZE = 25;

export interface ListProps { kind: string; list: string; id?: number; fixed?: Record<string, string | number>; tools?: React.ReactNode; extra?: (r: Row) => React.ReactNode; start?: Record<string, any>; lock?: string[]; children?: (items: Row[], open: (r: Row) => void) => React.ReactNode; canAdd?: boolean; addLabel?: string }
/** The list page every record type shares: search, filters in the address, sorting, export, and the open record beside it. */
export const RecordList: React.FC<ListProps> = ({ kind, list, id, fixed, tools, extra, start, lock, children, canAdd = true, addLabel }) => {
  const k = KINDS[kind]; const url = useOrgUrl(); const { canAny } = useOrg(); const { project } = useSafety();
  const { query } = useRoute();
  const stateKey = k.stateKey ?? 'state';
  const keys = ['q', stateKey, 'sort', 'date_from', 'date_to', ...(k.filters ?? []).map(f => f.key)];
  const params = new URLSearchParams({ size: String(SIZE), page: query.get('page') || '1' });
  keys.forEach(x => { const v = query.get(x) ?? (x === stateKey && !query.get('status') ? k.first : ''); if (v && v !== 'all') params.set(x, v); });
  if (project && k.project) params.set('project_id', String(project.id));
  Object.entries(fixed ?? {}).forEach(([a, b]) => params.set(a, String(b)));
  const { data, error, loading, refreshing, reload } = useApi<{ items: Row[]; total: number; page: number; can_create: boolean; create_in: number[] }>(url(`records/${kind}?${params}`));
  const current = () => Object.fromEntries([...query.entries()].filter(([x]) => x !== 'new' && x !== 'tab'));
  const set = (c: Record<string, string | number | null>) => navigate(list, { ...current(), page: null, ...c }, true);
  const [text, setText] = useState(query.get('q') ?? '');
  useEffect(() => { const t = setTimeout(() => { if (text.trim() !== (query.get('q') ?? '')) set({ q: text.trim() || null }); }, 280); return () => clearTimeout(t); }, [text]); // eslint-disable-line react-hooks/exhaustive-deps
  const active = keys.some(x => x !== 'sort' && query.get(x));
  const sort = query.get('sort') ?? '';
  const open = (r: Row) => navigate(`${list}/${r.id}`, current());
  const adding = query.get('new') === kind;
  const add = canAdd && data?.can_create && k.fields.length > 0;
  const [busy, setBusy] = useState(false);
  const exportCsv = async () => { setBusy(true); params.delete('size'); params.delete('page'); try { await download(url(`export/${kind}.csv?${params}`)!, `${kind}-${new Date().toLocaleDateString('sv')}.csv`); } catch (e: any) { toast(e.message, 'error'); } finally { setBusy(false); } };
  // With one project chosen, repeating its name on every row says nothing.
  const single = !!project && !!k.project; const cols = single ? k.cols.filter(c => c.key !== 'project') : k.cols; const shown = (r: Row) => single ? { ...r, project_name: null } as Row : r;
  const clickable = k.cols.length > 0 && !['stock-moves', 'attendance'].includes(kind);

  return (
    <>
      <div className="panel">
        <div className="flex flex-wrap items-center gap-2 border-b border-line p-3">
          {k.find && <div className="relative w-full sm:w-52 2xl:w-64"><Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-soft" aria-hidden="true" /><input type="search" aria-label={k.find} placeholder={k.find} value={text} onChange={e => setText(e.target.value)} className="field !min-h-[36px] !py-1.5 !pl-9" /></div>}
          {k.states && <div role="group" aria-label="Show" className="scroll-thin flex max-w-full gap-0.5 overflow-x-auto rounded-lg bg-page p-0.5">{k.states.map(([v, t]) => { const on = (query.get(stateKey) ?? (query.get('status') ? 'all' : k.first) ?? '') === v; return <button key={v} type="button" aria-pressed={on} onClick={() => set({ [stateKey]: v === k.first ? null : v || null })} className={cx('whitespace-nowrap rounded-md px-2.5 py-[5px] text-[14px] font-medium transition-colors', on ? 'bg-panel text-ink shadow-card ring-1 ring-line' : 'text-soft hover:text-ink')}>{t}</button>; })}</div>}
          {k.filters?.map(f => <select key={f.key} aria-label={f.label} value={query.get(f.key) ?? ''} onChange={e => set({ [f.key]: e.target.value || null })} className="field !min-h-[36px] !w-auto !py-1.5"><option value="">{f.label}</option>{f.options.map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select>)}
          {k.dates && <DateRange label={k.dates} from={query.get('date_from') ?? ''} to={query.get('date_to') ?? ''} onChange={(a, b) => set({ date_from: a || null, date_to: b || null })} />}
          {active && <button type="button" onClick={() => { setText(''); navigate(list, undefined, true); }} className="inline-flex items-center gap-1 px-1.5 text-[14px] font-medium text-accent hover:underline"><X size={14} aria-hidden="true" />Clear</button>}
          <span className="ml-auto flex flex-wrap items-center gap-2">{tools}
            {!!data?.total && canAny(EXPORTS[kind] ?? 'none') && <Button small busy={busy} onClick={exportCsv}><Download size={15} aria-hidden="true" />Export</Button>}
            {add && <Button small kind="primary" onClick={() => navigate(list, { ...current(), new: kind }, true)}><Plus size={16} aria-hidden="true" />{addLabel ?? `New ${k.one}`}</Button>}</span>
        </div>
        {error && <div className="p-4"><Notice tone="error" onRetry={reload}>{error}</Notice></div>}
        {loading ? <div className="px-4"><Loading /></div> : data && (data.items.length ? (
          <div className={cx('transition-opacity', refreshing && 'opacity-70')}>
            {children ? children(data.items, open) : (
              <div className="overflow-x-auto"><table className="datatable">
                <thead><tr>{cols.map(c => { const key = c.sort === false ? null : c.sort ?? c.key; const on = key && sort.replace('-', '') === key; return (
                  <th key={c.key} aria-sort={on ? (sort.startsWith('-') ? 'descending' : 'ascending') : undefined} className={cx(c.num && 'num', c.from && FROM[c.from])}>{key ? <button type="button" onClick={() => set({ sort: on && !sort.startsWith('-') ? `-${key}` : key })} className={cx('inline-flex items-center gap-1 hover:text-ink', on && 'font-semibold text-ink')}>{c.label}{on && (sort.startsWith('-') ? <ArrowDown size={13} aria-hidden="true" /> : <ArrowUp size={13} aria-hidden="true" />)}</button> : c.label}</th>); })}</tr></thead>
                <tbody>{data.items.map(r => (
                  <tr key={r.id} className={cx(clickable && 'rowlink', r.id === id && 'bg-tint')} onClick={clickable ? e => { if (!(e.target as HTMLElement).closest('a,button,input')) open(r); } : undefined}>
                    {cols.map((c, i) => <td key={c.key} className={cx(c.num && 'num', c.from && FROM[c.from])}>{i === 0 && clickable ? <button type="button" onClick={() => open(r)} className="block w-full text-left">{c.cell ? c.cell(shown(r)) : r[c.key]}</button> : c.cell ? c.cell(shown(r)) : r[c.key]}</td>)}
                  </tr>))}</tbody></table></div>)}
            <Pager skip={(data.page - 1) * SIZE} limit={SIZE} total={data.total} onChange={s => set({ page: s / SIZE + 1 })} />
          </div>
        ) : <Empty icon={k.icon} title={active ? `No ${k.many} match` : `No ${k.many} yet`} action={active ? <Button onClick={() => { setText(''); navigate(list, undefined, true); }}>Clear filters</Button> : add && <Button kind="primary" onClick={() => navigate(list, { new: kind }, true)}>{addLabel ?? `Add a${/^[aeiou]/.test(k.one) ? 'n' : ''} ${k.one}`}</Button>}>{active ? 'Try another search or fewer filters.' : `${k.empty}${project && k.project ? ` You are looking at ${project.name}.` : ''}`}</Empty>)}
      </div>
      {id !== undefined && <RecordDrawer key={id} kind={kind} id={id} extra={extra} onClose={() => navigate(list, current())} />}
      {adding && data && <RecordForm kind={kind} start={start} lock={lock} createIn={data.create_in} onClose={() => navigate(list, current(), true)} onSaved={r => { if (['invoices', 'quotes', 'orders', 'audits', 'employees'].includes(kind)) setTimeout(() => navigate(`${list}/${r.id}`)); }} />}
    </>);
};

/** `finance/invoices/12`, `finance/invoices`, `materials?tab=requests` and `tasks/12` all find their tab and record. */
export const useTabs = (path: string[], query: URLSearchParams, tabs: string[]): { tab: string; id?: number } => {
  const b = path[1]; const wanted = b && tabs.includes(b) ? b : query.get('tab');
  const tab = wanted && tabs.includes(wanted) ? wanted : tabs[0];
  const raw = b && tabs.includes(b) ? path[2] : b;
  return { tab, id: raw && /^\d+$/.test(raw) ? Number(raw) : undefined };
};
