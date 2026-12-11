import { useEffect, useMemo, useRef, useState } from 'react';
import { Check, FileVideo, ImageUp, Upload as UploadIcon } from 'lucide-react';
import { useSafety } from '../../app/SafetyContext';
import { download, explain, invalidate, send, useApi } from '../../lib/data';
import { ago, bytes, clock, dayTime, media, plural } from '../../lib/format';
import { href, navigate } from '../../lib/router';
import type { Upload, Violation } from '../../lib/types';
import { Evidence } from '../../ui/evidence';
import { complete, HowToRead, PeopleOverlay, PeoplePanel, unpack } from '../../ui/people';
import type { ShortWorker } from '../../ui/people';
import { Button, Confirm, cx, Dialog, Empty, Field, Loading, Notice, Section, SEVERITY_COLOR, SeverityTag, StatusTag, toast } from '../../ui/kit';
import { MonitoringPage } from './frame';

type Kind = Upload['kind'];
const KIND = {
  image: { tab: 'photos', one: 'photo', many: 'photos', match: /\.(jpe?g|png|webp)$/i, accept: 'image/jpeg,image/png,image/webp', formats: 'JPG, PNG or WebP', icon: ImageUp, lead: 'Upload photos from site. Everyone in them is checked item by item, and you decide which findings to keep.' },
  video: { tab: 'videos', one: 'video', many: 'videos', match: /\.(mp4|mov|m4v|webm|avi|mkv)$/i, accept: 'video/*,.mkv,.avi', formats: 'MP4, MOV, WebM, AVI or MKV', icon: FileVideo, lead: 'Upload a recording. People are followed through it, and one continuous incident is recorded once, with its time and a picture.' },
} as const;

const pending = (u?: Upload | null) => u?.status === 'queued' || u?.status === 'processing';
/** Checks on running jobs only, every few seconds, while the page is visible. */
const useProgress = (active: boolean, prefix: string) => useEffect(() => {
  if (!active) return;
  const t = setInterval(() => { if (document.visibilityState === 'visible') invalidate(prefix); }, 3000);
  return () => { clearInterval(t); invalidate('/violations', '/dashboard', '/notifications'); };
}, [active, prefix]);

const JobState: React.FC<{ u: Upload }> = ({ u }) => {
  if (u.status === 'queued') return <span className="text-soft">Waiting to start</span>;
  if (u.status === 'processing') return <span className="flex items-center gap-2">Analysing<progress value={u.progress} max={1} className="h-2 w-24 accent-accent" aria-label="Analysis progress" /><span className="tabular">{Math.round(u.progress * 100)}%</span></span>;
  if (u.status === 'failed') return <span className="text-critical">{u.error || 'Failed'}</span>;
  const n = Object.values(u.result?.findings ?? {}).reduce((a, b) => a + b, 0);
  return <span className={n ? 'font-semibold' : 'text-soft'}>{n ? plural(n, 'possible violation') : 'Nothing found'}</span>;
};

