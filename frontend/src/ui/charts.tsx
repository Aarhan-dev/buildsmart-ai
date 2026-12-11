import React, { useState } from 'react';
import type { Severity, Stats } from '../lib/types';
import { day, shortDay } from '../lib/format';
import { cx, SEVERITY_COLOR, SEVERITY_LABEL } from './kit';

/*
 * At most two categorical series: blueprint blue and amber, a pair checked for colour-blind separation.
 * Everything else uses one hue with printed values, so colour never carries a number.
 */
export const SERIES = ['var(--color-accent)', 'var(--color-series-2)'];

export const Legend: React.FC<{ items: { label: string; color: string; value?: React.ReactNode }[]; className?: string }> = ({ items, className }) => (
  <ul className={cx('flex flex-wrap gap-x-5 gap-y-1 text-[13.5px]', className)}>{items.map(i => <li key={i.label} className="flex items-center gap-1.5"><span aria-hidden="true" className="h-2.5 w-2.5 rounded-[3px]" style={{ background: i.color }} /><span className="text-soft">{i.label}</span>{i.value !== undefined && <span className="tabular font-semibold">{i.value}</span>}</li>)}</ul>
);

/** Labelled horizontal bars in one hue. */
export const Bars: React.FC<{ rows: { id: string; name: React.ReactNode; value: number; text?: React.ReactNode; color?: string; href?: string; note?: React.ReactNode }[]; empty?: string }> = ({ rows, empty = 'Nothing recorded in this period.' }) => {
  const top = Math.max(1e-9, ...rows.map(r => r.value));
  if (!rows.some(r => r.value > 0)) return <p className="py-3 text-soft">{empty}</p>;
  return (
    <ul className="space-y-2.5">
      {rows.map(r => {
        const body = <>
          <span className="flex items-baseline justify-between gap-3"><span className={cx('min-w-0 truncate', r.href && 'group-hover:text-accent')}>{r.name}</span><span className="tabular shrink-0 font-semibold">{r.text ?? r.value}{r.note && <span className="font-normal text-soft"> {r.note}</span>}</span></span>
          <span className="mt-1 block h-2 overflow-hidden rounded-[4px] bg-low-tint"><span className="grow-x block h-2 rounded-r-[4px]" style={{ width: `${r.value / top * 100}%`, minWidth: r.value ? 3 : 0, background: r.color || SERIES[0] }} /></span></>;
        return <li key={r.id} className="text-[14.5px]">{r.href ? <a href={r.href} className="group block">{body}</a> : body}</li>;
      })}
    </ul>);
};

export const severityRows = (counts: Partial<Record<Severity, number>>, link?: (s: Severity) => string) =>
  (['critical', 'high', 'medium', 'low'] as Severity[]).map(s => ({ id: s, name: SEVERITY_LABEL[s], value: counts[s] ?? 0, color: SEVERITY_COLOR[s], href: link?.(s) }));

/** A round number at or above the highest value, so the gridlines read cleanly. */
const ceiling = (max: number) => { if (max <= 4) return max > 0 && max < 1 ? 1 : 4; const p = 10 ** Math.floor(Math.log10(max)); return [1, 1.5, 2, 3, 4, 5, 6, 8, 10].map(m => m * p).find(v => v >= max)!; };

