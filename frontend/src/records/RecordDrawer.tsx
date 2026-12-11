import React, { useState } from 'react';
import { Paperclip, Pencil, Printer, Trash2 } from 'lucide-react';
import { useOrg, useOrgUrl } from '../app/OrgContext';
import { explain, invalidate, send, useApi } from '../lib/data';
import { day, dayTime, media, money, qty } from '../lib/format';
import { href, navigate } from '../lib/router';
import { Avatar, Button, Confirm, cx, Drawer, LinkButton, Loading, Notice, Progress, Skeleton, Tag, toast } from '../ui/kit';
import { KINDS, KindTag, STEPS } from './kinds';
import type { Row } from './kinds';
import { RecordForm, refreshRecords } from './RecordForm';
import { StepDialog } from './steps';

const VIEW: Record<string, string[]> = { leads: ['sales.view'], quotes: ['sales.view'], units: ['sales.view', 'portal.view'], invoices: ['finance.view', 'portal.view'], expenses: ['finance.view', 'finance.own'], payments: ['finance.view', 'finance.own', 'portal.view'], tasks: ['tasks.view', 'tasks.own'], audits: ['audits.view'], contracts: ['contractors.view', 'finance.own'], orders: ['procurement.view'], assignments: ['workforce.view', 'workforce.own'], attendance: ['workforce.view', 'workforce.own'], 'stock-moves': ['procurement.view'], 'material-requests': ['procurement.view'] };

const Head: React.FC<{ children: React.ReactNode; action?: React.ReactNode }> = ({ children, action }) => <div className="mb-2 mt-7 flex items-baseline justify-between gap-3"><h3 className="text-[16.5px]">{children}</h3>{action}</div>;

/** Records that belong to this one: a customer's invoices, an employee's attendance. */
const Related: React.FC<{ kind: string; by: string; title: string; id: number }> = ({ kind, by, title, id }) => {
  const url = useOrgUrl(); const { canAny } = useOrg(); const k = KINDS[kind];
  const { data } = useApi<{ items: Row[]; total: number }>(canAny(...(VIEW[kind] ?? [])) ? url(`records/${kind}?${by}=${id}&size=8`) : null);
  if (!data?.total) return null;
  const amount = (r: Row) => kind === 'payments' ? money(r.amount) : 'total' in r ? money(r.total) : 'amount' in r ? money(r.amount) : kind === 'contracts' ? money(r.value) : kind === 'units' ? money(r.agreed_price || r.price) : kind === 'stock-moves' ? qty(r.quantity) : '';
  const name = (r: Row) => kind === 'attendance' ? k.sub!(r) : kind === 'assignments' ? r.project_name : k.title(r);
  const row = (r: Row) => <><span className="min-w-0 flex-1 truncate font-medium">{name(r)}{['payments', 'expenses', 'audits'].includes(kind) && <span className="pl-2 text-[13.5px] font-normal text-soft">{day(r.paid_on ?? r.spent_on ?? r.scheduled_on)}</span>}</span>{k.tag?.(r) && <KindTag kind={kind} r={r} />}<span className="tabular whitespace-nowrap">{amount(r)}</span></>;
  return <section><Head action={data.total > 8 && <span className="text-[13.5px] text-soft">Latest 8 of {data.total}</span>}>{title}</Head>
    <ul className="overflow-hidden rounded-lg border border-line">{data.items.map(r => <li key={r.id} className="border-t border-line first:border-t-0">{['attendance', 'stock-moves'].includes(kind) ? <span className="flex items-center gap-3 px-3.5 py-2">{row(r)}</span> : <a href={href(`${k.at}/${r.id}`)} className="flex items-center gap-3 px-3.5 py-2 hover:bg-[#f7f9ff]">{row(r)}</a>}</li>)}</ul></section>;
};

