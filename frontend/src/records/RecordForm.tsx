import React, { useEffect, useId, useMemo, useRef, useState } from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { useOrg, useOrgUrl } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { explain, invalidate, send, useApi } from '../lib/data';
import { currencySign, money } from '../lib/format';
import { Combo } from '../ui/Combo';
import { Button, Check, cx, Dialog, Field, Notice, toast } from '../ui/kit';
import { KINDS } from './kinds';
import type { FieldDef, Row } from './kinds';

/** Every list that can show a changed record or a figure made from it. */
export const refreshRecords = () => invalidate('/orgs/', '/projects', '/notifications', '/dashboard');

const QUICK = ['customers', 'vendors', 'contractors', 'materials', 'employees', 'milestones'];
const CREATE_PERM: Record<string, string> = { customers: 'customers.create', vendors: 'procurement.create', contractors: 'contractors.create', materials: 'procurement.create', employees: 'workforce.create', milestones: 'tasks.edit' };

/** Finds a record of another type, or adds one without leaving the form. */
export const RefField: React.FC<{ to: string; value: number | null; shown?: string | null; query?: string; onChange: (id: number | null, row?: Row) => void; preset?: Record<string, any>; disabled?: boolean; clearable?: boolean } & Record<string, any>> =
  ({ to, value, shown, query, onChange, preset, disabled, clearable = true, ...rest }) => {
    const url = useOrgUrl(); const { canAny } = useOrg();
    const [q, setQ] = useState<string | null>(null);
    const [picked, setPicked] = useState<string | null>(null);
    const [adding, setAdding] = useState<string | null>(null);
    const params = [`size=30`, query, q && `q=${encodeURIComponent(q)}`].filter(Boolean).join('&');
    const { data, loading } = useApi<{ items: Row[] }>(q === null ? null : url(`records/${to}?${params}`));
    const k = KINDS[to];
    const quick = QUICK.includes(to) && canAny(CREATE_PERM[to]);
    return <>
      <Combo {...rest} value={value} shown={picked ?? shown} disabled={disabled} clearable={clearable} loading={loading || q === null} onSearch={setQ} placeholder={`Choose ${/^[aeiou]/.test(k.one) ? 'an' : 'a'} ${k.one}`}
        items={(data?.items ?? []).map(r => ({ id: r.id, label: k.title(r), sub: k.sub?.(r) }))} onPick={c => { setPicked(c?.label ?? null); onChange(c ? Number(c.id) : null, data?.items.find(r => r.id === c?.id)); }}
        onCreate={quick ? text => setAdding(text) : undefined} createLabel={`Add a new ${k.one}`} />
      {adding !== null && <RecordForm kind={to} start={{ name: adding, ...preset }} onClose={() => setAdding(null)} onSaved={r => { setPicked(k.title(r)); onChange(r.id, r); }} />}
    </>;
  };

interface Person { user_id: number; name: string; role_label: string; capabilities: string[] }
/** Only people who could open the record are offered; the server checks the same. */
const CAN: Record<string, string[]> = { tasks: ['tasks.own', 'tasks.view'], 'site-notes': ['site.own', 'site.view'], findings: ['audits.view'], audits: ['audits.perform'], leads: ['sales.view'] };
/** People with a sign-in: the project's team when a project is known, otherwise the organisation. */
const PersonField: React.FC<{ kind: string; project: number | null; value: number | null; shown?: string; onChange: (v: number | null) => void } & Record<string, any>> = ({ kind, project, value, shown, onChange, ...rest }) => {
  const { canAny } = useOrg(); const url = useOrgUrl();
  const team = useApi<{ members: Person[] }>(project ? `/projects/${project}/members` : null);
  const all = useApi<{ people: (Person & { status: string })[] }>(!project && canAny('users.view') ? url('people') : null);
  const people = project ? team.data?.members : all.data?.people.filter(p => p.status === 'active');
  return <Combo {...rest} value={value} shown={shown} loading={team.loading || all.loading} placeholder="Choose a person" items={(people ?? []).filter(p => !CAN[kind] || CAN[kind].some(c => p.capabilities.includes(c))).map(p => ({ id: p.user_id, label: p.name, sub: p.role_label }))} onPick={c => onChange(c ? Number(c.id) : null)} />;
};