export const FileList: React.FC<{ kind: Kind }> = ({ kind }) => {
  const { project, withCap, meta } = useSafety(); const k = KIND[kind];
  const { data, error, loading, reload } = useApi<Upload[]>(`/uploads?kind=${kind}${project ? `&project_id=${project.id}` : ''}`);
  const options = withCap('monitoring.run').filter(p => !project || p.id === project.id);
  const [pid, setPid] = useState(''); const [zone, setZone] = useState(''); const [over, setOver] = useState(false);
  const [sending, setSending] = useState<{ name: string; pct: number } | null>(null); const [problems, setProblems] = useState<string[]>([]);
  const abort = useRef<AbortController | null>(null);
  useProgress(!!data?.some(pending), '/uploads');
  useEffect(() => () => abort.current?.abort(), []);
  const target = options.find(p => String(p.id) === pid) ?? options[0];
  const limit = kind === 'video' ? meta?.limits.video_mb ?? 300 : meta?.limits.image_mb ?? 15;

  const upload = async (files: File[]) => {
    if (!target || sending) return;
    const errors: string[] = []; let last = '';
    for (const file of files) {
      const other = kind === 'image' ? KIND.video : KIND.image;
      if (other.match.test(file.name)) { errors.push(`${file.name}: this is a ${other.one}. Open the ${kind === 'image' ? 'Video' : 'Photo'} Analysis tab to check it.`); continue; }
      if (!k.match.test(file.name)) { errors.push(`${file.name}: use ${k.formats}.`); continue; }
      if (file.size > limit * 1048576) { errors.push(`${file.name}: larger than the ${limit} MB limit.`); continue; }
      const body = new FormData(); body.append('file', file); body.append('project_id', String(target.id)); if (zone) body.append('work_zone', zone);
      abort.current = new AbortController(); setSending({ name: file.name, pct: 0 });
      try { last = (await send<Upload>('post', '/uploads', body, { timeout: 0, signal: abort.current.signal, onUploadProgress: (e: any) => setSending({ name: file.name, pct: e.total ? e.loaded / e.total : 0 }) })).id; invalidate('/uploads'); }
      catch (e: any) { if (e.code === 'ERR_CANCELED') break; errors.push(`${file.name}: ${explain(e)}`); }
    }
    setSending(null); setProblems(errors);
    if (last && files.length === 1) navigate(`monitoring/${k.tab}/${last}`);
  };
  return (
    <MonitoringPage tab={k.tab} lead={k.lead}>
      {target && <div className="panel mb-4 p-4 sm:p-5">
        {(options.length > 1 || target.work_zones.length > 0) && <div className="mb-4 flex flex-wrap gap-4">
          {options.length > 1 && <Field label="Project" className="w-full sm:w-64"><select value={String(target.id)} onChange={e => { setPid(e.target.value); setZone(''); }}>{options.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></Field>}
          {target.work_zones.length > 0 && <Field label="Work zone" optional className="w-full sm:w-64"><select value={zone} onChange={e => setZone(e.target.value)}><option value="">Not specified</option>{target.work_zones.map(z => <option key={z}>{z}</option>)}</select></Field>}
        </div>}
        {sending ? <div className="rounded-lg border border-line px-5 py-6"><p className="mb-2 truncate font-medium">{sending.pct < 1 ? 'Uploading' : 'Saving'} {sending.name}</p><progress value={sending.pct} max={1} className="h-2 w-full accent-accent" aria-label="Upload progress" /><div className="mt-2 flex items-center justify-between"><span className="tabular text-soft">{Math.round(sending.pct * 100)}%</span><Button small onClick={() => abort.current?.abort()}>Cancel</Button></div></div>
          : <label onDragOver={e => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)} onDrop={e => { e.preventDefault(); setOver(false); void upload([...e.dataTransfer.files]); }}
            className={cx('flex cursor-pointer flex-col items-center rounded-xl border-2 border-dashed px-5 py-9 text-center focus-within:border-accent', over ? 'border-accent bg-tint' : 'border-line-strong hover:border-accent hover:bg-sunken')}>
            <UploadIcon size={24} className="text-accent" aria-hidden="true" /><span className="mt-2 font-semibold">Drop {k.many} here or choose them</span><span className="mt-0.5 text-[14px] text-soft">{k.formats}, up to {limit} MB{kind === 'video' && ` and ${meta?.limits.video_minutes ?? 30} minutes`}. Analysis runs on the server, so you can leave this page.</span>
            <input type="file" multiple accept={k.accept} className="sr-only" onChange={e => { void upload([...(e.target.files ?? [])]); e.target.value = ''; }} /></label>}
        {problems.length > 0 && <Notice tone="error" className="mt-3"><ul>{problems.map(p => <li key={p}>{p}</li>)}</ul></Notice>}
      </div>}
      {error && <Notice tone="error" onRetry={reload} className="mb-4">{error}</Notice>}
      <Section flush title={`Analysed ${k.many}`}>
        {loading ? <div className="px-5"><Loading /></div> : data?.length ? <ul>{data.map(u => <li key={u.id} className="border-t border-line"><a href={href(`monitoring/${k.tab}/${u.id}`)} className="flex flex-wrap items-center justify-between gap-x-5 gap-y-1 px-4 py-3 hover:bg-sunken sm:px-5"><span className="min-w-0 flex-1"><span className="block truncate font-semibold text-accent">{u.filename}</span><span className="block text-[14px] text-soft">{bytes(u.size_bytes)}, {ago(u.created_at)}{u.work_zone && `, ${u.work_zone}`}</span></span><JobState u={u} /></a></li>)}</ul>
          : !error && <Empty icon={k.icon} title={`No ${k.many} yet`}>{target ? `Upload a ${k.one} to see what the detection finds.` : `The ${k.many} your team analyses appear here.`}</Empty>}
      </Section>
    </MonitoringPage>
  );
};

