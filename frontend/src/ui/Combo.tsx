import React, { useEffect, useId, useLayoutEffect, useRef, useState } from 'react';
import { Check, ChevronDown, Plus, X } from 'lucide-react';
import { cx, Spinner } from './kit';

export interface Choice { id: number | string; label: string; sub?: string }
interface Props {
  id?: string; value: number | string | null | undefined; shown?: string | null; items: Choice[]; loading?: boolean; placeholder?: string; disabled?: boolean; clearable?: boolean;
  /** When given, the server does the searching; otherwise the list is filtered here. */ onSearch?: (q: string) => void;
  onPick: (c: Choice | null) => void; onCreate?: (text: string) => void; createLabel?: string; className?: string; 'aria-invalid'?: boolean; 'aria-describedby'?: string; 'aria-label'?: string;
}
/** A field that finds one record in a long list. The list opens in the top layer, so dialogs never cut it off. */
export const Combo: React.FC<Props> = ({ value, shown, items, loading, placeholder = 'Choose', disabled, clearable = true, onSearch, onPick, onCreate, createLabel, className, ...aria }) => {
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState('');
  const [at, setAt] = useState(0);
  const button = useRef<HTMLButtonElement>(null); const pop = useRef<HTMLDivElement>(null);
  const list = useId();
  const search = useRef(onSearch); search.current = onSearch;
  useEffect(() => { if (!open) return; const t = setTimeout(() => search.current?.(q.trim()), q ? 220 : 0); return () => clearTimeout(t); }, [q, open]);
  const rows = onSearch ? items : items.filter(i => `${i.label} ${i.sub ?? ''}`.toLowerCase().includes(q.trim().toLowerCase()));
  useEffect(() => setAt(0), [q]);
  useLayoutEffect(() => {
    const p = pop.current, b = button.current;
    if (!open || !p || !b) return;
    const place = () => {
      const r = b.getBoundingClientRect(); const below = window.innerHeight - r.bottom; const up = below < 280 && r.top > below;
      Object.assign(p.style, { left: `${Math.max(8, Math.min(r.left, window.innerWidth - Math.max(r.width, 260) - 8))}px`, width: `${Math.max(r.width, 260)}px`, top: up ? 'auto' : `${r.bottom + 5}px`, bottom: up ? `${window.innerHeight - r.top + 5}px` : 'auto' });
    };
    place(); p.showPopover(); p.querySelector('input')?.focus({ preventScroll: true });
    const closed = (e: any) => { if (e.newState === 'closed') { setOpen(false); setQ(''); } };
    p.addEventListener('toggle', closed); window.addEventListener('resize', place); window.addEventListener('scroll', place, true);
    return () => { p.removeEventListener('toggle', closed); window.removeEventListener('resize', place); window.removeEventListener('scroll', place, true); };
  }, [open]);
  const done = (c: Choice | null) => { onPick(c); pop.current?.hidePopover(); button.current?.focus(); };
  const keys = (e: React.KeyboardEvent) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); setAt(i => Math.min(rows.length - 1, i + 1)); }
    if (e.key === 'ArrowUp') { e.preventDefault(); setAt(i => Math.max(0, i - 1)); }
    if (e.key === 'Enter') { e.preventDefault(); e.stopPropagation(); if (rows[at]) done(rows[at]); else if (onCreate && q.trim()) { onCreate(q.trim()); pop.current?.hidePopover(); } }
    if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); pop.current?.hidePopover(); button.current?.focus(); }
  };
  const has = value !== null && value !== undefined && value !== '';
  const name = has ? shown || items.find(i => String(i.id) === String(value))?.label || 'Selected' : '';
  return (
    <div className="relative">
      <button ref={button} type="button" {...aria} role="combobox" aria-haspopup="listbox" aria-expanded={open} aria-controls={list} disabled={disabled} onClick={() => setOpen(true)} onKeyDown={e => { if (e.key === 'ArrowDown') { e.preventDefault(); setOpen(true); } }}
        className={cx('field flex items-center gap-2 text-left', className)}><span className={cx('min-w-0 flex-1 truncate', !has && 'text-placeholder')}>{name || placeholder}</span>{!(has && clearable) && <ChevronDown size={15} className="shrink-0 text-soft" aria-hidden="true" />}</button>
      {has && clearable && !disabled && <button type="button" aria-label="Clear" onClick={() => onPick(null)} className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-1 text-soft hover:text-ink"><X size={15} /></button>}
      <div ref={pop} popover="auto" className="fixed m-0 overflow-hidden rounded-lg border border-line bg-panel p-0 text-ink shadow-pop">{open && <>
        <div className="border-b border-line p-1.5"><input aria-label="Search" aria-controls={list} aria-activedescendant={rows[at] ? `${list}-${at}` : undefined} value={q} onChange={e => setQ(e.target.value)} onKeyDown={keys} placeholder="Type to search" className="w-full rounded bg-page px-2.5 py-1.5 outline-none" /></div>
        <ul id={list} role="listbox" className="scroll-thin max-h-[232px] overflow-y-auto py-1">
          {rows.map((c, i) => <li key={c.id} id={`${list}-${i}`} role="option" aria-selected={String(c.id) === String(value)} ref={el => { if (i === at) el?.scrollIntoView({ block: 'nearest' }); }}><button type="button" tabIndex={-1} onMouseMove={() => setAt(i)} onClick={() => done(c)} className={cx('flex w-full items-center gap-2 px-3 py-1.5 text-left', i === at && 'bg-tint')}><span className="min-w-0 flex-1"><span className="block truncate">{c.label}</span>{c.sub && <span className="block truncate text-[13px] leading-tight text-soft">{c.sub}</span>}</span>{String(c.id) === String(value) && <Check size={15} className="text-accent" aria-hidden="true" />}</button></li>)}
          {!rows.length && <li className="flex items-center gap-2 px-3 py-3 text-soft">{loading ? <><Spinner />Searching</> : q ? 'Nothing matches.' : 'Nothing to choose yet.'}</li>}
        </ul>
        {onCreate && <button type="button" onClick={() => { onCreate(q.trim()); pop.current?.hidePopover(); }} className="flex w-full items-center gap-2 border-t border-line px-3 py-2 text-left font-medium text-accent hover:bg-tint"><Plus size={16} aria-hidden="true" />{q.trim() && !rows.length ? `Add "${q.trim()}"` : createLabel ?? 'Add new'}</button>}
      </>}</div>
    </div>);
};