const cell = 'w-full rounded-md border border-line-strong bg-white px-2.5 py-1.5 focus:border-accent focus:outline-none focus:ring-3 focus:ring-accent/15';
const Totals: React.FC<{ subtotal: number; rate: number }> = ({ subtotal, rate }) => {
  const tax = Math.round(subtotal * (rate || 0)) / 100;
  return <dl className="ml-auto mt-3 grid w-full max-w-[280px] grid-cols-2 gap-y-0.5 text-right"><dt className="text-soft">Subtotal</dt><dd className="tabular">{money(subtotal)}</dd><dt className="text-soft">Tax {rate || 0}%</dt><dd className="tabular">{money(tax)}</dd><dt className="font-semibold">Total</dt><dd className="figure text-[18px]">{money(subtotal + tax)}</dd></dl>;
};
const cents = (n: number) => Math.round(n * 100) / 100;

const PriceLines: React.FC<{ lines: any[]; rate: number; onChange: (l: any[]) => void }> = ({ lines, rate, onChange }) => {
  const up = (i: number, c: object) => onChange(lines.map((l, j) => j === i ? { ...l, ...c } : l));
  return (
    <div>
      <div className="hidden gap-2 pb-1 text-[13px] text-soft sm:grid sm:grid-cols-[minmax(0,1fr)_76px_70px_112px_104px_34px]"><span>Description</span><span>Quantity</span><span>Unit</span><span>Rate</span><span className="text-right">Amount</span><span /></div>
      <ul className="space-y-2">{lines.map((l, i) => (
        <li key={i} className="grid grid-cols-[1fr_1fr_1.4fr_34px] items-center gap-2 max-sm:rounded-lg max-sm:border max-sm:border-line max-sm:p-2.5 sm:grid-cols-[minmax(0,1fr)_76px_70px_112px_104px_34px]">
          <input aria-label={`Description ${i + 1}`} placeholder="Description" value={l.description} onChange={e => up(i, { description: e.target.value })} className={cx(cell, 'col-span-4 sm:col-span-1')} />
          <input aria-label={`Quantity ${i + 1}`} type="number" min={0} step="any" value={l.quantity} onChange={e => up(i, { quantity: e.target.value })} className={cell} />
          <input aria-label={`Unit ${i + 1}`} placeholder="Unit" maxLength={20} value={l.unit ?? ''} onChange={e => up(i, { unit: e.target.value })} className={cell} />
          <input aria-label={`Rate ${i + 1}`} type="number" min={0} step="0.01" value={l.rate} onChange={e => up(i, { rate: e.target.value })} className={cell} />
          <span className="tabular hidden text-right sm:block">{money(cents(l.quantity * l.rate || 0))}</span>
          <button type="button" aria-label={`Remove line ${i + 1}`} disabled={lines.length === 1} onClick={() => onChange(lines.filter((_, j) => j !== i))} className="iconbtn disabled:opacity-30"><Trash2 size={16} /></button>
        </li>))}</ul>
      <Button small className="mt-2.5" onClick={() => onChange([...lines, { description: '', quantity: 1, unit: '', rate: 0 }])}><Plus size={15} aria-hidden="true" />Add a line</Button>
      <Totals subtotal={lines.reduce((s, l) => s + cents(l.quantity * l.rate || 0), 0)} rate={rate} />
    </div>);
};