const Lines: React.FC<{ r: Row; order?: boolean }> = ({ r, order }) => (
  <section><Head>{order ? 'Materials' : 'Items'}</Head><div className="overflow-x-auto rounded-lg border border-line"><table className="datatable"><thead><tr><th>{order ? 'Material' : 'Description'}</th><th className="num">Quantity</th>{order && <th className="num">Received</th>}<th className="num hidden sm:table-cell">Rate</th><th className="num">Amount</th></tr></thead>
    <tbody>{r.lines.map((l: any, i: number) => <tr key={i}><td>{l.material_name ?? l.description}</td><td className="num whitespace-nowrap">{qty(l.quantity)} {l.unit}<span className="block text-[13px] text-soft sm:hidden">at {money(l.rate)}</span></td>{order && <td className={cx('num', l.received >= l.quantity ? 'text-ok' : 'text-soft')}>{qty(l.received)}</td>}<td className="num hidden sm:table-cell">{money(l.rate)}</td><td className="num">{money(l.amount ?? l.quantity * l.rate)}</td></tr>)}</tbody>
    <tfoot>{[['Subtotal', r.subtotal], [`Tax ${r.tax_rate}%`, r.tax], ['Total', r.total]].map(([t, v], i) => <tr key={t as string} className={i === 2 ? 'font-semibold' : 'text-soft'}><td className="hidden !border-0 sm:table-cell" /><td colSpan={order ? 3 : 2} className="num !border-0 !py-1">{t}</td><td className="num !border-0 !py-1">{money(v as number)}</td></tr>)}</tfoot></table></div></section>);

interface Note { id: number; author: string; body: string; channel: string; file_name: string | null; file_url: string | null; at: string }
const Conversation: React.FC<{ kind: string; id: number }> = ({ kind, id }) => {
  const url = useOrgUrl()(`records/${kind}/${id}/comments`);
  const { data } = useApi<{ can_comment: boolean; items: Note[] }>(url);
  const [text, setText] = useState(''); const [file, setFile] = useState<File | null>(null); const [busy, setBusy] = useState(false); const [error, setError] = useState('');
  const post = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError(''); const b = new FormData(); b.append('body', text); if (file) b.append('file', file);
    try { await send('post', url!, b, { timeout: 0 }); setText(''); setFile(null); invalidate(url!); } catch (x) { setError(explain(x)); } finally { setBusy(false); }
  };
  return <section><Head>Comments and evidence</Head>
    {data?.can_comment && <form onSubmit={post} className="rounded-lg border border-line-strong focus-within:border-accent focus-within:ring-3 focus-within:ring-accent/15"><textarea aria-label="Comment" rows={2} placeholder="Write a comment" value={text} onChange={e => setText(e.target.value)} className="block w-full resize-y rounded-t-lg bg-transparent px-3.5 py-2.5 outline-none" />
      <div className="flex items-center justify-between gap-3 px-2 pb-2"><label className="flex min-w-0 cursor-pointer items-center gap-1.5 rounded px-1.5 py-1 text-[14px] font-medium text-soft hover:text-accent focus-within:text-accent"><Paperclip size={16} aria-hidden="true" /><span className="truncate">{file ? file.name : 'Attach a photo or file'}</span><input type="file" className="sr-only" accept=".pdf,.png,.jpg,.jpeg,.webp,.doc,.docx,.xls,.xlsx,.csv,.txt" onChange={e => setFile(e.target.files?.[0] ?? null)} /></label><Button small type="submit" busy={busy} disabled={!text.trim() && !file}>Post</Button></div></form>}
    {error && <Notice tone="error" className="mt-2">{error}</Notice>}
    {!data ? <Skeleton className="mt-3 h-10" /> : <ul className="mt-3.5 space-y-3.5">{data.items.map(c => <li key={c.id} className="flex gap-3"><Avatar name={c.author} size={30} /><div className="min-w-0 flex-1"><p className="text-[14px]"><strong className="font-semibold">{c.author}</strong> <span className="text-soft">{dayTime(c.at)}</span></p>{c.body && <p className="whitespace-pre-line break-words">{c.body}</p>}
      {c.file_url && (/\.(png|jpe?g|webp)$/i.test(c.file_name ?? '') ? <a href={media(c.file_url)} target="_blank" rel="noreferrer"><img src={media(c.file_url)} alt={c.file_name ?? 'Attachment'} loading="lazy" className="mt-1.5 max-h-48 rounded-md border border-line" /></a> : <a href={media(c.file_url)} target="_blank" rel="noreferrer" className="mt-1 inline-flex items-center gap-1.5 font-medium text-accent hover:underline"><Paperclip size={15} aria-hidden="true" />{c.file_name}</a>)}</div></li>)}
      {!data.items.length && !data.can_comment && <li className="text-soft">No comments yet.</li>}</ul>}</section>;
};