export interface ColumnSeries { label: string; values: number[] }
/** Columns over time with one axis. Hover, focus or tap a period to read its figures. */
export const Columns: React.FC<{ series: ColumnSeries[]; labels: string[]; titles?: string[]; format?: (n: number) => string; axis?: (n: number) => string; height?: number; caption: string }> =
  ({ series, labels, titles = labels, format = n => n.toLocaleString(), axis = format, height = 190, caption }) => {
    const [on, setOn] = useState<number | null>(null);
    const top = ceiling(Math.max(0, ...series.flatMap(s => s.values)));
    const every = Math.max(1, Math.ceil(labels.length / 8));
    const ticks = [top, top / 2, 0];
    const wide = Math.max(...ticks.map(t => axis(t).length));
    return (
      <figure>
        <div className="mb-3 flex flex-wrap items-baseline justify-between gap-x-5 gap-y-1">
          {series.length > 1 ? <Legend items={series.map((s, i) => ({ label: s.label, color: SERIES[i] }))} /> : <figcaption className="text-[13.5px] text-soft">{caption}</figcaption>}
        </div>
        {series.length > 1 && <figcaption className="sr-only">{caption}</figcaption>}
        <div className="flex gap-2.5">
          <div className="tabular relative shrink-0 text-right text-[12.5px] text-soft" style={{ width: `${Math.min(9, wide) * .55 + .4}em`, height }} aria-hidden="true">{ticks.map((v, i) => <span key={v} className="absolute right-0 -translate-y-1/2 whitespace-nowrap" style={{ top: `${i * 50}%` }}>{axis(v)}</span>)}</div>
          <div className="min-w-0 flex-1">
            <div className="relative border-b border-line-strong" style={{ height }} onMouseLeave={() => setOn(null)}>
              {[0, 50].map(t => <span key={t} aria-hidden="true" className="absolute inset-x-0 border-t border-line" style={{ top: `${t}%` }} />)}
              <div className="absolute inset-0 flex">
                {labels.map((l, i) => (
                  <button key={`${l}${i}`} type="button" aria-label={`${titles[i]}: ${series.map(s => `${s.label} ${format(s.values[i])}`).join(', ')}`} onMouseEnter={() => setOn(i)} onFocus={() => setOn(i)} onBlur={() => setOn(null)} onClick={() => setOn(i)}
                    className={cx('relative flex h-full min-w-0 flex-1 items-end justify-center gap-[2px] px-[2px] transition-colors', on === i && 'bg-tint/70')}>
                    {series.map((s, n) => <span key={s.label} className="grow-y block min-w-0 flex-1 rounded-t-[4px]" style={{ height: `${s.values[i] / top * 100}%`, minHeight: s.values[i] ? 2 : 0, maxWidth: series.length > 1 ? 18 : 26, background: SERIES[n] }} />)}
                  </button>))}
              </div>
              {on !== null && (
                <div className="pointer-events-none absolute -top-2 z-10 -translate-y-full whitespace-nowrap rounded-md bg-plate px-3 py-2 text-[13.5px] text-white shadow-pop" style={on < labels.length / 2 ? { left: `${on / labels.length * 100}%` } : { right: `${(1 - (on + 1) / labels.length) * 100}%` }}>
                  <p className="font-semibold">{titles[on]}</p>{series.map((s, n) => <p key={s.label} className="flex items-center gap-2"><span className="h-2 w-2 rounded-[2px]" style={{ background: ['#8ba4ff', '#ffb454'][n] }} /><span className="text-plate-soft">{s.label}</span><span className="tabular ml-auto pl-3 font-semibold">{format(s.values[on])}</span></p>)}
                </div>)}
            </div>
            <div className="mt-1.5 flex text-[12.5px] text-soft" aria-hidden="true">{labels.map((l, i) => <span key={`${l}${i}`} className="min-w-0 flex-1 overflow-visible whitespace-nowrap text-center">{i % every === 0 ? l : ''}</span>)}</div>
          </div>
        </div>
      </figure>);
  };

/** Recorded violations per day or week. */
export const Trend: React.FC<{ stats: Stats }> = ({ stats }) => stats.total ? (
  <Columns caption={`Violations per ${stats.interval}, ${day(stats.from)} to ${day(stats.to)}`} height={170} series={[{ label: 'Violations', values: stats.trend.map(d => d.total) }]} labels={stats.trend.map(d => shortDay(d.date))} titles={stats.trend.map(d => stats.interval === 'week' ? `Week of ${day(d.date)}` : day(d.date))} axis={n => Number.isInteger(n) ? String(n) : ''} />
) : <p className="py-8 text-center text-soft">No violations were recorded in this period.</p>;

