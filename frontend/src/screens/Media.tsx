import { useEffect, useRef, useState } from 'react';
import { Upload as UploadIcon } from 'lucide-react';
import { useSafety } from '../app/SafetyContext';
import { download, explain, invalidate, send, useApi } from '../lib/data';
import { ago, bytes, clock, dayTime, media, plural } from '../lib/format';
import { href, navigate } from '../lib/router';
import type { Upload } from '../lib/types';
import { WorkerOverlay } from '../ui/evidence';
import { Button, cx, Empty, Field, Loading, Notice, Page, Section, SeverityTag, StatusTag } from '../ui/kit';
import { ViolationLine } from './Dashboard';

const VIDEO = /\.(mp4|mov|m4v|webm|avi|mkv)$/i;
const IMAGE = /\.(jpe?g|png|webp)$/i;

export default function MediaScreen({ id }: { id?: string }) { return id ? <Result id={id} key={id} /> : <MediaList />; }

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

const MediaList = () => {
  const { project, withCap, meta } = useSafety();
  const { data, error, loading, reload } = useApi<Upload[]>(`/uploads${project ? `?project_id=${project.id}` : ''}`);
  const options = withCap('monitoring.run').filter(p => !project || p.id === project.id);
  const [pid, setPid] = useState('');
  const [zone, setZone] = useState('');
  const [over, setOver] = useState(false);
  const [sending, setSending] = useState<{ name: string; pct: number } | null>(null);
  const [problems, setProblems] = useState<string[]>([]);
  const abort = useRef<AbortController | null>(null);
  useProgress(!!data?.some(pending), '/uploads');
  useEffect(() => () => abort.current?.abort(), []);
  const target = options.find(p => String(p.id) === pid) ?? options[0];

  const upload = async (files: File[]) => {
    if (!target || sending) return;
    const errors: string[] = []; let last = '';
    for (const file of files) {
      const video = VIDEO.test(file.name); const limit = video ? meta?.limits.video_mb ?? 300 : meta?.limits.image_mb ?? 15;
      if (!video && !IMAGE.test(file.name)) { errors.push(`${file.name}: use JPG, PNG, WebP, MP4, MOV, WebM, AVI or MKV.`); continue; }
      if (file.size > limit * 1048576) { errors.push(`${file.name}: larger than the ${limit} MB limit.`); continue; }
      const body = new FormData(); body.append('file', file); body.append('project_id', String(target.id)); if (zone) body.append('work_zone', zone);
      abort.current = new AbortController(); setSending({ name: file.name, pct: 0 });
      try { last = (await send<Upload>('post', '/uploads', body, { timeout: 0, signal: abort.current.signal, onUploadProgress: (e: any) => setSending({ name: file.name, pct: e.total ? e.loaded / e.total : 0 }) })).id; invalidate('/uploads'); }
      catch (e: any) { if (e.code === 'ERR_CANCELED') break; errors.push(`${file.name}: ${explain(e)}`); }
    }
    setSending(null); setProblems(errors);
    if (last && files.length === 1) navigate(`media/${last}`);
  };
  return (
    <Page wide title="Photo and video analysis" lead="Check pictures or recordings from site. Analysis runs on the server, so you can leave this page.">
      {target && <div className="panel mb-4 p-4 sm:p-5">
        <div className="mb-4 flex flex-wrap gap-4">
          {options.length > 1 && <Field label="Project" className="w-full sm:w-64"><select value={String(target.id)} onChange={e => { setPid(e.target.value); setZone(''); }}>{options.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></Field>}
          {target.work_zones.length > 0 && <Field label="Work zone" optional className="w-full sm:w-64"><select value={zone} onChange={e => setZone(e.target.value)}><option value="">Not specified</option>{target.work_zones.map(z => <option key={z}>{z}</option>)}</select></Field>}
        </div>
        {sending ? <div className="rounded border border-line px-5 py-6"><p className="mb-2 truncate font-medium">{sending.pct < 1 ? 'Uploading' : 'Saving'} {sending.name}</p><progress value={sending.pct} max={1} className="h-2 w-full accent-accent" aria-label="Upload progress" /><div className="mt-2 flex items-center justify-between"><span className="tabular text-soft">{Math.round(sending.pct * 100)}%</span><Button small onClick={() => abort.current?.abort()}>Cancel</Button></div></div>
          : <label onDragOver={e => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)} onDrop={e => { e.preventDefault(); setOver(false); void upload([...e.dataTransfer.files]); }}
            className={cx('flex cursor-pointer flex-col items-center rounded border-2 border-dashed px-5 py-9 text-center focus-within:border-accent', over ? 'border-accent bg-tint' : 'border-line-strong hover:border-accent hover:bg-sunken')}>
            <UploadIcon size={24} className="text-accent" aria-hidden="true" /><span className="mt-2 font-semibold">Drop files here or choose them</span><span className="mt-0.5 text-[14px] text-soft">Photos up to {meta?.limits.image_mb ?? 15} MB. Videos up to {meta?.limits.video_mb ?? 300} MB and {meta?.limits.video_minutes ?? 30} minutes.</span>
            <input type="file" multiple accept="image/jpeg,image/png,image/webp,video/*,.mkv,.avi" className="sr-only" onChange={e => { void upload([...(e.target.files ?? [])]); e.target.value = ''; }} /></label>}
        {problems.length > 0 && <Notice tone="error" className="mt-3"><ul>{problems.map(p => <li key={p}>{p}</li>)}</ul></Notice>}
      </div>}
      {error && <Notice tone="error" onRetry={reload} className="mb-4">{error}</Notice>}
      <Section flush title="Analysed files">
        {loading ? <div className="px-5"><Loading /></div> : data?.length ? <ul>{data.map(u => <li key={u.id} className="border-t border-line"><a href={href(`media/${u.id}`)} className="flex flex-wrap items-center justify-between gap-x-5 gap-y-1 px-4 py-3 hover:bg-sunken sm:px-5"><span className="min-w-0 flex-1"><span className="block truncate font-semibold text-accent">{u.filename}</span><span className="block text-[14px] text-soft">{u.kind === 'video' ? 'Video' : 'Photo'}, {bytes(u.size_bytes)}, {ago(u.created_at)}{u.work_zone && `, ${u.work_zone}`}</span></span><JobState u={u} /></a></li>)}</ul>
          : !error && <Empty title="No files yet">{target ? 'Upload a photo or a video to see what the detection finds.' : 'Files analysed by your team appear here.'}</Empty>}
      </Section>
    </Page>
  );
};