/** Findings of an audit, with their own steps. */
const Findings: React.FC<{ audit: Row }> = ({ audit }) => {
  const url = useOrgUrl(); const [adding, setAdding] = useState(false);
  const { data } = useApi<{ items: Row[]; can_create: boolean }>(url(`records/findings?audit_id=${audit.id}&size=100`));
  return <section><Head action={data?.can_create && audit.can_edit && audit.status !== 'cancelled' && <Button small onClick={() => setAdding(true)}>Add a finding</Button>}>Findings</Head>
    {data?.items.length ? <ul className="overflow-hidden rounded-lg border border-line">{data.items.map(f => <li key={f.id} className="border-t border-line first:border-t-0"><a href={href(`audits/findings/${f.id}`)} className="flex items-center gap-3 px-3.5 py-2.5 hover:bg-[#f7f9ff]"><span className="min-w-0 flex-1"><span className="block font-medium">{f.title}</span><span className="block text-[13.5px] text-soft">{f.assigned_to_name ?? 'Nobody responsible'}</span></span><KindTag kind="findings" r={f} /></a></li>)}</ul> : <p className="text-soft">{data ? 'Nothing recorded yet.' : 'Loading'}</p>}
    {adding && <RecordForm kind="findings" start={{ audit_id: audit.id, project_id: audit.project_id }} onClose={() => setAdding(false)} />}</section>;
};

