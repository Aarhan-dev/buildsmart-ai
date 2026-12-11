import { Ban, Check, CircleHelp, X } from 'lucide-react';
import type { Assessment, PpeResult, WorkerBox } from '../lib/types';
import { cx, Tag } from './kit';
import type { Tone } from './kit';

/* One vocabulary for live cameras, photos and videos. */
export const ITEM: Record<string, string> = { helmet: 'Helmet', vest: 'Safety vest', gloves: 'Gloves', goggles: 'Safety goggles', boots: 'Safety boots' };
export const ASSESSMENT: Record<Assessment, { label: string; tone: Tone; line: string; about: string }> = {
  confirmed: { label: 'Confirmed violation', tone: 'critical', line: '#ff5a4c', about: 'Missing in several frames in a row, or confirmed by a reviewer.' },
  possible: { label: 'Possible violation', tone: 'high', line: '#ffa94d', about: 'Missing in this picture. More frames or a person have to confirm it.' },
  uncertain: { label: 'Uncertain', tone: 'neutral', line: '#dbe2ee', about: 'Nothing is known to be missing, but not everything can be judged.' },
  compliant: { label: 'Compliant', tone: 'ok', line: '#4ecb85', about: 'Everything this project requires was seen.' },
};
const WHY: Record<NonNullable<PpeResult['reason']>, string> = { hidden: 'cannot be seen here', unclear: 'not clear enough', small: 'too far away', dark: 'too dark', person: 'hard to make out', not_judged: 'not checked by the model' };
const STATE = { present: { text: 'Present', look: 'text-ok', icon: Check }, missing: { text: 'Missing', look: 'text-critical', icon: X }, uncertain: { text: 'Uncertain', look: 'text-soft', icon: CircleHelp } } as const;
const pct = (n: number | null) => n === null ? '' : `${Math.round(n * 100)}%`;

const ORDER = ['helmet', 'vest', 'gloves', 'goggles', 'boots'];

/** Photos analysed before people had an overall assessment. Their only score was the chance that an item is missing. */
export const complete = (w: WorkerBox): WorkerBox => w.assessment ? w : {
  ...w, id: null, confirmed: [], assessment: w.findings.length ? 'possible' : Object.values(w.ppe).every(p => p.state === 'present') ? 'compliant' : 'uncertain',
  ppe: Object.fromEntries(Object.entries(w.ppe).map(([k, p]) => [k, { ...p, score: p.state === 'missing' ? p.score : null, reason: p.state === 'uncertain' ? 'unclear' : null, required: true }])),
};

type Rect = WorkerBox['bbox'];
const place = ([x, y, w, h]: Rect): React.CSSProperties => ({ left: `${x * 100}%`, top: `${y * 100}%`, width: `${w * 100}%`, height: `${h * 100}%` });
const reads = (w: WorkerBox) => [...Object.entries(w.ppe).filter(([, p]) => p.required && p.state === 'missing').map(([k]) => `no ${ITEM[k].toLowerCase()}`), ...(w.zone ? [`inside ${w.zone}`] : [])];

/** Boxes over a picture. The number is the one in the list beside it. */
export const PeopleOverlay: React.FC<{ people: WorkerBox[]; picked?: number | null }> = ({ people, picked = null }) => <>{people.map((w, i) => {
  const a = ASSESSMENT[w.assessment]; const problem = reads(w).join(', ');
  return <span key={w.id ?? `n${i}`} className={cx('absolute rounded-[3px] border-2 transition-opacity', picked !== null && picked !== i && 'opacity-25')} style={{ ...place(w.bbox), borderColor: a.line }}>
    <span className={cx('absolute left-[-2px] max-w-[240px] truncate whitespace-nowrap rounded-[3px] px-1.5 py-px text-[12.5px] font-semibold text-viewport', w.bbox[1] > 0.06 ? 'bottom-full mb-0.5' : 'top-0')} style={{ background: a.line }}>{i + 1}{problem && `: ${problem}`}</span>
  </span>; })}</>;