const OrderLines: React.FC<{ lines: any[]; rate: number; onChange: (l: any[]) => void }> = ({ lines, rate, onChange }) => {
  const up = (i: number, c: object) => onChange(lines.map((l, j) => j === i ? { ...l, ...c } : l));
  return (
    <div>
      <div className="hidden gap-2 pb-1 text-[13px] text-soft sm:grid sm:grid-cols-[minmax(0,1fr)_96px_120px_110px_34px]"><span>Material</span><span>Quantity</span><span>Price per unit</span><span className="text-right">Amount</span><span /></div>
      <ul className="space-y-2">{lines.map((l, i) => (
        <li key={i} className="grid grid-cols-[1fr_1fr_34px] items-center gap-2 max-sm:rounded-lg max-sm:border max-sm:border-line max-sm:p-2.5 sm:grid-cols-[minmax(0,1fr)_96px_120px_110px_34px]">
          <div className="col-span-3 sm:col-span-1"><RefField to="materials" aria-label={`Material ${i + 1}`} value={l.material_id} shown={l.material_name} clearable={false} onChange={(id, row) => up(i, { material_id: id, material_name: row?.name, ...(row && !Number(l.rate) ? { rate: row.unit_cost } : {}) })} /></div>
          <input aria-label={`Quantity ${i + 1}`} type="number" min={0} step="any" value={l.quantity} onChange={e => up(i, { quantity: e.target.value })} className={cell} />
          <input aria-label={`Price ${i + 1}`} type="number" min={0} step="0.01" value={l.rate} onChange={e => up(i, { rate: e.target.value })} className={cell} />
          <span className="tabular hidden text-right sm:block">{money(cents(l.quantity * l.rate || 0))}</span>
          <button type="button" aria-label={`Remove line ${i + 1}`} disabled={lines.length === 1} onClick={() => onChange(lines.filter((_, j) => j !== i))} className="iconbtn disabled:opacity-30"><Trash2 size={16} /></button>
        </li>))}</ul>
      <Button small className="mt-2.5" onClick={() => onChange([...lines, { material_id: null, quantity: 1, rate: 0 }])}><Plus size={15} aria-hidden="true" />Add a material</Button>
      <Totals subtotal={lines.reduce((s, l) => s + cents(l.quantity * l.rate || 0), 0)} rate={rate} />
    </div>);
};

const Certificates: React.FC<{ list: any[]; onChange: (l: any[]) => void }> = ({ list, onChange }) => {
  const up = (i: number, c: object) => onChange(list.map((l, j) => j === i ? { ...l, ...c } : l));
  return <div className="space-y-2">{list.map((c, i) => <div key={i} className="grid grid-cols-[1fr_1fr_34px] gap-2 sm:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)_150px_34px]">
    <input aria-label={`Certificate ${i + 1}`} placeholder="Certificate or training" value={c.name} onChange={e => up(i, { name: e.target.value })} className={cx(cell, 'max-sm:col-span-3')} /><input aria-label={`Number ${i + 1}`} placeholder="Number" value={c.number ?? ''} onChange={e => up(i, { number: e.target.value })} className={cell} />
    <input aria-label={`Valid until ${i + 1}`} title="Valid until" type="date" value={c.expires_on ?? ''} onChange={e => up(i, { expires_on: e.target.value || null })} className={cell} /><button type="button" aria-label={`Remove certificate ${i + 1}`} onClick={() => onChange(list.filter((_, j) => j !== i))} className="iconbtn"><Trash2 size={16} /></button></div>)}
    <Button small onClick={() => onChange([...list, { name: '', number: '', expires_on: null }])}><Plus size={15} aria-hidden="true" />Add a certificate</Button></div>;
};

const Waiting: React.FC<{ project: number | null; self?: number; value: number[]; names: Record<number, string>; onChange: (v: number[]) => void }> = ({ project, self, value, names, onChange }) => {
  const [known, setKnown] = useState(names);
  if (!project) return <p className="text-soft">Choose the project first.</p>;
  return <div className="space-y-2">{value.length > 0 && <ul className="flex flex-wrap gap-1.5">{value.map(i => <li key={i} className="flex items-center gap-1 rounded-md bg-low-tint py-0.5 pl-2.5 pr-1 text-[14px]">{known[i] ?? `Task ${i}`}<button type="button" aria-label={`Remove ${known[i] ?? i}`} onClick={() => onChange(value.filter(x => x !== i))} className="px-1 text-soft hover:text-ink">×</button></li>)}</ul>}
    <RefField key={value.join()} to="tasks" aria-label="Add a task to wait for" value={null} query={`project_id=${project}&state=open`} onChange={(id, row) => { if (id && id !== self && !value.includes(id)) { setKnown(k => ({ ...k, [id]: row?.title })); onChange([...value, id]); } }} /></div>;
};