const Result: React.FC<{ id: string }> = ({ id }) => {
  const { can } = useSafety();
  const { data: u, error, reload } = useApi<Upload>(`/uploads/${id}`);
  useProgress(pending(u), `/uploads/${id}`);
  const video = useRef<HTMLVideoElement>(null);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState('');
  const [picked, setPicked] = useState<number | null>(null);
  const [gone, setGone] = useState(false);
  const back = { href: href('media'), label: 'Photo and video' };
  if (!u) return <Page title="Analysis" back={back}>{error ? <Notice tone="error" onRetry={reload}>{error}</Notice> : <Loading />}</Page>;
  const r = u.result; const found = u.violations ?? []; const done = u.status === 'done';
  const workers = r?.workers ?? [];
  const report = async () => { setBusy(true); setProblem(''); try { await download(`/reports/uploads/${id}.pdf`, `analysis-${u.filename}.pdf`); } catch (e: any) { setProblem(e.message); } finally { setBusy(false); } };
  const remove = async () => { setProblem(''); try { await send('delete', `/uploads/${id}`); invalidate('/uploads'); setGone(false); } catch (e) { setProblem(explain(e)); } };
  return (
    <Page wide title={u.filename} back={back} lead={`${u.kind === 'video' ? 'Video' : 'Photo'}, uploaded ${dayTime(u.created_at)}${u.work_zone ? `, ${u.work_zone}` : ''}`} actions={<>{can('cameras.manage', u.project_id) && u.media_url && !pending(u) && <Button onClick={() => setGone(true)}>Delete file</Button>}{done && <Button kind="primary" busy={busy} onClick={report}>Download report</Button>}</>}>
      {problem && <Notice tone="error" className="mb-4">{problem}</Notice>}
      {gone && <Notice tone="warn" className="mb-4">Delete the original file for good? Violations found in it keep their own image. <button type="button" onClick={remove} className="font-semibold underline">Delete the file</button> or <button type="button" onClick={() => setGone(false)} className="font-semibold underline">keep it</button></Notice>}
      <div className="grid gap-4 xl:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)]">
        <section className="panel self-start overflow-hidden">
          <div className="grid min-h-[200px] place-items-center bg-viewport">
            {!u.media_url ? <p className="p-8 text-white">The original file has been deleted.</p> : u.kind === 'video' ? <video ref={video} src={media(u.media_url)} controls preload="metadata" className="max-h-[66vh] w-full" />
              : <div className="relative"><img src={media(u.media_url)} alt={u.filename} className="block max-h-[70vh] w-auto max-w-full" /><WorkerOverlay workers={picked === null ? workers : workers.filter((_, i) => i === picked)} /></div>}
          </div>
          {u.kind === 'video' && found.length > 0 && r?.duration_s && <div className="px-5 pb-4 pt-3"><p className="mb-1.5 text-[14px] text-soft">Findings in the video. Select one to jump to it.</p><div className="relative h-7 rounded-sm bg-page">{found.map(v => <button key={v.id} type="button" title={`${v.label} at ${clock(v.video_offset_s ?? 0)}`} aria-label={`${v.label} at ${clock(v.video_offset_s ?? 0)}`} onClick={() => { if (video.current) { video.current.currentTime = v.video_offset_s ?? 0; void video.current.play(); } }} className="absolute inset-y-0.5 w-2 -translate-x-1/2 rounded-sm bg-critical" style={{ left: `${Math.min(99, (v.video_offset_s ?? 0) / r.duration_s! * 100)}%` }} />)}</div></div>}
        </section>
        <div className="min-w-0 space-y-4">
          <Section title="Result">
            {u.status === 'failed' ? <Notice tone="error">{u.error}</Notice> : !done ? <div className="py-2"><JobState u={u} /><p className="mt-2 text-[14px] text-soft">You can leave this page. You will be notified when it is finished.</p></div> : r && <div className="space-y-2">
              {r.too_dark && <Notice tone="warn">{u.kind === 'video' ? 'Most of this video' : 'This photo'} is too dark to judge protective equipment.</Notice>}
              <p><strong className="font-semibold">{found.length ? plural(found.length, 'possible violation') : 'No possible violations'}</strong>{u.kind === 'video' ? `. Up to ${plural(r.people, 'person', 'people')} in view at once.` : `, ${plural(r.people, 'person', 'people')} detected.`}</p>
              {u.kind === 'video' && <p className="text-[14px] text-soft">{clock(r.duration_s ?? 0)} long, {r.frames_analysed} frames checked. Something must be visible in {r.confirm_frames} frames before it counts, and each person is counted once.</p>}
              {!found.length && <p className="text-[14px] text-soft">This does not prove the site was safe. People who are far away, hidden or cut off can be missed.</p>}</div>}
          </Section>
          {done && u.kind === 'image' && workers.length > 0 && <Section flush title="People in this photo" note="Select a person to see only their result."><ul>{workers.map((w, i) => <li key={i} className="border-t border-line"><button type="button" aria-pressed={picked === i} onClick={() => setPicked(p => p === i ? null : i)} className={cx('w-full px-5 py-2.5 text-left', picked === i ? 'bg-tint' : 'hover:bg-sunken')}><span className="font-semibold">Person {i + 1}</span><span className="block text-[14px] text-soft">{Object.entries(w.ppe).map(([k, p]) => `${k}: ${p.state === 'uncertain' ? 'unclear' : p.state}`).join(', ')}{w.zone && `, in zone ${w.zone}`}</span></button></li>)}</ul></Section>}
          {found.length > 0 && <Section flush title="Recorded violations">{u.kind === 'video' ? <ul>{found.map(v => <li key={v.id} className="flex items-center gap-3 border-t border-line px-5 py-2.5"><button type="button" onClick={() => { if (video.current) video.current.currentTime = v.video_offset_s ?? 0; }} className="tabular font-medium text-accent underline">{clock(v.video_offset_s ?? 0)}</button><a href={href(`violations/${v.id}`)} className="min-w-0 flex-1 font-semibold hover:underline">{v.label}<span className="block font-normal"><StatusTag value={v.status} /></span></a><SeverityTag value={v.severity} /></li>)}</ul> : found.map(v => <ViolationLine key={v.id} v={v} />)}</Section>}
        </div>
      </div>
    </Page>
  );
};
