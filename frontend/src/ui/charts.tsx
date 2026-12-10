import React, { useState } from 'react';
import type { Severity, Stats } from '../lib/types';
import { day } from '../lib/format';
import { SEVERITY_COLOR, SEVERITY_LABEL } from './kit';

/** Counts as labelled horizontal bars: every value is printed, so colour never carries the number. */
export const Bars: React.FC<{ rows: { id: string; name: React.ReactNode; value: number; color?: string; href?: string }[]; empty?: string }> = ({ rows, empty = 'Nothing recorded in this period.' }) => {
  const top = Math.max(1, ...rows.map(r => r.value));
  if (!rows.some(r => r.value > 0)) return <p className="py-4 text-soft">{empty}</p>;
  return (
    <ul className="space-y-2.5">
      {rows.map(r => {
        const body = (
          <>
            <span className="flex items-baseline justify-between gap-3"><span className={r.href ? 'group-hover:underline' : ''}>{r.name}</span><span className="tabular font-semibold">{r.value}</span></span>
            <span className="mt-1 block h-2 rounded-sm bg-page"><span className="block h-2 rounded-sm" style={{ width: `${r.value / top * 100}%`, background: r.color || 'var(--color-accent)' }} /></span>
          </>);
        return <li key={r.id} className="text-[14.5px]">{r.href ? <a href={r.href} className="group block">{body}</a> : body}</li>;
      })}
    </ul>
  );
};

export const severityRows = (counts: Partial<Record<Severity, number>>, link?: (s: Severity) => string) =>
  (['critical', 'high', 'medium', 'low'] as Severity[]).map(s => ({ id: s, name: SEVERITY_LABEL[s], value: counts[s] ?? 0, color: SEVERITY_COLOR[s], href: link?.(s) }));

/** Recorded violations per day or week. One series, one axis; hover or focus a column for its figures. */
export const Trend: React.FC<{ stats: Stats }> = ({ stats }) => {
  const [active, setActive] = useState<number | null>(null);
  const data = stats.trend;
  const max = Math.max(1, ...data.map(d => d.total));
  const top = max <= 4 ? 4 : Math.ceil(max / 4) * 4;
  if (!stats.total) return <p className="py-8 text-center text-soft">No violations were recorded in this period.</p>;
  const shown = active === null ? null : data[active];
  const label = (d: string) => new Date(`${d}T00:00:00`).toLocaleDateString(undefined, { day: 'numeric', month: 'short' });
  return (
    <figure>
      <figcaption className="mb-2 min-h-[22px] text-[14px] text-soft" aria-live="polite">
        {shown ? <><strong className="font-semibold text-ink">{stats.interval === 'week' ? `Week of ${day(shown.date)}` : day(shown.date)}: {shown.total}</strong>{shown.total > 0 && <> ({(['critical', 'high', 'medium', 'low'] as Severity[]).filter(s => shown[s]).map(s => `${shown[s]} ${s}`).join(', ')})</>}</>
          : `Violations per ${stats.interval}, ${day(stats.from)} to ${day(stats.to)}`}
      </figcaption>
      <div className="flex gap-2">
        <div className="tabular relative w-5 text-right text-[12.5px] text-soft" aria-hidden="true">{[top, top / 2, 0].map((v, i) => <span key={v} className="absolute right-0 -translate-y-1/2" style={{ top: `${i * 50}%` }}>{v}</span>)}</div>
        <div className="relative h-40 flex-1 border-b border-line-strong" onMouseLeave={() => setActive(null)}>
          {[0, 50].map(t => <span key={t} aria-hidden="true" className="absolute inset-x-0 border-t border-line" style={{ top: `${t}%` }} />)}
          <div className="absolute inset-0 flex items-end gap-[2px]">
            {data.map((d, i) => (
              <button key={d.date} type="button" aria-label={`${day(d.date)}: ${d.total}`} onMouseEnter={() => setActive(i)} onFocus={() => setActive(i)} onBlur={() => setActive(null)} onClick={() => setActive(i)} className="flex h-full min-w-0 flex-1 items-end justify-center">
                <span className="w-full max-w-[22px] rounded-t-sm" style={{ height: `${d.total / top * 100}%`, background: active === i ? 'var(--color-accent-strong)' : 'var(--color-accent)' }} />
              </button>))}
          </div>
        </div>
      </div>
      <div className="ml-7 mt-1 flex justify-between text-[12.5px] text-soft" aria-hidden="true"><span>{label(data[0].date)}</span><span>{label(data[Math.floor(data.length / 2)].date)}</span><span>{label(data[data.length - 1].date)}</span></div>
    </figure>
  );
};