export const ProjectField: React.FC<{ value: number | null; onChange: (v: number | null) => void; only?: number[] | null; required?: boolean; none?: string } & Record<string, any>> = ({ value, onChange, only, required, none = 'None', ...rest }) => {
  const { projects } = useSafety();
  const list = only ? projects.filter(p => only.includes(p.id)) : projects;
  return <select {...rest} required={required} value={value ?? ''} onChange={e => onChange(Number(e.target.value) || null)} className={cx('field', rest.className)}><option value="">{required ? 'Choose a project' : none}</option>{list.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select>;
};

const MONEY_HELP = 'pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-soft';
/** One form for every record type, built from its definition. Server messages are shown as they come. */
export const RecordForm: React.FC<{ kind: string; row?: Row; start?: Record<string, any>; /** Fields decided by `start` that the person should not change. */ lock?: string[]; title?: string; createIn?: number[]; onClose: () => void; onSaved?: (r: Row) => void }> = ({ kind, row, start, lock, title, createIn, onClose, onSaved }) => {
  const k = KINDS[kind]; const url = useOrgUrl(); const { org, can, canAny } = useOrg(); const { project, projects } = useSafety();
  const form = useId();
  const initial = useMemo(() => {
    const base = row ?? { ...(k.project && project && (!createIn || createIn.includes(project.id) || can('project.create')) ? { project_id: project.id } : k.project && projects.length === 1 && kind !== 'expenses' ? { project_id: projects[0].id } : {}), ...k.start?.(), ...start };
    return Object.fromEntries(k.fields.map(f => [f.name, (base as any)[f.name] ?? (f.type === 'check' ? false : f.type === 'number' || f.type === 'money' || f.type === 'project' || f.type === 'person' || f.type === 'ref' ? null : f.type === 'tasks' || f.type === 'certificates' ? [] : '')]));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const [v, setV] = useState<Record<string, any>>(initial);
  const [busy, setBusy] = useState(false); const [error, setError] = useState('');
  const set = (name: string, value: any) => setV(x => ({ ...x, [name]: value, ...(name === 'project_id' && value !== x.project_id ? { milestone_id: 'milestone_id' in x ? null : undefined, ...('depends_on' in x ? { depends_on: [] } : {}) } : {}) }));
  // What a project or quotation already says is filled in; the person can still change it.
  const [known, setKnown] = useState<{ n: number; customer?: string }>({ n: 0 });
  const billTo = (id: number | null | undefined, name: string | null | undefined) => { if (!id || !k.fields.some(f => f.name === 'customer_id')) return; setV(x => ({ ...x, customer_id: id })); setKnown(x => ({ n: x.n + 1, customer: name ?? undefined })); };
  const pickProject = (id: number | null) => { set('project_id', id); if (['invoices', 'quotes'].includes(kind)) { const p = projects.find(x => x.id === id); billTo(p?.customer_id, p?.client); } };
  const pickRef = (f: FieldDef, id: number | null, picked?: Row) => {
    set(f.name, id);
    if (f.name !== 'quote_id' || !picked) return;
    if (!v.customer_id) billTo(picked.customer_id, picked.customer_name);
    if (v.lines?.every((l: any) => !l.description && !Number(l.rate)) && picked.lines?.length) setV(x => ({ ...x, lines: picked.lines.map((l: any) => ({ description: l.description, quantity: l.quantity, unit: l.unit ?? '', rate: l.rate })), tax_rate: picked.tax_rate }));
  };
  useEffect(() => { if (!row && v.project_id && !v.customer_id) pickProject(v.project_id); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  // A daily report starts from the attendance sheet of the same day.
  const crew = useApi<{ rows: { status: string | null }[] }>(kind === 'site-reports' && !row && v.project_id && v.day && canAny('workforce.view') ? url(`crew?project_id=${v.project_id}&day=${v.day}`) : null);
  const marked = crew.data?.rows.some(r => r.status) ? crew.data.rows.filter(r => r.status === 'present' || r.status === 'half_day').length : null;
  const filled = useRef<number | null>(null);
  useEffect(() => { if (!crew.data) return; const last = filled.current; filled.current = marked; setV(x => x.workers === null || x.workers === last ? { ...x, workers: marked } : x); }, [crew.data, marked]);
  const zones = projects.find(p => p.id === v.project_id)?.work_zones ?? [];
  const fields = k.fields.filter(f => !(row && f.once) && !lock?.includes(f.name) && (!f.when || f.when(v)));
  const save = async (e: React.FormEvent) => {
    e.preventDefault(); e.stopPropagation();
    const missing = fields.find(f => f.required && (f.type === 'ref' || f.type === 'project') && !v[f.name]);
    if (missing) { setError(`Choose a ${missing.label.toLowerCase()}.`); return; }
    if (v.lines?.some((l: any) => 'material_id' in l && !l.material_id)) { setError('Choose the material on every line.'); return; }
    setBusy(true); setError('');
    const body: Record<string, any> = { ...start };
    k.fields.forEach(f => { if (row && f.once) return; const x = f.when && !f.when(v) ? (f.type === 'ref' || f.type === 'money' || f.type === 'date' ? null : '') : v[f.name]; if (x !== undefined) body[f.name] = x === '' && ['number', 'money', 'ref', 'person', 'project', 'date'].includes(f.type ?? '') ? null : x; });
    // Empty numbers fall back to the server's own default.
    k.fields.forEach(f => { if (['number', 'money'].includes(f.type ?? '') && body[f.name] === null && !(row && f.name in row)) delete body[f.name]; else if (f.type === 'number' && body[f.name] === null) body[f.name] = 0; });
    if (body.lines) body.lines = body.lines.map((l: any) => 'material_id' in l ? { material_id: l.material_id, quantity: l.quantity, rate: l.rate || 0 } : { description: l.description, quantity: l.quantity, unit: l.unit ?? '', rate: l.rate || 0 });
    if (body.certifications) body.certifications = body.certifications.filter((c: any) => c.name.trim());
    try {
      const r = await send<Row>(row ? 'patch' : 'post', url(`records/${kind}${row ? `/${row.id}` : ''}`)!, body);
      refreshRecords(); toast(row ? 'Changes saved.' : `${k.one[0].toUpperCase()}${k.one.slice(1)} added.`); onSaved?.(r); onClose();
    } catch (err) { setError(explain(err)); setBusy(false); }
  };
  const input = (f: FieldDef): React.ReactElement<any> => {
    const value = v[f.name]; const text = { value: value ?? '', onChange: (e: any) => set(f.name, e.target.value), required: f.required };
    switch (f.type) {
      case 'long': return <textarea {...text} rows={3} maxLength={8000} />;
      case 'select': return <select {...text}>{f.options!.map(([a, b]) => <option key={a} value={a}>{b}</option>)}</select>;
      case 'date': return <input type="date" {...text} onChange={e => set(f.name, e.target.value || null)} />;
      case 'project': return <ProjectField value={value} onChange={pickProject} only={f.required ? createIn : null} required={f.required} none={kind === 'orders' ? 'Central store' : kind === 'audits' ? 'Whole organisation' : 'Company'} />;
      case 'person': return <PersonField kind={kind} project={v.project_id ?? start?.project_id ?? row?.project_id ?? null} value={value} shown={row?.[`${f.name.replace(/_id$/, '')}_name`] ?? undefined} onChange={x => set(f.name, x)} />;
      case 'ref': return <RefField key={f.name === 'customer_id' ? known.n : 0} to={f.to!} value={value} shown={(f.name === 'customer_id' && known.customer) || start?.[`${f.name}_shown`] || row?.[`${f.name.replace(/_id$/, '')}_name`]} query={f.query?.(v)} preset={f.to === 'milestones' ? { project_id: v.project_id } : undefined} onChange={(x, picked) => pickRef(f, x, picked)} />;
      case 'email': case 'tel': return <input type={f.type} {...text} autoComplete="off" />;
      case 'zone': return <input {...text} maxLength={200} list={`${form}-zones`} />;
      default: return <input {...text} maxLength={f.max ?? 200} autoComplete="off" list={f.suggest ? `${form}-${f.name}` : undefined} />;
    }
  };
  return (
    <Dialog wide={fields.length > 5 || fields.some(f => ['prices', 'orders'].includes(f.type ?? ''))} title={title ?? (row ? `Edit ${k.one}` : `New ${k.one}`)} onClose={onClose}>
      <form onSubmit={save}>
        <div className="grid gap-x-4 gap-y-4 sm:grid-cols-2">
          {fields.map(f => {
            const wide = f.wide && 'sm:col-span-2';
            if (f.type === 'check') return <div key={f.name} className={cx('self-end pb-2', wide)}><Check checked={!!v[f.name]} onChange={x => set(f.name, x)}>{f.label}</Check></div>;
            if (['prices', 'orders', 'certificates', 'tasks'].includes(f.type ?? '')) return (
              <fieldset key={f.name} className={cx('min-w-0', wide)}><legend className="mb-1.5 text-[14px] font-medium">{f.label}{!f.required && <span className="font-normal text-soft"> (optional)</span>}</legend>
                {f.type === 'prices' ? <PriceLines lines={v.lines} rate={Number(v.tax_rate) || 0} onChange={x => set('lines', x)} /> : f.type === 'orders' ? <OrderLines lines={v.lines} rate={Number(v.tax_rate) || 0} onChange={x => set('lines', x)} />
                  : f.type === 'certificates' ? <Certificates list={v[f.name]} onChange={x => set(f.name, x)} /> : <Waiting project={v.project_id ?? row?.project_id ?? null} self={row?.id} value={v[f.name]} names={Object.fromEntries((row?.waiting_for ?? []).map((t: any) => [t.id, t.title]))} onChange={x => set(f.name, x)} />}</fieldset>);
            if (f.type === 'money' || f.type === 'number') return (
              <Field key={f.name} className={cx(wide)} label={f.label} hint={f.name === 'workers' && marked !== null && v.workers === marked ? 'From the attendance sheet of this day.' : f.hint} optional={!f.required}><Affixed sign={f.type === 'money' ? currencySign() : undefined} unit={f.unit} value={v[f.name]} required={f.required} step={f.type === 'money' ? '0.01' : 'any'} onChange={(x: any) => set(f.name, x)} signed={f.name === 'floor'} /></Field>);
            return <Field key={f.name} className={cx(wide)} label={f.label} hint={f.hint} optional={!f.required && f.type !== 'select'}>{input(f)}</Field>;
          })}
        </div>
        {fields.filter(f => f.suggest).map(f => <datalist key={f.name} id={`${form}-${f.name}`}>{f.suggest!.map(s => <option key={s} value={s} />)}</datalist>)}
        {zones.length > 0 && <datalist id={`${form}-zones`}>{zones.map(z => <option key={z} value={z} />)}</datalist>}
        {error && <Notice tone="error" className="mt-4">{error}</Notice>}
        <div className="sticky bottom-0 -mx-5 -mb-5 mt-6 flex justify-end gap-2 border-t border-line bg-panel px-5 py-3.5"><Button onClick={onClose}>Cancel</Button><Button type="submit" kind="primary" busy={busy} disabled={!org}>{row ? 'Save changes' : `Add ${k.one}`}</Button></div>
      </form>
    </Dialog>);
};

/** A number with its currency or unit inside the field. */
export const Affixed: React.FC<{ sign?: string; unit?: string; value: any; onChange: (v: any) => void; step?: string; required?: boolean; signed?: boolean; id?: string; className?: string; autoFocus?: boolean } & Record<string, any>> = ({ sign, unit, value, onChange, step = 'any', required, signed, className, ...rest }) => (
  <span className="relative block">{sign && <span className={MONEY_HELP} aria-hidden="true">{sign}</span>}<input {...rest} type="number" inputMode="decimal" min={signed ? undefined : 0} step={step} required={required} value={value ?? ''} onChange={e => onChange(e.target.value === '' ? null : e.target.value)} className={cx('field tabular', className)} style={sign ? { paddingLeft: 18 + sign.length * 9 } : undefined} />{unit && <span aria-hidden="true" className="pointer-events-none absolute right-8 top-1/2 -translate-y-1/2 text-soft">{unit}</span>}</span>
);
