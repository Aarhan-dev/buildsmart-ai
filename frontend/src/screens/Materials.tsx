import { useState } from 'react';
import { useOrg, useOrgUrl } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { explain, send, useApi } from '../lib/data';
import { qty } from '../lib/format';
import { href, navigate, useRoute } from '../lib/router';
import type { Row } from '../records/kinds';
import { Affixed, ProjectField, RecordForm, RefField, refreshRecords } from '../records/RecordForm';
import { RecordList, useTabs } from '../records/RecordList';
import { Button, Check, Choices, Dialog, Field, Notice, Page, Tabs, toast } from '../ui/kit';

const StockDialog = ({ onClose }: { onClose: () => void }) => {
  const url = useOrgUrl(); const { project } = useSafety(); const { canAny } = useOrg();
  const [f, setF] = useState({ kind: 'consumption' as 'transfer' | 'consumption' | 'adjustment', material: null as Row | null, from: project?.id ?? null as number | null, to: null as number | null, quantity: null as any, note: '' });
  const [busy, setBusy] = useState(false); const [error, setError] = useState('');
  const set = (c: Partial<typeof f>) => setF(x => ({ ...x, ...c }));
  const here = f.material?.places?.find((p: any) => (p.project_id ?? null) === f.from)?.quantity ?? 0;
  const save = async (e: React.FormEvent) => {
    e.preventDefault(); if (!f.material) { setError('Choose a material.'); return; } setBusy(true); setError('');
    try { await send('post', url('stock')!, { kind: f.kind, material_id: f.material.id, from_project: f.from, to_project: f.kind === 'transfer' ? f.to : null, quantity: f.quantity, note: f.note }); refreshRecords(); toast('Stock updated.'); onClose(); } catch (x) { setError(explain(x)); setBusy(false); }
  };
  return <Dialog title="Move or use stock" onClose={onClose}><form onSubmit={save} className="space-y-4">
    <Choices label="What happened" columns="sm:grid-cols-3" value={f.kind} onChange={kind => set({ kind })} options={[{ id: 'consumption', label: 'Used on site' }, { id: 'transfer', label: 'Moved' }, ...(canAny('procurement.create') ? [{ id: 'adjustment' as const, label: 'Counted' }] : [])]} />
    <Field label="Material"><RefField to="materials" value={f.material?.id ?? null} onChange={(_, row) => set({ material: row ?? null })} /></Field>
    <div className="grid gap-4 sm:grid-cols-2"><Field label={f.kind === 'transfer' ? 'From' : 'Where'} hint={f.material ? `${qty(here)} ${f.material.unit} there now` : undefined}><ProjectField value={f.from} onChange={from => set({ from })} none="Central store" /></Field>{f.kind === 'transfer' && <Field label="To"><ProjectField value={f.to} onChange={to => set({ to })} none="Central store" /></Field>}
      <Field label={f.kind === 'adjustment' ? 'Difference' : 'Quantity'} hint={f.kind === 'adjustment' ? 'Use a minus sign when there is less than recorded.' : undefined}><Affixed signed={f.kind === 'adjustment'} required unit={f.material?.unit} value={f.quantity} onChange={quantity => set({ quantity })} /></Field></div>
    <Field label={f.kind === 'adjustment' ? 'Reason' : 'Note'} optional={f.kind !== 'adjustment'}><input required={f.kind === 'adjustment'} maxLength={300} value={f.note} onChange={e => set({ note: e.target.value })} /></Field>
    {error && <Notice tone="error">{error}</Notice>}<div className="flex justify-end gap-2"><Button onClick={onClose}>Cancel</Button><Button type="submit" kind="primary" busy={busy}>Save</Button></div></form></Dialog>;
};

/** Turns approved requests of one project into a purchase order and marks them as ordered. */
const OrderRequests = ({ onClose }: { onClose: () => void }) => {
  const url = useOrgUrl(); const { project, projects } = useSafety();
  const [pid, setPid] = useState<number | null>(project?.id ?? (projects.length === 1 ? projects[0].id : null)); const [picked, setPicked] = useState<number[] | null>(null); const [go, setGo] = useState(false);
  const { data } = useApi<{ items: Row[] }>(pid ? url(`records/material-requests?status=approved&project_id=${pid}&size=100`) : null);
  const mats = useApi<{ items: Row[] }>(url('records/materials?size=200'));
  const rows = data?.items ?? []; const chosen = rows.filter(r => picked ? picked.includes(r.id) : true);
  const lines = Object.values(chosen.reduce((m, r) => { const l = m[r.material_id] ??= { material_id: r.material_id, material_name: r.material_name, quantity: 0, rate: mats.data?.items.find(x => x.id === r.material_id)?.unit_cost ?? 0 }; l.quantity += r.quantity; return m; }, {} as Record<number, any>));
  if (go) return <RecordForm kind="orders" title="Order approved requests" start={{ project_id: pid, tax_rate: 18, lines }} lock={['project_id']} onClose={onClose} onSaved={async o => { try { await send('post', url(`orders/${o.id}/requests`)!, { request_ids: chosen.map(r => r.id) }); } catch (e) { toast(explain(e), 'error'); } refreshRecords(); navigate(`materials/orders/${o.id}`); }} />;
  return <Dialog title="Order approved requests" onClose={onClose}><div className="space-y-4"><Field label="Project"><ProjectField required value={pid} onChange={v => { setPid(v); setPicked(null); }} /></Field>
    {pid && data && (rows.length ? <ul className="divide-y divide-line rounded-lg border border-line">{rows.map(r => <li key={r.id} className="px-3.5 py-2.5"><Check checked={chosen.includes(r)} onChange={v => setPicked((picked ?? rows.map(x => x.id)).filter(i => i !== r.id).concat(v ? r.id : []))}><span className="font-medium">{qty(r.quantity)} {r.material_name}</span>{r.reason && <span className="block text-[14px] text-soft">{r.reason}</span>}</Check></li>)}</ul> : <p className="text-soft">There is no approved request for this project.</p>)}
    <div className="flex justify-end gap-2"><Button onClick={onClose}>Cancel</Button><Button kind="primary" disabled={!chosen.length || !mats.data} onClick={() => setGo(true)}>Continue</Button></div></div></Dialog>;
};

export default function MaterialsScreen() {
  const { path, query } = useRoute(); const { canAny } = useOrg(); const { project } = useSafety(); const [open, setOpen] = useState<'' | 'stock' | 'order'>('');
  const tabs: [string, string, string][] = [['stock', 'Stock', 'materials'], ['requests', 'Requests', 'material-requests'], ['orders', 'Purchase orders', 'orders'], ['vendors', 'Vendors', 'vendors'], ['moves', 'Movements', 'stock-moves']];
  const { tab, id } = useTabs(path, query, tabs.map(t => t[0]));
  const kind = tabs.find(t => t[0] === tab)![2];
  return (
    <Page title="Materials" lead={project?.name ?? 'Central store and all projects'} actions={tab === 'stock' ? canAny('procurement.stock') && <Button onClick={() => setOpen('stock')}>Move or use stock</Button> : ['requests', 'orders'].includes(tab) && canAny('procurement.create') && <Button onClick={() => setOpen('order')}>Order approved requests</Button>}
      tabs={<Tabs value={tab} items={tabs.map(([t, label]) => ({ id: t, label, href: href(`materials/${t}`) }))} />}>
      <RecordList key={kind} kind={kind} list={`materials/${tab}`} id={id} />
      {open === 'stock' && <StockDialog onClose={() => setOpen('')} />}{open === 'order' && <OrderRequests onClose={() => setOpen('')} />}
    </Page>);
}
