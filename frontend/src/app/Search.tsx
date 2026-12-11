import { useEffect, useMemo, useRef, useState } from 'react';
import { CornerDownLeft, Plus, Search as Icon } from 'lucide-react';
import { useApi } from '../lib/data';
import { navigate } from '../lib/router';
import { cx, Spinner } from '../ui/kit';
import { useCreate } from './create';
import { useNav } from './nav';
import { useOrgUrl } from './OrgContext';

interface Found { kind: string; id: number; title: string; sub?: string }
/** Where each kind of record opens. */
const PLACE: Record<string, string> = { projects: 'projects', customers: 'customers', leads: 'sales', quotes: 'sales/quotes', contractors: 'contractors', vendors: 'materials/vendors', employees: 'workforce', tasks: 'tasks', invoices: 'finance/invoices', expenses: 'finance/expenses', orders: 'materials/orders', materials: 'materials/stock', audits: 'audits' };

export default function SearchPalette({ onClose }: { onClose: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);
  const [q, setQ] = useState('');
  const [term, setTerm] = useState('');
  const [at, setAt] = useState(0);
  const url = useOrgUrl();
  const nav = useNav(); const create = useCreate();
  useEffect(() => { const d = ref.current; d?.showModal(); return () => d?.close(); }, []);
  useEffect(() => { const t = setTimeout(() => setTerm(q.trim()), 220); return () => clearTimeout(t); }, [q]);
  const { data, loading } = useApi<Found[]>(term.length >= 2 ? url(`search?q=${encodeURIComponent(term)}`) : null);

  const rows = useMemo(() => {
    const t = q.trim().toLowerCase();
    const pages = nav.flatMap(g => g.items).filter(i => !t || `${i.label} ${i.words ?? ''}`.toLowerCase().includes(t)).slice(0, t ? 5 : 12).map(i => ({ key: `p${i.to}`, group: 'Go to', icon: i.icon, title: i.label, sub: '', go: () => navigate(i.to) }));
    const found = (term.length >= 2 && t ? data ?? [] : []).map(f => ({ key: `${f.kind}${f.id}`, group: 'Records', icon: Icon, title: f.title || `#${f.id}`, sub: f.kind === 'projects' ? ['Project', f.sub].filter(Boolean).join(', ') : f.sub ?? '', go: () => navigate(`${PLACE[f.kind] ?? f.kind}/${f.id}`) }));
    const add = t ? create.filter(c => `new add ${c.label}`.toLowerCase().includes(t)).map(c => ({ key: `n${c.label}`, group: 'Add', icon: Plus, title: `New ${c.label.toLowerCase()}`, sub: '', go: () => navigate(c.to, c.query) })) : [];
    return [...found, ...pages, ...add];
  }, [q, term, data, nav, create]);
  useEffect(() => setAt(0), [rows.length, q]);
  const run = (i: number) => { const r = rows[i]; if (r) { onClose(); r.go(); } };
  const keys = (e: React.KeyboardEvent) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); setAt(x => Math.min(rows.length - 1, x + 1)); }
    if (e.key === 'ArrowUp') { e.preventDefault(); setAt(x => Math.max(0, x - 1)); }
    if (e.key === 'Enter') { e.preventDefault(); run(at); }
  };
  useEffect(() => { document.getElementById(`s-${at}`)?.scrollIntoView({ block: 'nearest' }); }, [at]);
  return (
    <dialog ref={ref} aria-label="Search" onCancel={e => { e.preventDefault(); onClose(); }} onMouseDown={e => { if (e.target === ref.current) onClose(); }} className="sheet-in mx-auto mb-auto mt-[11vh] w-[calc(100vw-24px)] max-w-[620px] overflow-hidden rounded-xl bg-panel p-0 text-ink shadow-pop backdrop:bg-plate/50">
      <div className="flex items-center gap-3 border-b border-line px-4"><Icon size={19} className="text-soft" aria-hidden="true" />
        <input autoFocus role="combobox" aria-expanded aria-controls="s-list" aria-activedescendant={rows.length ? `s-${at}` : undefined} aria-label="Search records and pages" placeholder="Search projects, tasks, invoices, people or pages" value={q} onChange={e => setQ(e.target.value)} onKeyDown={keys} className="h-14 min-w-0 flex-1 bg-transparent text-[16.5px] outline-none placeholder:text-placeholder" />{loading && <Spinner />}<button type="button" onClick={onClose} className="rounded border border-line px-1.5 text-[12.5px] text-soft">Esc</button></div>
      <ul id="s-list" role="listbox" aria-label="Results" className="scroll-thin max-h-[56vh] overflow-y-auto py-1.5">
        {rows.map((r, i) => <li key={r.key} id={`s-${i}`} role="option" aria-selected={i === at}>
          {(i === 0 || rows[i - 1].group !== r.group) && <p className="px-4 pb-1 pt-2.5 text-[13px] text-soft">{r.group}</p>}
          <button type="button" tabIndex={-1} onMouseMove={() => setAt(i)} onClick={() => run(i)} className={cx('flex w-full items-center gap-3 px-4 py-2 text-left', i === at && 'bg-tint')}><r.icon size={17} className={i === at ? 'text-accent' : 'text-soft'} aria-hidden="true" /><span className="min-w-0 flex-1 truncate font-medium">{r.title}</span><span className="shrink-0 truncate text-[13.5px] text-soft">{r.sub}</span>{i === at && <CornerDownLeft size={15} className="text-soft" aria-hidden="true" />}</button></li>)}
        {!rows.length && <li className="px-4 py-8 text-center text-soft">{loading || term !== q.trim() ? 'Searching' : `Nothing found for "${q}". Try a name, a number or a place.`}</li>}
      </ul>
    </dialog>);
}
