import { useCallback, useEffect, useRef, useState } from 'react';
import { ShieldAlert } from 'lucide-react';
import { useSafety } from '../../app/SafetyContext';
import { explain, invalidate, send, useApi } from '../../lib/data';
import { dayTime } from '../../lib/format';
import { href, navigate, useRoute } from '../../lib/router';
import api from '../../services/api';
import type { Camera, Severity, Violation, WorkerBox, Zone } from '../../lib/types';
import { useWebcam } from '../../lib/useWebcam';
import type { WebcamState } from '../../lib/useWebcam';
import { HowToRead, PeopleOverlay, PeoplePanel } from '../../ui/people';
import { Button, cx, Dialog, Field, Loading, Notice, Section, SEVERITY_LABEL } from '../../ui/kit';
import { CameraStatus, TYPE } from './Live';
import { MonitoringPage } from './frame';
import { ViolationLine } from '../blocks';

const WEBCAM_HELP: Partial<Record<WebcamState, string>> = {
  denied: 'The browser is not allowed to use the camera. Allow it in the site settings next to the address bar, then start again.',
  missing: 'No camera was found on this device. Connect one and start again.',
  busy: 'The camera is in use by another program. Close that program and start again.',
  lost: 'The camera was disconnected or its permission was withdrawn.',
  unsupported: 'This browser cannot use the camera here. Open the site over https in a current browser.',
  error: 'The camera could not be started.',
};
const FRAME_GAP_MS = 1000;

interface Analysis { workers: WorkerBox[]; too_dark: boolean; at: number; frames?: number; seconds?: number }
interface ViewProps { cam: Camera; run: boolean; snapshot: React.RefObject<(() => string | null) | null>; analysis: Analysis | null; onAnalysis: (a: Analysis | null) => void; picked: number | null }

