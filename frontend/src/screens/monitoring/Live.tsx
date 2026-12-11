import React, { useEffect, useState } from 'react';
import { Camera as CameraIcon, Cctv, MonitorSmartphone, MoreHorizontal, Plus, Search } from 'lucide-react';
import { useSafety } from '../../app/SafetyContext';
import { explain, invalidate, send, useApi } from '../../lib/data';
import { ago, plural } from '../../lib/format';
import { href, navigate, useRoute } from '../../lib/router';
import type { Camera, Violation } from '../../lib/types';
import { Button, Confirm, cx, Dialog, Empty, Field, LinkButton, Loading, Menu, menuItem, More, Notice, Section, toast } from '../../ui/kit';
import { ViolationLine } from '../blocks';
import { MonitoringPage } from './frame';

export const TYPE: Record<Camera['source_type'], string> = { webcam: 'This device', rtsp: 'RTSP camera', http: 'HTTP camera' };

export const CameraStatus: React.FC<{ c: Camera }> = ({ c }) => {
  const [dot, text] = c.live ? ['bg-critical', 'Live'] : c.status === 'online' ? ['bg-ok', 'Connected, not monitoring'] : c.status === 'untested' ? ['bg-line-strong', 'Never connected']
    : c.source_type === 'webcam' ? ['bg-line-strong', 'Not in use'] : c.status === 'error' ? ['bg-critical', 'Connection failed'] : ['bg-critical', 'Offline'];
  return <span className="inline-flex items-center gap-1.5 font-medium"><span aria-hidden="true" className={cx('h-2.5 w-2.5 rounded-full', dot)} />{text}</span>;
};

/** The latest picture of a camera the server is watching. Loaded when the card appears and then now and again. */
const LivePicture: React.FC<{ c: Camera }> = ({ c }) => {
  const url = `/cameras/${c.id}/live`; const { data } = useApi<{ frame: string | null }>(url);
  useEffect(() => { const t = setInterval(() => { if (document.visibilityState === 'visible') invalidate(url); }, 20_000); return () => clearInterval(t); }, [url]);
  return data?.frame ? <img src={data.frame} alt="" className="absolute inset-0 h-full w-full object-cover" /> : null;
};