const Item: React.FC<{ name: string; p: PpeResult }> = ({ name, p }) => {
  const s = STATE[p.state]; const Icon = p.reason === 'not_judged' ? Ban : s.icon;
  return <li className="flex items-baseline gap-2 py-[3px]">
    <Icon size={15} strokeWidth={2.6} className={cx('relative top-[2px] shrink-0', s.look)} aria-hidden="true" />
    <span className="w-[106px] shrink-0">{ITEM[name] ?? name}{!p.required && <span className="block text-[12.5px] leading-tight text-soft">not required</span>}</span>
    <span className={cx('min-w-0 flex-1 font-semibold', s.look)}>{s.text}{p.state === 'uncertain' && p.reason && <span className="block text-[13px] font-normal leading-tight">{WHY[p.reason]}</span>}</span>
    <span className="tabular shrink-0 text-right text-soft">{p.state !== 'uncertain' && pct(p.score)}</span></li>;
};

/** Everyone detected, item by item. Picking a person highlights them in the picture. */
export const PeoplePanel: React.FC<{ people: WorkerBox[]; picked?: number | null; onPick?: (i: number | null) => void; empty: React.ReactNode }> = ({ people, picked = null, onPick, empty }) => people.length ? (
  <ul>{people.map((w, i) => { const a = ASSESSMENT[w.assessment]; const body = <>
    <span className="flex items-center justify-between gap-3"><span className="font-semibold">Person {i + 1}{w.score > 0 && <span className="ml-1.5 text-[13px] font-normal text-soft">detected, {pct(w.score)}</span>}</span><span title={a.about}><Tag tone={a.tone}>{a.label}</Tag></span></span>
    {w.zone && <span className="mt-1 block text-[14px] font-medium text-critical">Inside the restricted zone {w.zone}</span>}</>;
    return <li key={w.id ?? `n${i}`} className={cx('border-t border-line px-4 py-3 sm:px-5', picked === i && 'bg-tint')}>
      {onPick ? <button type="button" aria-pressed={picked === i} onClick={() => onPick(picked === i ? null : i)} className="block w-full text-left">{body}</button> : body}
      <ul className="mt-1.5 text-[14.5px]">{ORDER.filter(k => w.ppe[k]).map(k => <Item key={k} name={k} p={w.ppe[k]} />)}</ul></li>; })}</ul>
) : <p className="border-t border-line px-5 py-4 text-soft">{empty}</p>;

/** What the words and colours mean, and what the percentages are. */
export const HowToRead: React.FC<{ frames?: number }> = ({ frames }) => (
  <details className="panel group px-4 py-3 text-[14px] sm:px-5"><summary className="font-semibold text-accent">How to read these results</summary>
    <dl className="mt-3 space-y-2">{(Object.keys(ASSESSMENT) as Assessment[]).map(k => <div key={k}><dt><Tag tone={ASSESSMENT[k].tone}>{ASSESSMENT[k].label}</Tag></dt><dd className="mt-0.5 text-soft">{k === 'confirmed' && frames ? `Missing in ${frames} frames in a row, or confirmed by a reviewer.` : ASSESSMENT[k].about}</dd></div>)}</dl>
    <p className="mt-3 text-soft">A percentage is the chance that the answer next to it is right, measured on photos the model had not learned from. When neither answer is sure enough the item stays uncertain, without a percentage, and nothing is reported. The model can still be wrong, so a person reviews every finding.</p></details>
);

/** Turns the compact record of one video moment back into people. */
const LONG = { p: 'present', m: 'missing', u: 'uncertain' } as const;
const REASON = { h: 'hidden', u: 'unclear', s: 'small', d: 'dark', p: 'person', n: 'not_judged' } as const;
const VERDICT = { c: 'confirmed', p: 'possible', u: 'uncertain', o: 'compliant' } as const;
export type ShortWorker = [number, number, number, number, number, number | null, string, string | null, Record<string, string>];
export const unpack = (rows: ShortWorker[]): WorkerBox[] => rows.map(([x, y, w, h, score, id, a, zone, items]) => ({
  bbox: [x, y, w, h], score, id, zone, findings: [], confirmed: [], assessment: VERDICT[a as keyof typeof VERDICT],
  ppe: Object.fromEntries(Object.entries(items).map(([k, v]) => [k, { state: LONG[v[0] as 'p'], score: /\d/.test(v) ? parseInt(v.slice(1), 10) / 100 : null, required: !v.endsWith('-'), reason: v[0] === 'u' ? REASON[v[1] as 'h'] : null }])),
}));
