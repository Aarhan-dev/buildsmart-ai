import React, { useState } from 'react';
import { useOrg, useOrgUrl } from '../app/OrgContext';
import { explain, send } from '../lib/data';
import { currencySign, money, qty, todayIso } from '../lib/format';
import { navigate } from '../lib/router';
import { Button, Check, Choices, cx, Dialog, Field, Notice, toast } from '../ui/kit';
import { STEPS } from './kinds';
import type { Row } from './kinds';
import { Affixed, refreshRecords } from './RecordForm';

/** Collects what one step needs and runs it. The server decides whether it is allowed. */
export const StepDialog: React.FC<{ kind: string; row: Row; step: string; onClose: () => void }> = ({ kind, row, step, onClose }) => {
  const spec = STEPS[kind][step]; const url = useOrgUrl(); const { can } = useOrg();
  const [note, setNote] = useState(''); const [busy, setBusy] = useState(false); const [error, setError] = useState('');
  const [pay, setPay] = useState<{ amount: any; paid_on: string; method: string; reference: string }>({ amount: row.balance ?? null, paid_on: todayIso(), method: 'Bank transfer', reference: '' });
  const [progress, setProgress] = useState({ status: row.status === 'todo' ? 'in_progress' : row.status, value: row.progress ?? 0 });
  const [got, setGot] = useState<Record<number, any>>(() => Object.fromEntries((step === 'receive' ? row.lines : []).map((l: any) => [l.material_id, l.quantity - l.received])));
  const [project, setProject] = useState({ on: can('project.create'), name: row.title ?? '', start: todayIso(), end: '' });
  const run = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError('');
    try {
      let r: any;
      if (step === 'pay') r = await send('post', url('records/payments')!, { ...pay, [kind === 'invoices' ? 'invoice_id' : 'expense_id']: row.id });
      else r = await send('post', url(`records/${kind}/${row.id}/${step}`)!, {
        note, ...(step === 'progress' ? { status: progress.status, progress: Number(progress.value) } : {}), ...(step === 'receive' ? { lines: Object.entries(got).filter(([, q]) => Number(q) > 0).map(([material_id, quantity]) => ({ material_id: Number(material_id), quantity })) } : {}),
        ...(step === 'convert' && project.on ? { project_name: project.name, start_date: project.start, end_date: project.end || null } : {}) });
      refreshRecords(); toast(spec.done); onClose();
      if (r?.converted?.project_id) navigate(`projects/${r.converted.project_id}`);
    } catch (x) { setError(explain(x)); setBusy(false); }
  };
  const blocked = step === 'progress' && progress.status === 'blocked';
  return (
    <Dialog title={spec.title} onClose={onClose}>
      <form onSubmit={run} className="space-y-4">
        {spec.text && <p className="text-soft">{spec.text}</p>}
        {step === 'pay' && <>
          <Notice>{kind === 'invoices' ? 'Record money you have received.' : 'Record money you have already paid.'} SafeSite 360 keeps the record; it does not transfer money.</Notice>
          <div className="grid gap-4 sm:grid-cols-2"><Field label="Amount" hint={`${money(row.balance)} is still due.`}><Affixed sign={currencySign()} step="0.01" required value={pay.amount} onChange={v => setPay(p => ({ ...p, amount: v }))} /></Field><Field label="Date"><input type="date" required max={todayIso()} value={pay.paid_on} onChange={e => setPay(p => ({ ...p, paid_on: e.target.value }))} /></Field>
            <Field label="Method"><select value={pay.method} onChange={e => setPay(p => ({ ...p, method: e.target.value }))}>{['Bank transfer', 'UPI', 'Card', 'Cheque', 'Cash', 'Other'].map(m => <option key={m}>{m}</option>)}</select></Field><Field label="Reference" optional hint="Transaction or cheque number."><input maxLength={200} value={pay.reference} onChange={e => setPay(p => ({ ...p, reference: e.target.value }))} /></Field></div></>}
        {step === 'progress' && <>
          <Choices label="Status" columns="sm:grid-cols-3" value={progress.status} onChange={status => setProgress(p => ({ status, value: status === 'submitted' ? 100 : Math.min(95, p.value) }))} options={[{ id: 'in_progress', label: 'In progress' }, { id: 'blocked', label: 'Blocked' }, { id: 'submitted', label: 'Finished' }]} />
          {progress.status !== 'submitted' ? <div><label htmlFor="step-p" className="flex items-baseline justify-between font-medium">Progress<span className="figure text-[22px]">{progress.value}%</span></label><input id="step-p" type="range" min={0} max={95} step={5} value={progress.value} onChange={e => setProgress(p => ({ ...p, value: Number(e.target.value) }))} className="mt-1 w-full accent-accent" /></div> : <p className="text-soft">The person who accepts work on this project gets a notification.</p>}
          <Field label={blocked ? 'What is in the way?' : 'Note'} optional={!blocked}><textarea rows={3} required={blocked} value={note} onChange={e => setNote(e.target.value)} /></Field></>}
        {step === 'receive' && <ul className="divide-y divide-line border-y border-line">{row.lines.map((l: any) => { const open = l.quantity - l.received; return <li key={l.material_id} className="grid grid-cols-[minmax(0,1fr)_120px] items-center gap-3 py-2.5"><span><span className="block font-medium">{l.material_name}</span><span className="text-[13.5px] text-soft">{open > 0 ? `${qty(open)} of ${qty(l.quantity)} still expected` : 'Complete'}</span></span><input aria-label={`Delivered: ${l.material_name}`} type="number" min={0} max={open} step="any" disabled={open <= 0} value={got[l.material_id] ?? ''} onChange={e => setGot(g => ({ ...g, [l.material_id]: e.target.value }))} className="field tabular" /></li>; })}</ul>}
        {step === 'convert' && <>
          <p className="text-soft">{row.customer_id ? `${row.customer_name} stays the customer.` : `${row.contact_name || row.title} becomes a customer with the contact details on this lead.`} Quotations move along.</p>
          {can('project.create') && <Check checked={project.on} onChange={on => setProject(p => ({ ...p, on }))}>Create the project now</Check>}
          {project.on && <div className="grid gap-4 sm:grid-cols-2"><Field label="Project name" className="sm:col-span-2"><input required minLength={2} value={project.name} onChange={e => setProject(p => ({ ...p, name: e.target.value }))} /></Field><Field label="Start"><input type="date" required value={project.start} onChange={e => setProject(p => ({ ...p, start: e.target.value }))} /></Field><Field label="Expected completion"><input type="date" required min={project.start} value={project.end} onChange={e => setProject(p => ({ ...p, end: e.target.value }))} /></Field></div>}</>}
        {(spec.note || step === 'receive') && <Field label={spec.note ?? 'Delivery note'} optional={!spec.need}><textarea rows={step === 'receive' ? 2 : 3} required={spec.need} value={note} onChange={e => setNote(e.target.value)} /></Field>}
        {error && <Notice tone="error">{error}</Notice>}
        <div className="flex justify-end gap-2"><Button onClick={onClose}>Cancel</Button><Button type="submit" kind={spec.kind === 'danger' ? 'danger' : 'primary'} busy={busy} className={cx()}>{step === 'progress' ? 'Save' : step === 'convert' ? 'Mark as won' : spec.label}</Button></div>
      </form>
    </Dialog>);
};