export const LiveCameras: React.FC = () => {
  const { project, projects, can, withCap } = useSafety(); const { query } = useRoute();
  const scope = project ? `?project_id=${project.id}` : '';
  const { data, error, loading, reload } = useApi<Camera[]>(`/cameras${scope}`);
  const { data: alerts } = useApi<{ total: number; items: Violation[] }>(can('violations.view', project?.id) ? `/violations?source=live,cctv&limit=6${project ? `&project_id=${project.id}` : ''}` : null);
  const [edit, setEdit] = useState<Camera | 'new' | null>(query.get('new') ? 'new' : null);
  const [busy, setBusy] = useState<number | null>(null); const [q, setQ] = useState(''); const [state, setState] = useState('');
  const manage = withCap('cameras.manage').length > 0;
  const states: Record<string, (c: Camera) => boolean> = { live: c => c.live, monitored: c => c.monitoring, problem: c => c.source_type !== 'webcam' && ['offline', 'error'].includes(c.status), device: c => c.source_type === 'webcam' };
  const shown = (data ?? []).filter(c => (!state || states[state](c)) && `${c.name} ${c.location} ${c.work_zone ?? ''}`.toLowerCase().includes(q.toLowerCase()));

  // The camera of a laptop or phone is a camera like any other, so its findings have a place. Made once per project, then reused.
  const runnable = withCap('monitoring.run').filter(p => !project || p.id === project.id);
  const mineAlready = (data ?? []).find(c => c.source_type === 'webcam' && runnable.some(p => p.id === c.project_id));
  const home = runnable.find(p => p.capabilities.includes('cameras.manage'));
  const own = !!data && (!!mineAlready || !!home);
  const openThisDevice = async () => {
    setBusy(-1);
    try {
      const c = mineAlready ?? await send<Camera>('post', '/cameras', { project_id: home!.id, name: 'Laptop or phone camera', source_type: 'webcam', location: '', work_zone: null, description: '' });
      invalidate('/cameras', '/projects', '/dashboard'); navigate(`monitoring/live/${c.id}`, { start: 1 });
    } catch (e) { toast(explain(e), 'error'); setBusy(null); }
  };
  const act = async (c: Camera, what: 'test' | 'start' | 'stop') => {
    setBusy(c.id);
    try {
      if (what === 'test') { const r = await send('post', `/cameras/${c.id}/test`); toast(r.ok ? `${c.name} is connected and sends ${r.width} by ${r.height} video.` : `${c.name}: ${r.error}`, r.ok ? 'ok' : 'error'); }
      else { await send('post', `/cameras/${c.id}/monitoring?enabled=${what === 'start'}`); toast(what === 'start' ? `The server now watches ${c.name}.` : `Monitoring of ${c.name} stopped.`); }
      invalidate('/cameras', '/dashboard');
    } catch (e) { toast(explain(e), 'error'); } finally { setBusy(null); }
  };
  return (
    <MonitoringPage tab="live" lead="Open a camera to watch it with live detection. A violation counts as confirmed when several frames in a row show it."
      actions={<>{own && <Button busy={busy === -1} onClick={openThisDevice}><MonitorSmartphone size={17} aria-hidden="true" />Use this device's camera</Button>}{manage && <Button kind="primary" onClick={() => setEdit('new')}><Plus size={17} aria-hidden="true" />Add a camera</Button>}</>}>
      {error && <Notice tone="error" onRetry={reload}>{error}</Notice>}
      {loading ? <Loading /> : data && !data.length ? <div className="panel"><Empty icon={CameraIcon} title="No cameras yet" action={manage && <Button kind="primary" onClick={() => setEdit('new')}>Add a camera</Button>}>Use the camera of a laptop or phone on site, or connect an IP camera over RTSP or HTTP.</Empty></div> : data && <>
        <div className="mb-4 flex flex-wrap gap-2"><div className="relative w-full sm:w-64"><Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-soft" aria-hidden="true" /><input type="search" aria-label="Find a camera" placeholder="Name or place" value={q} onChange={e => setQ(e.target.value)} className="field !pl-9" /></div>
          <select aria-label="Show" value={state} onChange={e => setState(e.target.value)} className="field !w-auto"><option value="">All cameras ({data.length})</option>{([['live', 'Live now'], ['monitored', 'Watched by the server'], ['problem', 'Not reachable'], ['device', 'Laptops and phones']] as const).map(([k, l]) => <option key={k} value={k}>{l} ({data.filter(states[k]).length})</option>)}</select></div>
        {!shown.length && <div className="panel"><Empty title="No camera matches">Try another name or state.</Empty></div>}
        <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4">{shown.map(c => {
          const mine = projects.find(p => p.id === c.project_id); const network = c.source_type !== 'webcam';
          const admin = mine?.capabilities.includes('cameras.manage'); const run = mine?.capabilities.includes('monitoring.run'); const Icon = network ? Cctv : MonitorSmartphone;
          return <li key={c.id} className="panel flex flex-col overflow-hidden">
            <a href={href(`monitoring/live/${c.id}`)} className="group relative grid aspect-video place-items-center overflow-hidden bg-viewport text-plate-soft"><Icon size={38} strokeWidth={1.3} aria-hidden="true" className="transition-transform group-hover:scale-110" />{network && c.live && <LivePicture c={c} />}
              <span className="absolute left-2.5 top-2.5 rounded bg-viewport/85 px-2 py-0.5 text-[13px] text-white"><CameraStatus c={c} /></span>{!!c.detections_7d && <span className="absolute bottom-2.5 right-2.5 rounded bg-critical px-2 py-0.5 text-[13px] font-semibold text-white">{plural(c.detections_7d, 'finding')} this week</span>}<span className="sr-only">Open {c.name}</span></a>
            <div className="flex flex-1 flex-col p-4"><div className="flex items-start justify-between gap-2"><div className="min-w-0"><a href={href(`monitoring/live/${c.id}`)} className="block truncate font-head text-[18px] font-semibold leading-tight hover:text-accent">{c.name}</a><p className="truncate text-[14px] text-soft">{[!project && mine?.name, c.location || c.work_zone].filter(Boolean).join(', ') || TYPE[c.source_type]}</p></div>
              {(admin || run && network) && <Menu label={`Actions for ${c.name}`} className="iconbtn -mr-1.5 -mt-1" trigger={<MoreHorizontal size={18} aria-hidden="true" />}>{close => <>{admin && <button type="button" className={menuItem} onClick={() => { close(); setEdit(c); }}>Edit</button>}{admin && network && <button type="button" className={menuItem} onClick={() => { close(); void act(c, 'test'); }}>Test the connection</button>}{run && network && <button type="button" className={menuItem} onClick={() => { close(); void act(c, c.monitoring ? 'stop' : 'start'); }}>{c.monitoring ? 'Stop monitoring' : 'Start monitoring'}</button>}</>}</Menu>}</div>
              <p className="mt-1 text-[13.5px] text-soft">{[c.last_seen_at ? `Last picture ${ago(c.last_seen_at)}` : 'No picture received yet', c.zones.length > 0 && plural(c.zones.length, 'restricted zone')].filter(Boolean).join(', ')}</p>{c.status_detail && <p className="mt-1 text-[13.5px] text-critical">{c.status_detail}</p>}
              <span className="mt-auto flex pt-3.5">{network && run ? <Button small busy={busy === c.id} className="flex-1" onClick={() => act(c, c.monitoring ? 'stop' : 'start')}>{c.monitoring ? 'Stop monitoring' : 'Start monitoring'}</Button> : <LinkButton small className="flex-1" href={href(`monitoring/live/${c.id}`)}>Open</LinkButton>}</span></div></li>; })}</ul>
        {!!alerts?.items.length && <Section flush className="mt-5" title="Latest violations from cameras" action={<More href={href('violations', { source: 'live,cctv' })}>All {alerts.total}</More>}><div className="grid lg:grid-cols-2">{alerts.items.map(v => <ViolationLine key={v.id} v={v} project={!project} />)}</div></Section>}
      </>}
      {edit && <CameraDialog camera={edit === 'new' ? null : edit} onClose={() => setEdit(null)} />}
    </MonitoringPage>
  );
};

