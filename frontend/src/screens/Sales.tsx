import React, { useState } from 'react';
import { Plus } from 'lucide-react';
import { useOrg, useOrgUrl } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { explain, send, useApi } from '../lib/data';
import { currencySign, due, money, moneyShort, plural, todayIso } from '../lib/format';
import { href, navigate, useRoute } from '../lib/router';
import { STAGES } from '../records/kinds';
import type { Row } from '../records/kinds';
import { RecordDrawer } from '../records/RecordDrawer';
import { Affixed, ProjectField, RecordForm, refreshRecords } from '../records/RecordForm';
import { RecordList, useTabs } from '../records/RecordList';
import { StepDialog } from '../records/steps';
import { Bars, Share } from '../ui/charts';
import { Avatar, Button, Confirm, cx, Dialog, Field, Loading, Notice, Page, Section, Tabs, toast } from '../ui/kit';
import { Pipeline, SalesStrip, useSales } from './blocks';

const Board: React.FC<{ id?: number }> = ({ id }) => {
  const url = useOrgUrl(); const { query } = useRoute();
  const { data, error, loading, reload } = useApi<{ items: Row[]; can_create: boolean }>(url('records/leads?size=200&state=open&sort=follow_up_on'));
  const [drag, setDrag] = useState<Row | null>(null); const [over, setOver] = useState(''); const [moved, setMoved] = useState<Record<number, string>>({}); const [ask, setAsk] = useState<{ lead: Row; to: 'won' | 'lost' } | null>(null);
  const save = async (l: Row, body: object) => { await send('patch', url(`records/leads/${l.id}`)!, body); refreshRecords(); };
  const drop = async (l: Row, stage: string) => {
    if (l.stage === stage) return;
    if (stage === 'won' || stage === 'lost') { setAsk({ lead: l, to: stage }); return; }
    setMoved(m => ({ ...m, [l.id]: stage })); try { await save(l, { stage }); } catch (e) { toast(explain(e), 'error'); } setMoved(m => { const { [l.id]: _, ...r } = m; return r; });
  };
  const target = (s: string) => ({ onDragOver: (e: React.DragEvent) => { if (drag) { e.preventDefault(); setOver(s); } }, onDragLeave: () => setOver(o => o === s ? '' : o), onDrop: (e: React.DragEvent) => { e.preventDefault(); if (drag) void drop(drag, s); setDrag(null); setOver(''); } });
  if (error) return <Notice tone="error" onRetry={reload}>{error}</Notice>;
  if (loading || !data) return <Loading />;
  return <>
    <div className="scroll-thin -mx-4 overflow-x-auto px-4 pb-3 sm:-mx-7 sm:px-7"><div className="grid min-w-[920px] grid-cols-5 gap-3">{STAGES.slice(0, 5).map(([s, label]) => { const cards = data.items.filter(l => (moved[l.id] ?? l.stage) === s); return (
      <section key={s} aria-label={label} {...target(s)} className={cx('min-h-[300px] rounded-xl p-2 transition-colors', over === s ? 'bg-tint ring-2 ring-accent/40' : 'bg-low-tint/70')}>
        <h2 className="flex items-baseline justify-between px-2 pb-2 pt-1 text-[15.5px]">{label}<span className="tabular text-[13.5px] font-medium text-soft">{cards.length ? moneyShort(cards.reduce((t, l) => t + l.value, 0)) : ''}</span></h2>
        <ul className="space-y-2">{cards.map(l => <li key={l.id} draggable={l.can_edit} onDragStart={e => { setDrag(l); e.dataTransfer.setData('text/plain', l.title); }} onDragEnd={() => { setDrag(null); setOver(''); }} className={cx(l.can_edit && 'cursor-grab', drag?.id === l.id && 'opacity-40')}><a href={href(`sales/${l.id}`)} draggable={false} className="block rounded-lg border border-line bg-panel p-3 shadow-card transition-shadow hover:border-line-strong hover:shadow-pop">
          <span className="block font-medium leading-snug">{l.title}</span><span className="block truncate text-[13.5px] text-soft">{l.customer_name || l.contact_name}</span><span className="mt-2 flex items-center justify-between gap-2"><span className="figure text-[16px]">{moneyShort(l.value)}</span>{l.assigned_to_name && <span title={l.assigned_to_name}><Avatar name={l.assigned_to_name} size={24} /></span>}</span>
          {l.follow_up_on && <span className={cx('mt-1 block text-[13.5px]', l.follow_up_on < todayIso() ? 'font-semibold text-critical' : 'text-soft')}>Follow up {due(l.follow_up_on)}</span>}</a></li>)}{!cards.length && <li className="px-2 py-5 text-center text-[14px] text-soft">Empty</li>}</ul>
      </section>); })}</div></div>
    {drag && <div className="fixed inset-x-4 bottom-5 z-40 mx-auto grid max-w-[620px] grid-cols-2 gap-3">{([['won', 'Won', 'border-ok bg-ok-tint text-ok'], ['lost', 'Lost', 'border-critical bg-critical-tint text-critical']] as const).map(([s, label, look]) => <div key={s} {...target(s)} className={cx('rounded-xl border-2 border-dashed py-5 text-center font-head text-[19px] font-semibold', look, over === s && 'border-solid shadow-pop')}>{label}</div>)}</div>}
    {ask?.to === 'won' && <StepDialog kind="leads" row={ask.lead} step="convert" onClose={() => setAsk(null)} />}
    {ask?.to === 'lost' && <Confirm title="Why was it lost?" action="Mark as lost" danger reason={{ label: 'Reason', required: true }} onClose={() => setAsk(null)} onConfirm={async n => { try { await save(ask.lead, { stage: 'lost', lost_reason: n }); } catch (e) { throw new Error(explain(e)); } }} />}
    {id !== undefined && <RecordDrawer key={id} kind="leads" id={id} onClose={() => navigate('sales')} />}
    {query.get('new') === 'leads' && <RecordForm kind="leads" onClose={() => navigate('sales', undefined, true)} />}
  </>;
};