export const CameraView: React.FC<{ id: number }> = ({ id }) => {
  const { can, project } = useSafety();
  const { data: cameras, error, reload } = useApi<Camera[]>('/cameras');
  const cam = cameras?.find(c => c.id === id);
  const { data: found } = useApi<{ total: number; items: Violation[] }>(`/violations?camera_id=${id}&limit=8`);
  const [zones, setZones] = useState(false);
  const snapshot = useRef<(() => string | null) | null>(null);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [picked, setPicked] = useState<number | null>(null);
  const [fresh, setFresh] = useState<{ label: string; n: number } | null>(null);
  const before = useRef<Set<number> | null>(null);
  // Say it when a new violation is recorded while someone is watching.
  useEffect(() => {
    if (!found) return;
    const added = before.current ? found.items.filter(v => !before.current!.has(v.id)) : [];
    before.current = new Set(found.items.map(v => v.id));
    if (added.length) setFresh({ label: added[0].label, n: added.length });
  }, [found]);
  useEffect(() => { if (!fresh) return; const t = setTimeout(() => setFresh(null), 12_000); return () => clearTimeout(t); }, [fresh]);
  const onAnalysis = useCallback((a: Analysis | null) => { setAnalysis(a); setPicked(p => p !== null && a && p < a.workers.length ? p : null); }, []);
  const back = { href: href('monitoring/live'), label: 'Live cameras' };
  if (!cam) return <MonitoringPage tab="live" title="Camera" back={back}>{error ? <Notice tone="error" onRetry={reload}>{error}</Notice> : cameras ? <Notice tone="error">This camera does not exist or you do not have access to it.</Notice> : <Loading />}</MonitoringPage>;
  const run = can('monitoring.run', cam.project_id); const others = cameras!.filter(c => !project || c.project_id === project.id || c.id === id);
  return (
    <MonitoringPage tab="live" title={cam.name} back={back} lead={[cam.location || cam.work_zone, TYPE[cam.source_type]].filter(Boolean).join(', ')} actions={<>{others.length > 1 && <select aria-label="Switch camera" value={id} onChange={e => navigate(`monitoring/live/${e.target.value}`)} className="field !w-auto max-w-[220px]">{others.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select>}{can('cameras.manage', cam.project_id) && <Button onClick={() => setZones(true)}>Restricted zones ({cam.zones.length})</Button>}</>}>
      <div className="grid gap-4 xl:grid-cols-[minmax(0,1.9fr)_minmax(0,1fr)]">
        <div className="min-w-0 space-y-4 self-start">
          {fresh && <div role="alert" className="flex items-center gap-3 rounded-lg bg-critical px-4 py-3 font-semibold text-white"><ShieldAlert size={20} aria-hidden="true" /><span className="flex-1">Confirmed: {fresh.label}{fresh.n > 1 && ` and ${fresh.n - 1} more`}</span><button type="button" className="text-[14px] underline" onClick={() => setFresh(null)}>Dismiss</button></div>}
          {cam.source_type === 'webcam' ? <WebcamView key={id} {...{ cam, run, snapshot, analysis, onAnalysis, picked }} /> : <NetworkView key={id} {...{ cam, run, snapshot, analysis, onAnalysis, picked }} />}
          <HowToRead frames={analysis?.frames ?? 3} />
        </div>
        <div className="min-w-0 space-y-4 self-start">
        <Section flush title="People in view" note={analysis?.workers.length ? 'Select a person to highlight them in the picture.' : undefined}>
          <PeoplePanel people={analysis?.workers ?? []} picked={picked} onPick={setPicked} empty={analysis ? 'Nobody in view.' : 'Each detected person appears here with their protective equipment once the camera is running.'} />
        </Section>
        <Section flush title="Confirmed violations" note="Recorded with a picture, waiting for review" action={!!found?.total && <a href={href('violations', { camera_id: id })} className="font-medium text-accent hover:underline">All {found.total}</a>}>
          {found?.items.length ? found.items.map(v => <ViolationLine key={v.id} v={v} />) : <p className="px-5 pb-5 text-soft">Nothing yet. A violation is recorded when several frames in a row show it, and only once per person.</p>}
        </Section>
        </div>
      </div>
      {zones && <ZoneEditor cam={cam} image={snapshot.current?.() ?? null} onClose={() => setZones(false)} />}
    </MonitoringPage>
  );
};

const ZoneShapes: React.FC<{ zones: Zone[] }> = ({ zones }) => (
  <svg viewBox="0 0 1 1" preserveAspectRatio="none" className="pointer-events-none absolute inset-0 h-full w-full" aria-hidden="true">{zones.map((z, i) => <polygon key={i} points={z.polygon.map(p => p.join(',')).join(' ')} fill="rgba(240,190,40,.14)" stroke="#f0be28" strokeWidth="2" strokeDasharray="7 5" vectorEffect="non-scaling-stroke" />)}</svg>
);

const Readout: React.FC<{ analysis: Analysis | null; live: boolean }> = ({ analysis, live }) => {
  if (!live || !analysis) return null;
  const of = (a: WorkerBox['assessment']) => analysis.workers.filter(w => w.assessment === a).length; const sure = of('confirmed'), maybe = of('possible');
  return <p role="status">{analysis.too_dark ? <strong className="font-semibold text-medium">Too dark to judge protective equipment. Improve the lighting.</strong> : <>{analysis.workers.length ? `${analysis.workers.length} ${analysis.workers.length === 1 ? 'person' : 'people'} in view` : 'Nobody in view'}{sure > 0 && <>, <strong className="font-semibold text-critical">{sure} with a confirmed violation</strong></>}{maybe > 0 && <>, <strong className="font-semibold text-high">{maybe} with a possible violation</strong></>}</>}</p>;
};

const WebcamView: React.FC<ViewProps> = ({ cam, run, snapshot, analysis, onAnalysis, picked }) => {
  const w = useWebcam(); const { query } = useRoute();
  const { start } = w; const wanted = run && query.get('start') === '1';
  useEffect(() => { if (wanted) void start(); }, [wanted, start]);
  const [problem, setProblem] = useState('');
  const [ratio, setRatio] = useState(16 / 9);
  const on = w.state === 'on';
  const { video } = w;

  const grab = useCallback((max = 1280) => {
    const v = video.current;
    if (!v?.videoWidth) return null;
    const scale = Math.min(1, max / Math.max(v.videoWidth, v.videoHeight));
    const c = document.createElement('canvas');
    c.width = Math.round(v.videoWidth * scale); c.height = Math.round(v.videoHeight * scale);
    c.getContext('2d')!.drawImage(v, 0, 0, c.width, c.height);
    return c;
  }, [video]);
  useEffect(() => { snapshot.current = () => grab()?.toDataURL('image/jpeg', .85) ?? null; return () => { snapshot.current = null; }; }, [grab, snapshot]);

  // One frame at a time: the next is sent only after the previous answer, and never from a hidden tab.
  useEffect(() => {
    if (!on || !run) return;
    let stopped = false; let timer = 0; const abort = new AbortController();
    const loop = async () => {
      if (stopped) return;
      const began = performance.now();
      if (document.visibilityState === 'visible') {
        const blob = await new Promise<Blob | null>(r => { const c = grab(960); if (c) c.toBlob(r, 'image/jpeg', .82); else r(null); });
        if (blob && !stopped) {
          try {
            const r = await send(`post`, `/cameras/${cam.id}/frames`, blob, { headers: { 'Content-Type': 'image/jpeg' }, signal: abort.signal });
            if (stopped) return;
            onAnalysis({ workers: r.workers, too_dark: r.too_dark, at: Date.now(), frames: r.confirm_frames, seconds: Math.round((performance.now() - began) / 1000) }); setProblem('');
            if (r.new_violations.length) invalidate('/violations', '/dashboard', '/notifications');
          } catch (e: any) { if (!stopped) { onAnalysis(null); setProblem(explain(e)); await new Promise(r => setTimeout(r, 4000)); } }
        }
      }
      if (!stopped) timer = window.setTimeout(loop, Math.max(0, FRAME_GAP_MS - (performance.now() - began)));
    };
    void loop();
    return () => { stopped = true; clearTimeout(timer); abort.abort(); onAnalysis(null); send('post', `/cameras/${cam.id}/stop`).then(() => invalidate('/cameras')).catch(() => undefined); };
  }, [on, run, cam.id, grab, onAnalysis]);

  return (
    <section className="panel overflow-hidden self-start">
      <div className="relative grid min-h-[260px] place-items-center bg-viewport">
        <div className={cx('relative w-full', !on && 'hidden')} style={{ aspectRatio: ratio, maxWidth: `calc(66vh * ${ratio})` }}>
          <video ref={w.video} playsInline muted onLoadedMetadata={e => setRatio(e.currentTarget.videoWidth / e.currentTarget.videoHeight || 16 / 9)} className="absolute inset-0 h-full w-full" />
          <ZoneShapes zones={cam.zones} />{analysis && <PeopleOverlay people={analysis.workers} picked={picked} />}
          <span className="absolute left-2.5 top-2.5 flex items-center gap-1.5 rounded-sm bg-viewport/80 px-2 py-0.5 text-[13.5px] font-semibold text-white"><span className="h-2.5 w-2.5 rounded-full bg-[#ff4b3e]" />Live</span>
        </div>
        {!on && <div className="px-6 py-12 text-center text-white">{w.state === 'asking' ? <p>Waiting for permission to use the camera.</p> : <><p className="mx-auto max-w-[46ch]">{WEBCAM_HELP[w.state] ?? 'The camera is off. Pictures are sent to the server for analysis while it runs; only frames that show a finding are stored.'}</p>{run && w.state !== 'unsupported' && <Button kind="primary" className="mt-4" onClick={() => w.start()}>Start camera</Button>}</>}</div>}
      </div>
      <div className="flex min-h-[58px] flex-wrap items-center justify-between gap-3 px-4 py-2.5 sm:px-5">
        <div className="min-w-0">{problem ? <span className="text-critical">{problem}</span> : on ? (analysis ? <><Readout analysis={analysis} live />{(analysis.seconds ?? 0) >= 3 && <p className="text-[14px] text-soft">The last check took {analysis.seconds} seconds, so the boxes lag behind the picture. Someone has to stay in view for at least {analysis.frames ?? 3} checks before a violation is recorded.</p>}</> : <span className="text-soft">Analysing the first picture.</span>) : !run ? <span className="text-soft">Your role cannot start monitoring.</span> : <CameraStatus c={{ ...cam, live: false, status: cam.status === 'online' ? 'offline' : cam.status }} />}</div>
        {on && <div className="flex items-center gap-2">{w.devices.length > 1 && <select aria-label="Camera device" value={w.deviceId} onChange={e => w.start(e.target.value)} className="field w-auto max-w-[220px]">{w.devices.map((d, i) => <option key={d.deviceId} value={d.deviceId}>{d.label || `Camera ${i + 1}`}</option>)}</select>}<Button onClick={w.stop}>Stop camera</Button></div>}
      </div>
    </section>
  );
};

const NetworkView: React.FC<ViewProps> = ({ cam, run, snapshot, onAnalysis, picked }) => {
  const [live, setLive] = useState<{ camera: Camera; frame: string | null; workers?: WorkerBox[]; captured_at?: string; too_dark?: boolean } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const shown = live?.camera ?? cam;
  useEffect(() => { snapshot.current = () => live?.frame ?? null; return () => { snapshot.current = null; }; }, [live, snapshot]);

  // Only while this view is open, visible and the camera is being monitored.
  useEffect(() => {
    if (!cam.monitoring) return;
    let stopped = false; let timer = 0; let status = '';
    const loop = async () => {
      if (document.visibilityState === 'visible') {
        try { const r = (await api.get(`/cameras/${cam.id}/live`)).data; if (stopped) return; setLive(r); onAnalysis(r.frame ? { workers: r.workers ?? [], too_dark: !!r.too_dark, at: 0, frames: r.confirm_frames } : null); setError(''); if (status && status !== r.camera.status) invalidate('/cameras'); status = r.camera.status; } catch (e) { if (!stopped) setError(explain(e)); }
      }
      if (!stopped) timer = window.setTimeout(loop, 1500);
    };
    void loop();
    const list = window.setInterval(() => { if (document.visibilityState === 'visible') invalidate('/violations?camera_id'); }, 15_000);
    return () => { stopped = true; clearTimeout(timer); clearInterval(list); setLive(null); onAnalysis(null); };
  }, [cam.id, cam.monitoring, onAnalysis]);

  const toggle = async () => {
    setBusy(true); setError('');
    try { await send('post', `/cameras/${cam.id}/monitoring?enabled=${!cam.monitoring}`); invalidate('/cameras', '/dashboard'); } catch (e) { setError(explain(e)); } finally { setBusy(false); }
  };
  return (
    <section className="panel self-start overflow-hidden">
      <div className="relative grid min-h-[260px] place-items-center bg-viewport">
        {live?.frame ? <div className="relative"><img src={live.frame} alt={`Current picture from ${cam.name}`} className="block max-h-[66vh] w-auto max-w-full" /><ZoneShapes zones={cam.zones} /><PeopleOverlay people={live.workers ?? []} picked={picked} /></div>
          : <p className="max-w-[46ch] px-6 py-12 text-center text-white">{!cam.monitoring ? 'Monitoring is off. While it runs, the server watches this camera even when nobody has this page open.' : shown.status === 'offline' ? shown.status_detail || 'The camera is not reachable. Reconnecting automatically.' : 'Connecting to the camera.'}</p>}
      </div>
      <div className="flex min-h-[58px] flex-wrap items-center justify-between gap-3 px-4 py-2.5 sm:px-5">
        <div>{error ? <span className="text-critical">{error}</span> : live?.frame ? <><Readout live analysis={{ workers: live.workers ?? [], too_dark: !!live.too_dark, at: 0 }} /><p className="text-[14px] text-soft">Picture from {dayTime(live.captured_at)}</p></> : <CameraStatus c={shown} />}</div>
        {run && <Button kind={cam.monitoring ? 'plain' : 'primary'} busy={busy} onClick={toggle}>{cam.monitoring ? 'Stop monitoring' : 'Start monitoring'}</Button>}
      </div>
    </section>
  );
};

const ZoneEditor: React.FC<{ cam: Camera; image: string | null; onClose: () => void }> = ({ cam, image, onClose }) => {
  const [zones, setZones] = useState<Zone[]>(cam.zones);
  const [draft, setDraft] = useState<[number, number][]>([]);
  const [name, setName] = useState('');
  const [severity, setSeverity] = useState<Severity>('high');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const add = (e: React.MouseEvent) => { const r = e.currentTarget.getBoundingClientRect(); setDraft(d => [...d, [+((e.clientX - r.left) / r.width).toFixed(4), +((e.clientY - r.top) / r.height).toFixed(4)]]); };
  const keep = () => { setZones(z => [...z, { name: name.trim() || `Zone ${z.length + 1}`, severity, polygon: draft }]); setDraft([]); setName(''); };
  const save = async () => {
    setBusy(true); setError('');
    try { await send('patch', `/cameras/${cam.id}`, { zones }); invalidate('/cameras'); onClose(); } catch (e) { setError(explain(e)); setBusy(false); }
  };
  return (
    <Dialog wide title="Restricted zones" onClose={onClose}>
      <p className="text-soft">Anyone whose feet are inside a zone raises a violation. {image ? 'Click on the picture to set the corners of a zone, at least three.' : 'Start the camera first to draw on its current picture.'}</p>
      {image && <div className="relative mx-auto mt-3 w-fit cursor-crosshair select-none bg-viewport" onClick={add}><img src={image} alt="Current camera picture" className="block max-h-[52vh] w-auto max-w-full" draggable={false} /><ZoneShapes zones={zones} /><svg viewBox="0 0 1 1" preserveAspectRatio="none" className="pointer-events-none absolute inset-0 h-full w-full" aria-hidden="true"><polygon points={draft.map(p => p.join(',')).join(' ')} fill="rgba(0,83,135,.3)" stroke="#fff" strokeWidth="2" vectorEffect="non-scaling-stroke" /></svg>{draft.map((p, i) => <span key={i} className="pointer-events-none absolute -ml-1.5 -mt-1.5 h-3 w-3 rounded-full border-2 border-white bg-accent" style={{ left: `${p[0] * 100}%`, top: `${p[1] * 100}%` }} />)}</div>}
      {draft.length > 0 && <div className="mt-3 flex flex-wrap items-end gap-3"><Field label="Zone name" className="min-w-40 flex-1"><input value={name} maxLength={80} placeholder="Crane swing area" onChange={e => setName(e.target.value)} /></Field><Field label="Severity"><select value={severity} onChange={e => setSeverity(e.target.value as Severity)}>{(['critical', 'high', 'medium', 'low'] as Severity[]).map(s => <option key={s} value={s}>{SEVERITY_LABEL[s]}</option>)}</select></Field><Button onClick={() => setDraft(d => d.slice(0, -1))}>Undo corner</Button><Button kind="primary" disabled={draft.length < 3} onClick={keep}>Add zone</Button></div>}
      <ul className="mt-4 divide-y divide-line border-y border-line">{zones.map((z, i) => <li key={i} className="flex items-center justify-between py-2"><span><strong className="font-semibold">{z.name}</strong> <span className="text-soft">{SEVERITY_LABEL[z.severity].toLowerCase()} severity</span></span><Button kind="quiet" small onClick={() => setZones(x => x.filter((_, k) => k !== i))}>Remove</Button></li>)}{!zones.length && <li className="py-3 text-soft">No zones on this camera.</li>}</ul>
      {error && <Notice tone="error" className="mt-3">{error}</Notice>}
      <div className="mt-4 flex justify-end gap-2"><Button onClick={onClose}>Cancel</Button><Button kind="primary" busy={busy} disabled={draft.length > 0} onClick={save}>Save zones</Button></div>
    </Dialog>
  );
};