const CameraDialog: React.FC<{ camera: Camera | null; onClose: () => void }> = ({ camera, onClose }) => {
  const { project, withCap, meta } = useSafety();
  const options = withCap('cameras.manage');
  const [f, setF] = useState({ project_id: String(camera?.project_id ?? project?.id ?? options[0]?.id ?? ''), name: camera?.name ?? '', source_type: camera?.source_type ?? 'webcam', location: camera?.location ?? '', work_zone: camera?.work_zone ?? '', description: camera?.description ?? '', stream_url: '', username: '', password: '' });
  const [busy, setBusy] = useState<'' | 'save' | 'test'>('');
  const [error, setError] = useState('');
  const [test, setTest] = useState<{ ok: boolean; error?: string; width?: number; height?: number; snapshot?: string } | null>(null);
  const [confirmRemove, setConfirmRemove] = useState(false);
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<any>) => { setF(v => ({ ...v, [k]: e.target.value })); if (['stream_url', 'username', 'password', 'source_type'].includes(k)) setTest(null); };
  const zones = options.find(p => String(p.id) === f.project_id)?.work_zones ?? [];
  const network = f.source_type !== 'webcam';
  const login = () => ({ stream_url: f.stream_url.trim(), username: f.username || null, password: f.password || null });

  const save = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy('save'); setError('');
    const common = { name: f.name, location: f.location, work_zone: f.work_zone || null, description: f.description };
    try {
      if (camera) await send('patch', `/cameras/${camera.id}`, { ...common, ...(network && f.stream_url ? login() : {}) });
      else await send('post', '/cameras', { ...common, project_id: Number(f.project_id), source_type: f.source_type, ...(network ? login() : {}) });
      invalidate('/cameras', '/projects', '/dashboard'); toast(camera ? 'Camera saved.' : 'Camera added.'); onClose();
    } catch (err) { setError(explain(err)); setBusy(''); }
  };
  const tryIt = async () => {
    setBusy('test'); setTest(null); setError('');
    try { setTest(await send('post', `/cameras/test?project_id=${f.project_id}`, { source_type: f.source_type, ...login() })); } catch (err) { setError(explain(err)); } finally { setBusy(''); }
  };
  return (
    <Dialog title={camera ? `Edit ${camera.name}` : 'Add a camera'} onClose={onClose}>
      <form onSubmit={save} className="space-y-4">
        {!camera && options.length > 1 && <Field label="Project"><select value={f.project_id} onChange={set('project_id')}>{options.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></Field>}
        <Field label="Camera name"><input required maxLength={120} placeholder="Main gate" value={f.name} onChange={set('name')} /></Field>
        {!camera && <Field label="Type" hint={network ? 'The server connects to the camera, so your browser never needs its address or password.' : 'Uses the camera of the laptop, tablet or phone on which you open it.'}><select value={f.source_type} onChange={set('source_type')}><option value="webcam">Laptop, tablet or phone camera</option><option value="rtsp">IP camera or recorder (RTSP)</option><option value="http">IP camera (HTTP MJPEG or HLS)</option></select></Field>}
        {network && <fieldset className="space-y-4 rounded-lg border border-line bg-sunken p-4"><legend className="px-1 font-medium">Connection</legend>
          {camera && <p className="text-[14px] text-soft">Saved address: {camera.stream_host}. Leave the fields empty to keep it. Saved logins are encrypted and cannot be shown.</p>}
          <Field label="Stream address" hint={f.source_type === 'rtsp' ? 'From the camera manual or recorder menu, for example rtsp://203.0.113.10:554/stream1' : 'For example http://203.0.113.10/video.mjpg'}><input required={!camera} value={f.stream_url} onChange={set('stream_url')} autoComplete="off" spellCheck={false} /></Field>
          <div className="grid gap-4 sm:grid-cols-2"><Field label="User name" optional><input value={f.username} onChange={set('username')} autoComplete="off" /></Field><Field label="Password" optional><input type="password" value={f.password} onChange={set('password')} autoComplete="new-password" /></Field></div>
          {meta && !meta.limits.private_cameras && <p className="text-[14px] text-soft">This server runs in the cloud. It can only reach cameras with a public address, not addresses such as 192.168.x.x.</p>}
          <Button small busy={busy === 'test'} disabled={!f.stream_url} onClick={tryIt}>Test connection</Button>
          {test && (test.ok ? <div><Notice tone="ok">Connected. The camera sends {test.width} by {test.height} video.</Notice><img src={test.snapshot} alt="Current camera picture" className="mt-2 w-full rounded-sm" /></div> : <Notice tone="error">{test.error}</Notice>)}</fieldset>}
        <div className="grid gap-4 sm:grid-cols-2"><Field label="Location" optional><input maxLength={200} placeholder="North entrance, pole 2" value={f.location} onChange={set('location')} /></Field>
          <Field label="Work zone" optional><select value={f.work_zone} onChange={set('work_zone')}><option value="">Not specified</option>{zones.map(z => <option key={z}>{z}</option>)}</select></Field></div>
        {error && <Notice tone="error">{error}</Notice>}
        <div className="flex justify-between gap-2">{camera ? <Button kind="quiet" className="!text-critical hover:!bg-critical-tint" onClick={() => setConfirmRemove(true)}>Remove camera</Button> : <span />}<span className="flex gap-2"><Button onClick={onClose}>Cancel</Button><Button type="submit" kind="primary" busy={busy === 'save'}>{camera ? 'Save' : 'Add camera'}</Button></span></div>
      </form>
      {confirmRemove && camera && <Confirm danger title={`Remove ${camera.name}?`} action="Remove camera" onClose={() => setConfirmRemove(false)} onConfirm={async () => { try { await send('delete', `/cameras/${camera.id}`); } catch (e) { throw new Error(explain(e)); } invalidate('/cameras', '/projects', '/dashboard'); toast('Camera removed.'); onClose(); }}>Its login is erased and monitoring stops. Violations it recorded stay on file.</Confirm>}
    </Dialog>
  );
};
