import React from 'react';

const T = .45; // the whole drawing is done in about 1.4 seconds
const L: React.FC<{ d: string; at?: number; color?: string; w?: number; o?: number; dash?: boolean }> = ({ d, at = 0, color = '#aab6d6', w = 1.4, o = 1, dash }) =>
  <path d={d} pathLength={dash ? undefined : 1} fill="none" stroke={color} strokeWidth={w} strokeOpacity={o} strokeLinecap="round" strokeLinejoin="round" style={dash ? { strokeDasharray: '4 5', animation: `fade .4s ${at * T}s backwards` } : { strokeDasharray: 1, animation: `draw .6s ${at * T}s cubic-bezier(.4,0,.2,1) backwards` }} />;

const FLOORS = [0, 1, 2, 3, 4, 5, 6];
const Y = (f: number) => 500 - f * 52;
const Call: React.FC<{ x: number; y: number; from: [number, number]; title: string; note: string; at: number }> = ({ x, y, from, title, note, at }) => (
  <g style={{ animation: `fade .4s ${at * T}s backwards` }}>
    <path d={`M${from[0]} ${from[1]} L${x - 14} ${y - 5} H${x - 6}`} fill="none" stroke="#ffc53d" strokeWidth="1.3" /><circle cx={from[0]} cy={from[1]} r="3.4" fill="#ffc53d" />
    <text x={x} y={y} fill="#fff" fontSize="16.5" fontWeight="600" fontFamily="var(--font-head)">{title}</text><text x={x} y={y + 18} fill="#aab6d6" fontSize="13.5">{note}</text>
  </g>);

/** The building as a drawing sheet: finished floors below, columns above, and what the product follows on each. */
export const Elevation: React.FC<{ className?: string }> = ({ className }) => (
  <svg viewBox="0 0 640 600" className={className} role="img" aria-label="Drawing of a building under construction, with notes showing that SafeSite 360 follows progress, safety, cost and people.">
    {/* ground and piles */}
    <L d="M66 500 H616" w={2} color="#fff" /><L d="M120 500 V540 M200 500 V540 M280 500 V540 M360 500 V540" at={.1} o={.6} />
    {[72, 104, 136, 168, 200, 232, 264, 296, 328, 360, 392, 424, 456, 488, 520, 552, 584].map(x => <L key={x} d={`M${x} 500 l-9 10`} at={.15} o={.35} w={1} />)}
    {/* finished floors */}
    {FLOORS.slice(0, 4).map(f => <g key={f}>
      <rect x="110" y={Y(f + 1)} width="260" height="52" fill="#3b5bf0" fillOpacity={.2 - f * .03} style={{ animation: `fade .4s ${(.5 + f * .16) * T}s backwards` }} />
      <L d={`M110 ${Y(f)} V${Y(f + 1)} H370 V${Y(f)}`} at={.3 + f * .16} color="#dbe3ff" w={1.7} />
      {[132, 196, 260, 324].map((x, i) => <L key={x} d={`M${x} ${Y(f) - 12} h26 v-27 h-26 Z`} at={.5 + f * .16 + i * .04} o={.75} w={1.1} />)}
    </g>)}
    {/* structure above */}
    {FLOORS.slice(4, 6).map(f => <g key={f}><L d={`M110 ${Y(f + 1)} H370`} at={1 + (f - 4) * .16} w={2.2} color="#dbe3ff" />{[120, 200, 280, 360].map(x => <L key={x} d={`M${x} ${Y(f)} V${Y(f + 1)}`} at={1 + (f - 4) * .16} w={2.2} />)}</g>)}
    <L d={`M110 ${Y(7)} H370 M120 ${Y(6)} V${Y(7)} M200 ${Y(6)} V${Y(7)} M280 ${Y(6)} V${Y(7)} M360 ${Y(6)} V${Y(7)}`} dash at={1.5} o={.6} />
    {/* scaffold */}
    <L d={`M96 500 V${Y(6) - 12} M78 500 V${Y(6) - 12} ${FLOORS.slice(0, 7).map(f => `M78 ${Y(f) - 14} H96`).join(' ')} ${FLOORS.slice(0, 6).map(f => `M78 ${Y(f) - 14} L96 ${Y(f + 1) - 14}`).join(' ')}`} at={.9} o={.55} w={1.1} />
    {/* tower crane */}
    <L d="M428 500 V78 M444 500 V78" at={.5} color="#ffc53d" w={1.8} /><L d={Array.from({ length: 14 }, (_, i) => `M428 ${500 - i * 30} L444 ${470 - i * 30}`).join(' ')} at={.8} color="#ffc53d" w={1} o={.7} />
    <L d="M170 78 H520 M170 70 H428 M436 44 L210 70 M436 44 L506 78 M428 78 L436 44 L444 78 M500 78 v22 h20 v-22" at={1} color="#ffc53d" w={1.8} />
    <L d={`M236 78 V${Y(6) - 52}`} at={1.5} color="#ffc53d" w={1.1} /><g style={{ animation: `fade .4s ${2 * T}s backwards` }}><path d={`M236 ${Y(6) - 52} l-22 16 h44 Z`} fill="none" stroke="#ffc53d" strokeWidth="1.1" /><rect x="208" y={Y(6) - 36} width="56" height="8" fill="#ffc53d" /></g>
    {/* levels */}
    {FLOORS.map(f => <g key={f} style={{ animation: `fade .4s ${(.9 + f * .07) * T}s backwards` }}><path d={`M40 ${Y(f)} h22`} stroke="#aab6d6" strokeOpacity=".6" /><text x="34" y={Y(f) + 4.5} textAnchor="end" fill="#aab6d6" fontSize="13">{f ? `L${f}` : 'GF'}</text></g>)}
    <Call x={482} y={190} from={[322, Y(5)]} title="Progress" note="Tasks and milestones" at={1.7} />
    <Call x={482} y={268} from={[96, Y(3) - 14]} title="Safety" note="Cameras and checks" at={1.9} />
    <Call x={482} y={346} from={[338, Y(2) - 24]} title="Cost" note="Budget and bills" at={2.1} />
    <Call x={482} y={424} from={[274, Y(0) - 24]} title="People" note="Crews and contractors" at={2.3} />
  </svg>
);
