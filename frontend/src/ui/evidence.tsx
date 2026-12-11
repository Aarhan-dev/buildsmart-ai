import React from 'react';
import { ImageOff, ShieldAlert } from 'lucide-react';
import type { Severity, WorkerBox } from '../lib/types';
import { media } from '../lib/format';
import { SEVERITY_COLOR, cx } from './kit';

type Rect = [number, number, number, number];
const box = ([x, y, w, h]: Rect): React.CSSProperties => ({ left: `${x * 100}%`, top: `${y * 100}%`, width: `${w * 100}%`, height: `${h * 100}%` });

/** Evidence image with the marked person. The stored image itself is never altered. */
export const Evidence: React.FC<{ src: string | null; boxes: { bbox: Rect }[]; severity: Severity; label: string; className?: string; thumb?: boolean }> = ({ src, boxes, severity, label, className, thumb }) => {
  const [failed, setFailed] = React.useState(false);
  if (thumb && (!src || failed)) return <span className={cx('grid place-items-center bg-page', className)} style={{ color: SEVERITY_COLOR[severity] }}><ShieldAlert size={20} strokeWidth={1.8} aria-hidden="true" /></span>;
  if (!src || failed) return <div className={cx('grid place-items-center bg-page text-soft', className, 'min-h-40')}><span className="flex items-center gap-2 text-[13.5px]"><ImageOff size={16} aria-hidden="true" />No image</span></div>;
  if (thumb) {
    // Show the person concerned rather than a tiny copy of the whole scene.
    const [x, y, w, h] = boxes[0]?.bbox ?? [0, 0, 1, 1];
    const zoom = Math.min(5, Math.max(1, 0.85 / Math.max(w, h * 0.62)));
    const shift = (start: number, size: number) => Math.min(0, Math.max(1 - zoom, 0.5 - (start + size / 2) * zoom)) * 100;
    return <span className={cx('relative block overflow-hidden bg-page', className)}><img src={media(src)} alt="" loading="lazy" onError={() => setFailed(true)} className="absolute max-w-none object-cover" style={{ width: `${zoom * 100}%`, height: `${zoom * 100}%`, left: `${shift(x, w)}%`, top: `${shift(y, h * 0.62)}%` }} /></span>;
  }
  return (
    <div className="flex justify-center bg-viewport">
      <div className="relative">
        <img src={media(src)} alt={`Evidence: ${label}`} onError={() => setFailed(true)} className={cx('block max-h-[62vh] w-auto max-w-full', className)} />
        {boxes.map((b, i) => <span key={i} aria-hidden="true" className="absolute border-[3px]" style={{ ...box(b.bbox), borderColor: SEVERITY_COLOR[severity] }} />)}
      </div>
    </div>
  );
};

const PPE: Record<string, string> = { helmet: 'helmet', vest: 'vest', gloves: 'gloves', goggles: 'goggles', boots: 'boots' };
/** People found in a frame with what the model concluded about each. */
export const WorkerOverlay: React.FC<{ workers: WorkerBox[]; confirming?: boolean }> = ({ workers }) => (
  <>
    {workers.map((w, i) => {
      const missing = Object.entries(w.ppe).filter(([, p]) => p.state === 'missing');
      const bad = missing.length > 0 || !!w.zone;
      const clear = !bad && Object.values(w.ppe).length > 0 && Object.values(w.ppe).every(p => p.state === 'present');
      const color = bad ? '#ff6b5e' : clear ? '#4ecb85' : '#e8edf1';
      const text = [...missing.map(([k, p]) => `No ${PPE[k]} ${Math.round(p.score * 100)}%`), ...(w.zone ? [`In zone: ${w.zone}`] : [])].join(', ') || (clear ? 'Equipment visible' : 'Unclear');
      return (
        <span key={i} className="absolute border-2" style={{ ...box(w.bbox), borderColor: color }}>
          <span className={cx('absolute left-[-2px] max-w-[260px] whitespace-nowrap px-1.5 py-px text-[12.5px] font-semibold text-viewport', w.bbox[1] > 0.06 ? 'bottom-full' : 'top-0')} style={{ background: color }}>{text}</span>
        </span>
      );
    })}
  </>
);