const Generate = ({ onClose }: { onClose: () => void }) => {
  const url = useOrgUrl(); const { project } = useSafety();
  const [f, setF] = useState<Record<string, any>>({ project_id: project?.id ?? null, building: '', first_floor: 1, last_floor: 4, per_floor: 4, unit_type: '', area: 0, price: 0 }); const [busy, setBusy] = useState(false); const [error, setError] = useState('');
  const num = (k: string, label: string, extra: object = {}) => <Field label={label}><Affixed value={f[k]} onChange={v => setF(x => ({ ...x, [k]: v }))} required {...extra} /></Field>;
  const count = (Number(f.last_floor) - Number(f.first_floor) + 1) * Number(f.per_floor);
  const save = async (e: React.FormEvent) => { e.preventDefault(); setBusy(true); setError(''); try { const r = await send('post', url('units/generate')!, f); refreshRecords(); toast(`${plural(r.created, 'unit')} added${r.skipped ? `, ${r.skipped} already existed` : ''}.`); onClose(); } catch (x) { setError(explain(x)); setBusy(false); } };
  return <Dialog title="Add a whole building" onClose={onClose}><form onSubmit={save} className="space-y-4"><p className="text-soft">Units are numbered by floor: 101, 102, 201 and so on. You can change each one afterwards.</p><div className="grid gap-4 sm:grid-cols-2"><Field label="Project"><ProjectField required value={f.project_id} onChange={v => setF(x => ({ ...x, project_id: v }))} /></Field><Field label="Building or tower" optional><input maxLength={60} value={f.building} onChange={e => setF(x => ({ ...x, building: e.target.value }))} /></Field>{num('first_floor', 'First floor', { signed: true })}{num('last_floor', 'Last floor', { signed: true })}{num('per_floor', 'Units per floor')}<Field label="Type" optional><input placeholder="2 BHK" maxLength={60} value={f.unit_type} onChange={e => setF(x => ({ ...x, unit_type: e.target.value }))} /></Field>{num('area', 'Area of each')}{num('price', 'List price of each', { sign: currencySign() })}</div>
    {error && <Notice tone="error">{error}</Notice>}<div className="flex justify-end gap-2"><Button onClick={onClose}>Cancel</Button><Button type="submit" kind="primary" busy={busy} disabled={!(count > 0)}>Add {count > 0 ? count : ''} units</Button></div></form></Dialog>;
};