/** Each finding with its picture, to confirm or to reject on the spot. */
const Findings: React.FC<{ found: Violation[]; canReview: boolean; onJump?: (t: number) => void }> = ({ found, canReview, onJump }) => {
  const [busy, setBusy] = useState(0); const [reject, setReject] = useState<Violation | null>(null); const [note, setNote] = useState(''); const [error, setError] = useState('');
  const act = async (v: Violation, action: 'confirm' | 'reject', text = '') => {
    setBusy(v.id); setError('');
    try { await send('post', `/violations/${v.id}/actions`, { action, note: text }); invalidate('/violations', '/dashboard', '/projects', '/reports', '/notifications', '/uploads'); toast(action === 'confirm' ? 'Confirmed and saved as an open violation.' : 'Marked as a false positive.'); setReject(null); setNote(''); }
    catch (e) { if (action === 'reject') setError(explain(e)); else toast(explain(e), 'error'); } finally { setBusy(0); }
  };
  return <><ul>{found.map(v => <li key={v.id} className="border-t border-line px-4 py-3 sm:px-5">
    <div className="flex gap-3.5">
      <Evidence thumb src={v.evidence_url} boxes={v.boxes} severity={v.severity} label={v.label} className="h-[76px] w-[92px] shrink-0 rounded-md" />
      <div className="min-w-0 flex-1"><div className="flex items-start justify-between gap-2"><a href={href(`violations/${v.id}`)} className="font-semibold hover:text-accent hover:underline">{v.label}</a><SeverityTag value={v.severity} /></div>
        <p className="text-[14px] text-soft">{[v.confidence !== null && `${Math.round(v.confidence * 100)}% confidence`, onJump && v.occurrences > 1 && `seen in ${v.occurrences} frames`].filter(Boolean).join(', ')}</p>
        <div className="mt-0.5 flex flex-wrap items-center gap-x-3">{onJump && v.video_offset_s !== null && <button type="button" onClick={() => onJump(v.video_offset_s!)} className="tabular text-[14px] font-semibold text-accent hover:underline">Go to {clock(v.video_offset_s)}</button>}<StatusTag value={v.status} /></div></div></div>
    {canReview && v.status === 'needs_review' && <div className="mt-2.5 flex gap-2"><Button small kind="primary" busy={busy === v.id && !reject} onClick={() => act(v, 'confirm')}><Check size={15} strokeWidth={2.6} aria-hidden="true" />Confirm and save</Button><Button small disabled={busy === v.id} onClick={() => { setError(''); setReject(v); }}>Not a violation</Button></div>}
  </li>)}</ul>
    {reject && <Dialog title="Not a violation" onClose={() => setReject(null)}><form className="space-y-4" onSubmit={e => { e.preventDefault(); void act(reject, 'reject', note); }}>
      <p className="text-soft">{reject.label} leaves the open list. The record and its picture are kept.</p>
      <Field label="What does the picture really show?"><textarea required autoFocus rows={3} value={note} onChange={e => setNote(e.target.value)} /></Field>{error && <Notice tone="error">{error}</Notice>}
      <div className="flex justify-end gap-2"><Button onClick={() => setReject(null)}>Cancel</Button><Button type="submit" kind="primary" busy={busy === reject.id}>Mark as a false positive</Button></div></form></Dialog>}
  </>;
};