/** Spent against budget: the bar is what was spent, the track ends at the budget or at the overrun. */
export const BudgetBars: React.FC<{ rows: { id: string | number; name: string; budget: number; spent: number; href?: string }[]; format: (n: number) => string }> = ({ rows, format }) => (
  <ul className="space-y-3.5">{rows.map(r => {
    const top = Math.max(r.budget, r.spent, 1); const over = r.budget > 0 && r.spent > r.budget; const pct = r.budget ? Math.round(r.spent / r.budget * 100) : null;
    const body = <>
      <span className="flex items-baseline justify-between gap-3"><span className={cx('min-w-0 truncate font-medium', r.href && 'group-hover:text-accent')}>{r.name}</span><span className="tabular shrink-0 text-[14px]"><strong className="font-semibold">{format(r.spent)}</strong><span className="text-soft">{r.budget ? ` of ${format(r.budget)}` : ', no budget set'}</span></span></span>
      <span className="relative mt-1.5 block h-2.5 rounded-[4px] bg-low-tint"><span className="grow-x absolute inset-y-0 left-0 rounded-[4px] bg-accent" style={{ width: `${Math.min(r.spent, r.budget || r.spent) / top * 100}%` }} />{over && <span className="absolute inset-y-0 rounded-r-[4px] bg-critical" style={{ left: `calc(${r.budget / top * 100}% + 2px)`, right: 0 }} />}</span>
      {pct !== null && <span className={cx('mt-0.5 block text-[13px]', over ? 'font-semibold text-critical' : 'text-soft')}>{over ? `${format(r.spent - r.budget)} over budget` : `${pct}% used, ${format(r.budget - r.spent)} left`}</span>}</>;
    return <li key={r.id}>{r.href ? <a href={r.href} className="group block">{body}</a> : body}</li>;
  })}</ul>
);

/** Parts of one whole as a single bar, every part labelled underneath. */
export const Share: React.FC<{ parts: { id: string; label: string; value: number; color: string; text?: string; href?: string }[]; empty?: string }> = ({ parts, empty = 'Nothing to show yet.' }) => {
  const total = parts.reduce((s, p) => s + p.value, 0);
  if (!total) return <p className="py-2 text-soft">{empty}</p>;
  return <div><div className="flex h-3 gap-[2px] overflow-hidden rounded-[4px]" aria-hidden="true">{parts.filter(p => p.value > 0).map(p => <span key={p.id} title={`${p.label}: ${p.text ?? p.value}`} className="grow-x h-full first:rounded-l-[4px] last:rounded-r-[4px]" style={{ width: `${p.value / total * 100}%`, minWidth: 3, background: p.color }} />)}</div>
    <ul className="mt-3 grid grid-cols-2 gap-x-5 gap-y-1.5 text-[14.5px]">{parts.map(p => { const body = <><span aria-hidden="true" className="h-2.5 w-2.5 shrink-0 rounded-[3px]" style={{ background: p.color }} /><span className="min-w-0 flex-1 truncate text-soft">{p.label}</span><span className="tabular font-semibold">{p.text ?? p.value}</span></>; return <li key={p.id}>{p.href ? <a href={p.href} className="flex items-center gap-2 hover:underline">{body}</a> : <span className="flex items-center gap-2">{body}</span>}</li>; })}</ul></div>;
};

/** The same figures as rows, for reading exactly or copying. */
export const AsTable: React.FC<{ head: string[]; rows: (string | number)[][] }> = ({ head, rows }) => (
  <details className="no-print mt-3 text-[14px]"><summary className="w-fit font-medium text-accent hover:underline">Show as a table</summary><div className="mt-2 overflow-x-auto rounded-lg border border-line"><table className="datatable"><thead><tr>{head.map((h, i) => <th key={h} className={i ? 'num' : ''}>{h}</th>)}</tr></thead><tbody>{rows.map((r, n) => <tr key={n}>{r.map((c, i) => <td key={i} className={i ? 'num' : ''}>{c}</td>)}</tr>)}</tbody></table></div></details>
);