const UNIT_LOOK: Record<string, string> = { available: 'border-ok/50 bg-ok-tint text-ok', held: 'border-medium/40 bg-medium-tint text-medium', booked: 'border-accent/40 bg-tint text-accent-strong', sold: 'border-plate-line bg-plate text-white' };
/** The building as it stands: top floor first, each unit in its place. */
const Stack = () => {
  const url = useOrgUrl(); const { project } = useSafety();
  const { data } = useApi<{ items: Row[]; total: number }>(project ? url(`records/units?project_id=${project.id}&size=200&sort=floor`) : null);
  if (!data?.items.length) return null;
  const buildings = [...new Set(data.items.map(u => u.building || ''))].sort();
  return <Section title={project!.name} note={data.total > 200 ? 'The first 200 units' : undefined} className="mb-4" action={<ul className="flex flex-wrap gap-3 text-[13.5px] text-soft">{[['available', 'Available'], ['held', 'On hold'], ['booked', 'Booked'], ['sold', 'Sold']].map(([k, t]) => <li key={k} className="flex items-center gap-1.5"><span aria-hidden="true" className={cx('h-3 w-3 rounded-[3px] border', UNIT_LOOK[k])} />{t}</li>)}</ul>}>
    <div className="scroll-thin flex gap-8 overflow-x-auto pb-2">{buildings.map(b => { const units = data.items.filter(u => (u.building || '') === b); const floors = [...new Set(units.map(u => u.floor as number))].sort((x, y) => y - x); return <div key={b} className="shrink-0">{b && <h3 className="mb-1.5 text-[16px]">{b}</h3>}<div className="space-y-1 border-b-2 border-ink pb-1">{floors.map(f => <div key={f} className="flex items-center gap-1"><span className="tabular w-8 text-right text-[13px] text-soft">{f}</span>{units.filter(u => u.floor === f).sort((x, y) => String(x.number).localeCompare(String(y.number), undefined, { numeric: true })).map(u => <a key={u.id} href={href(`sales/units/${u.id}`)} title={`${u.number}, ${u.unit_type || 'unit'}, ${money(u.agreed_price || u.price)}${u.customer_name ? `, ${u.customer_name}` : ''}`} className={cx('tabular grid h-8 min-w-[52px] place-items-center rounded border px-1.5 text-[13.5px] font-medium hover:ring-2 hover:ring-accent/40', UNIT_LOOK[u.status])}>{u.number}</a>)}</div>)}</div></div>; })}</div></Section>;
};
const Figures = () => {
  const { data: s } = useSales(); if (!s) return <Loading />;
  const u = (k: string) => s.units[k] ?? { count: 0, value: 0 };
  return <><SalesStrip /><div className="grid gap-4 lg:grid-cols-2"><Pipeline /><Section title="Where leads come from" note="Last 12 months"><Bars empty="Record the source of each lead to compare them." rows={s.sources.map(x => ({ id: x.source, name: x.source, value: x.leads, note: `(${x.won} won)` }))} /></Section>
    <Section title="Units by status" className="lg:col-span-2"><Share empty="No units recorded." parts={[['available', 'Available', 'var(--color-ok)'], ['held', 'On hold', 'var(--color-amber)'], ['booked', 'Booked', 'var(--color-accent)'], ['sold', 'Sold', 'var(--color-ink)']].map(([k, label, color]) => ({ id: k, label, color, value: u(k).count, text: `${u(k).count}, ${moneyShort(u(k).value)}`, href: href('sales/units', { status: k }) }))} /></Section></div></>;
};

export default function SalesScreen() {
  const { path, query } = useRoute(); const { canAny } = useOrg(); const [gen, setGen] = useState(false);
  const tabs: [string, string][] = [['pipeline', 'Pipeline'], ['list', 'All leads'], ['quotes', 'Quotations'], ['units', 'Units'], ['figures', 'Figures']];
  const { tab, id } = useTabs(path, query, tabs.map(t => t[0]));
  return (
    <Page title="Sales" lead="Enquiries, quotations and units for sale" actions={tab === 'pipeline' && canAny('sales.create') ? <Button kind="primary" onClick={() => navigate('sales', { new: 'leads' }, true)}><Plus size={17} aria-hidden="true" />New lead</Button> : tab === 'units' && canAny('sales.edit') && <Button onClick={() => setGen(true)}>Add a whole building</Button>}
      tabs={<Tabs value={tab} items={tabs.map(([t, label]) => ({ id: t, label, href: href(t === 'pipeline' ? 'sales' : `sales/${t}`) }))} />}>
      {tab === 'pipeline' && <Board id={id} />}{tab === 'list' && <RecordList kind="leads" list="sales/list" id={id} />}{tab === 'quotes' && <RecordList kind="quotes" list="sales/quotes" id={id} />}{tab === 'units' && <><Stack /><RecordList kind="units" list="sales/units" id={id} /></>}{tab === 'figures' && <Figures />}
      {gen && <Generate onClose={() => setGen(false)} />}
    </Page>);
}