/** One record beside its list: facts, next steps, what belongs to it, and the conversation. */
export const RecordDrawer: React.FC<{ kind: string; id: number; onClose: () => void; extra?: (r: Row) => React.ReactNode }> = ({ kind, id, onClose, extra }) => {
  const k = KINDS[kind]; const url = useOrgUrl();
  const { data: r, error, status, reload } = useApi<Row>(url(`records/${kind}/${id}`));
  const [step, setStep] = useState(''); const [editing, setEditing] = useState(false); const [removing, setRemoving] = useState(false);
  if (!r) return <Drawer label={k.one} title={<h2 className="text-[20px]">{error ? 'Not available' : <Skeleton className="h-6 w-48" />}</h2>} onClose={onClose}>{error ? <Notice tone="error" onRetry={status === 404 ? undefined : reload}>{error}</Notice> : <Loading />}</Drawer>;
  const facts = k.facts(r).filter(([, v]) => v !== null && v !== undefined && v !== '' && v !== false);
  const steps = (r.actions ?? []).filter(a => STEPS[kind]?.[a]);
  const editable = r.can_edit && k.fields.length > 0 && !({ invoices: r.status !== 'draft', orders: r.status !== 'draft', expenses: r.status === 'approved', quotes: !['draft', 'sent'].includes(r.status), findings: r.status !== 'open', 'material-requests': r.status !== 'requested' } as Record<string, boolean>)[kind];
  const deletable = r.can_delete && !['payments', 'stock-moves'].includes(kind) && !(['invoices', 'orders', 'quotes'].includes(kind) && r.status !== 'draft') && !(kind === 'expenses' && r.status === 'approved') && !(kind === 'material-requests' && r.status !== 'requested') && !(kind === 'leads' && r.project_id);
  const drop = k.deleteLabel?.(r) ?? 'Delete';
  const printable = ['invoices', 'quotes', 'orders'].includes(kind);
  const p = r.performance;
  return (
    <Drawer label={k.title(r)} onClose={onClose} wide={printable || !!k.related}
      title={<><div className="flex flex-wrap items-center gap-2.5"><h2 className="break-words text-[22px] leading-tight">{k.title(r)}</h2><KindTag kind={kind} r={r} /></div>{k.sub?.(r) && <p className="mt-0.5 text-soft">{k.sub(r)}</p>}</>}
      footer={(steps.length > 0 || editable || deletable || printable) && <>
        <span className="mr-auto flex gap-1">{deletable && <button type="button" onClick={() => setRemoving(true)} className="btn btn-sm text-soft hover:text-critical"><Trash2 size={16} aria-hidden="true" />{drop}</button>}</span>
        {printable && <LinkButton href={href(`print/${kind}/${id}`)}><Printer size={16} aria-hidden="true" />Print</LinkButton>}
        {editable && <Button onClick={() => setEditing(true)}><Pencil size={15} aria-hidden="true" />Edit</Button>}
        {[...steps].sort((a, b) => Number(STEPS[kind][a].kind === 'primary') - Number(STEPS[kind][b].kind === 'primary')).map(a => <Button key={a} kind={STEPS[kind][a].kind === 'primary' && a === steps.find(x => STEPS[kind][x].kind === 'primary') ? 'primary' : 'plain'} onClick={() => setStep(a)}>{STEPS[kind][a].label}</Button>)}</>}>
      {kind === 'tasks' && <div className="mb-5"><div className="mb-1.5 flex justify-between text-[14px]"><span className="text-soft">Progress</span><span className="tabular font-semibold">{r.progress}%</span></div><Progress value={r.progress} tone={r.status === 'done' ? 'ok' : r.overdue ? 'critical' : 'accent'} /></div>}
      {r.waiting_for?.length > 0 && <Notice tone="warn" className="mb-5">Waits for {r.waiting_for.map((t: any, i: number) => <React.Fragment key={t.id}>{i > 0 && ', '}<a href={href(`tasks/${t.id}`)} className="font-semibold underline">{t.title}</a></React.Fragment>)}</Notice>}
      <dl className="grid grid-cols-[minmax(104px,150px)_minmax(0,1fr)] gap-x-4 gap-y-2">{facts.map(([a, b]) => <React.Fragment key={a}><dt className="text-soft">{a}</dt><dd className="min-w-0 break-words">{b}</dd></React.Fragment>)}</dl>
      {p && p.tasks > 0 && <section><Head>Delivery record</Head><div className="grid grid-cols-3 gap-px overflow-hidden rounded-lg border border-line bg-line">{[['Tasks done', `${p.done} of ${p.tasks}`], ['On time', p.on_time_rate === null ? 'Not known yet' : `${p.on_time_rate}%`], ['Late now', p.late]].map(([a, b]) => <div key={a as string} className="bg-panel px-3.5 py-2.5"><span className="block text-[13px] text-soft">{a}</span><span className={cx('figure', typeof b === 'string' && b.length > 10 ? 'text-[15px]' : 'text-[20px]', a === 'Late now' && p.late > 0 && 'text-critical')}>{b}</span></div>)}</div></section>}
      {(k.long ?? []).filter(([f]) => r[f]).map(([f, t]) => <section key={f}><Head>{t}</Head><p className="whitespace-pre-line break-words">{r[f]}</p></section>)}
      {Array.isArray(r.lines) && <Lines r={r} order={kind === 'orders'} />}
      {r.certifications?.length > 0 && <section><Head>Certificates</Head><ul className="overflow-hidden rounded-lg border border-line">{r.certifications.map((c: any, i: number) => { const late = c.expires_on && c.expires_on < new Date().toLocaleDateString('sv'); return <li key={i} className="flex items-center justify-between gap-3 border-t border-line px-3.5 py-2 first:border-t-0"><span><span className="font-medium">{c.name}</span>{c.number && <span className="text-soft"> {c.number}</span>}</span>{c.expires_on ? <Tag tone={late ? 'critical' : 'ok'}>{late ? 'Expired' : 'Valid until'} {day(c.expires_on)}</Tag> : <span className="text-soft">No end date</span>}</li>; })}</ul></section>}
      {kind === 'materials' && r.places?.length > 0 && <section><Head>Where it is</Head><ul className="overflow-hidden rounded-lg border border-line">{r.places.map((x: any) => <li key={x.project_id ?? 0} className="flex justify-between border-t border-line px-3.5 py-2 first:border-t-0"><span>{x.name}</span><span className="tabular font-semibold">{qty(x.quantity)} {r.unit}</span></li>)}</ul></section>}
      {kind === 'audits' && <Findings audit={r} />}
      {extra?.(r)}
      {k.related?.map(x => <Related key={x.kind} {...x} id={id} />)}
      {k.comments && <Conversation kind={kind} id={id} />}
      {step && <StepDialog kind={kind} row={r} step={step} onClose={() => setStep('')} />}
      {editing && <RecordForm kind={kind} row={r} onClose={() => setEditing(false)} />}
      {removing && <Confirm title={`${drop} this ${k.one}?`} action={drop} danger={drop === 'Delete'} onClose={() => setRemoving(false)} onConfirm={async () => { try { await send('delete', url(`records/${kind}/${id}`)!); } catch (x) { throw new Error(explain(x)); } if (drop === 'Delete') onClose(); refreshRecords(); toast(drop === 'Delete' ? 'Deleted.' : drop === 'Archive' ? 'Archived.' : 'Restored.'); }}>
        {drop === 'Delete' ? <><strong className="font-semibold text-ink">{k.title(r)}</strong> is removed for good, together with its comments and files.</> : drop === 'Archive' ? 'It disappears from lists and can be restored at any time. Records that use it stay as they are.' : 'It appears in lists again.'}</Confirm>}
    </Drawer>);
};
/** Closes a record by going back to the list it was opened from, keeping the filters. */
export const closeTo = (list: string, query: URLSearchParams) => navigate(list, Object.fromEntries([...query.entries()].filter(([k]) => k !== 'new')));