export const FileResult: React.FC<{ id: string }> = ({ id }) => {
  const { can } = useSafety();
  const { data: u, error, reload } = useApi<Upload>(`/uploads/${id}`);
  useProgress(pending(u), `/uploads/${id}`);
  const video = useRef<HTMLVideoElement>(null);
  const [busy, setBusy] = useState(false); const [problem, setProblem] = useState(''); const [picked, setPicked] = useState<number | null>(null); const [gone, setGone] = useState(false);
  const [at, setAt] = useState(0); const [unplayable, setUnplayable] = useState(false); const [ratio, setRatio] = useState(16 / 9);
  const isVideo = u?.kind === 'video'; const tab = window.location.hash.includes('/videos/') && !u || isVideo ? 'videos' : 'photos'; const k = KIND[tab === 'videos' ? 'video' : 'image'];
  const frames = u?.result?.frames; const step = frames && frames.length > 1 ? (frames[frames.length - 1][0] - frames[0][0]) / (frames.length - 1) : 1;
  // The analysed moment closest to what the video shows now.
  const moment = useMemo(() => { if (!frames?.length) return null; let best = frames[0]; for (const f of frames) if (Math.abs(f[0] - at) < Math.abs(best[0] - at)) best = f; return Math.abs(best[0] - at) <= step * 1.5 ? best : null; }, [frames, at, step]);
  const now = useMemo(() => moment ? unpack(moment[1] as ShortWorker[]) : [], [moment]);
  // Follow playback closely; the video element itself reports its time only four times a second.
  useEffect(() => {
    const v = video.current; if (!v || !frames?.length) return;
    let run = 0; const tick = () => { setAt(v.currentTime); if (!v.paused && !v.ended) run = requestAnimationFrame(tick); };
    const go = () => { cancelAnimationFrame(run); tick(); };
    for (const e of ['play', 'pause', 'seeked', 'loadeddata']) v.addEventListener(e, go);
    return () => { cancelAnimationFrame(run); for (const e of ['play', 'pause', 'seeked', 'loadeddata']) v.removeEventListener(e, go); };
  }, [frames]);
  const back = { href: href(`monitoring/${tab}`), label: tab === 'videos' ? 'Video analysis' : 'Photo analysis' };
  if (!u) return <MonitoringPage tab={tab} title="Analysis" back={back}>{error ? <Notice tone="error" onRetry={reload}>{error}</Notice> : <Loading />}</MonitoringPage>;
  const r = u.result; const found = u.violations ?? []; const done = u.status === 'done'; const workers = (r?.workers ?? []).map(complete);
  const open = found.filter(v => v.status === 'needs_review').length;
  const jump = (t: number) => { const v = video.current; if (v) { v.pause(); v.currentTime = t; v.scrollIntoView({ block: 'center', behavior: 'smooth' }); } };
  const report = async () => { setBusy(true); setProblem(''); try { await download(`/reports/uploads/${id}.pdf`, `analysis-${u.filename}.pdf`); } catch (e: any) { setProblem(e.message); } finally { setBusy(false); } };
  return (
    <MonitoringPage tab={tab} title={u.filename} back={back} lead={`Uploaded ${dayTime(u.created_at)}${u.work_zone ? `, ${u.work_zone}` : ''}`} actions={<>{can('cameras.manage', u.project_id) && u.media_url && !pending(u) && <Button onClick={() => setGone(true)}>Delete file</Button>}{done && <Button kind="primary" busy={busy} onClick={report}>Download report</Button>}</>}>
      {problem && <Notice tone="error" className="mb-4">{problem}</Notice>}
      <div className="grid gap-4 xl:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)]">
        <div className="min-w-0 space-y-4 self-start">
          <section className="panel overflow-hidden">
            <div className="grid min-h-[200px] place-items-center bg-viewport">
              {!u.media_url ? <p className="p-8 text-white">The original file has been deleted.</p> : isVideo
                ? <div className="relative w-full" style={{ aspectRatio: ratio, maxWidth: `calc(66vh * ${ratio})` }}><video ref={video} src={media(u.media_url)} controls playsInline preload="auto" onError={() => setUnplayable(true)} onLoadedMetadata={e => setRatio(e.currentTarget.videoWidth / e.currentTarget.videoHeight || 16 / 9)} className="absolute inset-0 h-full w-full" /><div className="pointer-events-none absolute inset-0"><PeopleOverlay people={now} picked={picked} /></div></div>
                : <div className="relative"><img src={media(u.media_url)} alt={u.filename} className="block max-h-[70vh] w-auto max-w-full" /><PeopleOverlay people={workers} picked={picked} /></div>}
            </div>
            {isVideo && unplayable && <Notice tone="warn" className="m-4">Your browser cannot play this video format. The analysis is not affected, and every finding has its own picture.</Notice>}
            {isVideo && done && !!r?.duration_s && <div className="px-5 pb-4 pt-3"><p className="mb-1.5 text-[14px] text-soft">{found.length ? 'Recorded violations. Select one to jump to it.' : 'No violation was recorded in this video.'}</p>
              <div className="relative h-7 rounded-sm bg-page"><span aria-hidden="true" className="absolute inset-y-0 w-px bg-ink" style={{ left: `${Math.min(100, at / r.duration_s * 100)}%` }} />{found.map(v => <button key={v.id} type="button" title={`${v.label} at ${clock(v.video_offset_s ?? 0)}`} aria-label={`${v.label} at ${clock(v.video_offset_s ?? 0)}`} onClick={() => jump(v.video_offset_s ?? 0)} className="absolute inset-y-0.5 w-2 -translate-x-1/2 rounded-sm" style={{ left: `${Math.min(99, Math.max(1, (v.video_offset_s ?? 0) / r.duration_s! * 100))}%`, background: SEVERITY_COLOR[v.severity] }} />)}</div></div>}
          </section>
          {done && <HowToRead frames={r?.confirm_frames} />}
        </div>
        <div className="min-w-0 space-y-4 self-start">
          <Section title="Result">
            {u.status === 'failed' ? <Notice tone="error">{u.error}</Notice> : !done ? <div className="py-2"><JobState u={u} /><p className="mt-2 text-[14px] text-soft">You can leave this page. You will be notified when it is finished.</p></div> : r && <div className="space-y-2">
              {r.too_dark && <Notice tone="warn">{isVideo ? 'Most of this video' : 'This photo'} is too dark to judge protective equipment.</Notice>}
              <p><strong className="font-semibold">{found.length ? plural(found.length, isVideo ? 'violation' : 'possible violation') : `No ${isVideo ? 'violations' : 'possible violations'}`}</strong>{isVideo ? `. Up to ${plural(r.people, 'person', 'people')} in view at once.` : `, ${plural(r.people, 'person', 'people')} detected.`}{open > 0 && ` ${open} waiting for your review.`}</p>
              {isVideo && <p className="text-[14px] text-soft">{clock(r.duration_s ?? 0)} long, {r.frames_analysed} frames checked. A violation must be visible in {r.confirm_frames} frames in a row, and one continuous incident is recorded once.</p>}
              {!found.length && <p className="text-[14px] text-soft">This does not prove the site was safe. People who are far away, hidden or cut off can be missed.</p>}</div>}
          </Section>
          {found.length > 0 && <Section flush title={isVideo ? 'Violations and evidence' : 'Findings to review'}><Findings found={found} canReview={can('violations.review', u.project_id)} onJump={isVideo && u.media_url ? jump : undefined} /></Section>}
          {done && !isVideo && <Section flush title="People in this photo" note={workers.length > 1 ? 'Select a person to highlight them.' : undefined}><PeoplePanel people={workers} picked={picked} onPick={setPicked} empty="Nobody was detected in this photo." /></Section>}
          {done && isVideo && !!frames?.length && u.media_url && <Section flush title={`People at ${clock(at)}`} note="Play or move through the video to see other moments."><PeoplePanel people={now} picked={picked} onPick={setPicked} empty="Nobody was detected at this moment." /></Section>}
        </div>
      </div>
      {gone && <Confirm danger title="Delete the original file?" action="Delete the file" onClose={() => setGone(false)} onConfirm={async () => { try { await send('delete', `/uploads/${id}`); } catch (x) { throw new Error(explain(x)); } invalidate('/uploads'); }}>It cannot be brought back. Violations found in it keep their own image.</Confirm>}
    </MonitoringPage>
  );
};
