import { useState } from 'react';
import { useSafety } from '../app/SafetyContext';
import { explain, invalidate, send, useApi } from '../lib/data';
import { ago, plural } from '../lib/format';
import { href } from '../lib/router';
import type { Camera } from '../lib/types';
import { Button, cx, Dialog, Empty, Field, LinkButton, Loading, Notice, Page } from '../ui/kit';

export const TYPE: Record<Camera['source_type'], string> = { webcam: 'This device', rtsp: 'RTSP camera', http: 'HTTP camera' };

export const CameraStatus: React.FC<{ c: Camera }> = ({ c }) => {
  const [dot, text] = c.live ? ['bg-critical', 'Live'] : c.status === 'online' ? ['bg-ok', 'Connected, not monitoring'] : c.status === 'untested' ? ['bg-line-strong', 'Never connected']
    : c.source_type === 'webcam' ? ['bg-line-strong', 'Not in use'] : c.status === 'error' ? ['bg-critical', 'Connection failed'] : ['bg-critical', 'Offline'];
  return <span className="inline-flex items-center gap-1.5 font-medium"><span aria-hidden="true" className={cx('h-2.5 w-2.5 rounded-full', dot)} />{text}</span>;
};

export default function CamerasScreen() {
  const { project, projects, can, withCap } = useSafety();
  const { data, error, loading, reload } = useApi<Camera[]>(`/cameras${project ? `?project_id=${project.id}` : ''}`);
  const [edit, setEdit] = useState<Camera | 'new' | null>(null);
  const [busy, setBusy] = useState<number | null>(null);
  const [message, setMessage] = useState<{ tone: 'error' | 'ok'; text: string } | null>(null);
  const manage = withCap('cameras.manage').length > 0;

  const act = async (c: Camera, what: 'test' | 'start' | 'stop') => {
    setBusy(c.id); setMessage(null);
    try {
      if (what === 'test') { const r = await send('post', `/cameras/${c.id}/test`); setMessage(r.ok ? { tone: 'ok', text: `${c.name} is connected and sends ${r.width} by ${r.height} video.` } : { tone: 'error', text: `${c.name}: ${r.error}` }); }
      else await send('post', `/cameras/${c.id}/monitoring?enabled=${what === 'start'}`);
      invalidate('/cameras', '/dashboard');
    } catch (e) { setMessage({ tone: 'error', text: explain(e) }); } finally { setBusy(null); }
  };
  return (
    <Page wide title="Cameras" lead="Open a camera to watch it with live detection. Findings go to the violations list for review."
      actions={<>{can('monitoring.run', project?.id) && <LinkButton href={href('media')}>Analyse a photo or video</LinkButton>}{manage && <Button kind="primary" onClick={() => setEdit('new')}>Add a camera</Button>}</>}>
      {message && <Notice tone={message.tone} className="mb-4">{message.text}</Notice>}
      {error && <Notice tone="error" onRetry={reload}>{error}</Notice>}
      {loading ? <Loading /> : data && !data.length ? <div className="panel"><Empty title="No cameras yet" action={manage && <Button kind="primary" onClick={() => setEdit('new')}>Add a camera</Button>}>Use the camera of a laptop or phone on site, or connect an IP camera over RTSP or HTTP.</Empty></div> : data && (
        <ul className="panel">
          {data.map(c => {
            const mine = projects.find(p => p.id === c.project_id);
            const admin = mine?.capabilities.includes('cameras.manage'); const run = mine?.capabilities.includes('monitoring.run');
            return (
              <li key={c.id} className="grid gap-x-6 gap-y-2 border-t border-line px-4 py-4 first:border-t-0 sm:px-5 lg:grid-cols-[minmax(0,1fr)_260px_auto] lg:items-center">
                <div className="min-w-0"><a href={href(`cameras/${c.id}`)} className="text-[17px] font-semibold text-accent hover:underline">{c.name}</a>
                  <p className="text-[14px] text-soft">{[!project && mine?.name, c.location || c.work_zone, TYPE[c.source_type] + (c.stream_host ? ` at ${c.stream_host}` : ''), c.zones.length > 0 && plural(c.zones.length, 'restricted zone')].filter(Boolean).join(', ')}</p></div>
                <div className="text-[14.5px]"><CameraStatus c={c} /><span className="block text-[14px] text-soft">{c.last_seen_at ? `Last picture ${ago(c.last_seen_at)}` : 'No picture received yet'}{c.detections_7d ? `, ${plural(c.detections_7d, 'finding')} this week` : ''}</span>{c.status_detail && <span className="block text-[14px] text-critical">{c.status_detail}</span>}</div>
                <div className="flex flex-wrap gap-2 lg:justify-end">
                  {c.source_type !== 'webcam' && admin && <Button small busy={busy === c.id} onClick={() => act(c, 'test')}>Test</Button>}
                  {c.source_type !== 'webcam' && run && <Button small disabled={busy === c.id} onClick={() => act(c, c.monitoring ? 'stop' : 'start')}>{c.monitoring ? 'Stop monitoring' : 'Start monitoring'}</Button>}
                  {admin && <Button small onClick={() => setEdit(c)}>Edit</Button>}
                  <LinkButton small kind="primary" href={href(`cameras/${c.id}`)}>Open</LinkButton>
                </div>
              </li>);
          })}
        </ul>)}
      {edit && <CameraDialog camera={edit === 'new' ? null : edit} onClose={() => setEdit(null)} />}
    </Page>
  );
}

const CameraDialog: React.FC<{ camera: Camera | null; onClose: () => void }> = ({ camera, onClose }) => {
  const { project, withCap, meta } = useSafety();
  const options = withCap('cameras.manage');
  const [f, setF] = useState({ project_id: String(camera?.project_id ?? project?.id ?? options[0]?.id ?? ''), name: camera?.name ?? '', source_type: camera?.source_type ?? 'webcam', location: camera?.location ?? '', work_zone: camera?.work_zone ?? '', description: camera?.description ?? '', stream_url: '', username: '', password: '' });
  const [busy, setBusy] = useState<'' | 'save' | 'test' | 'remove'>('');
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
      invalidate('/cameras', '/projects', '/dashboard'); onClose();
    } catch (err) { setError(explain(err)); setBusy(''); }
  };
  const tryIt = async () => {
    setBusy('test'); setTest(null); setError('');
    try { setTest(await send('post', `/cameras/test?project_id=${f.project_id}`, { source_type: f.source_type, ...login() })); } catch (err) { setError(explain(err)); } finally { setBusy(''); }
  };
  const remove = async () => {
    setBusy('remove');
    try { await send('delete', `/cameras/${camera!.id}`); invalidate('/cameras', '/projects', '/dashboard'); onClose(); } catch (err) { setError(explain(err)); setBusy(''); }
  };
  return (
    <Dialog title={camera ? `Edit ${camera.name}` : 'Add a camera'} onClose={onClose}>
      <form onSubmit={save} className="space-y-4">
        {!camera && options.length > 1 && <Field label="Project"><select value={f.project_id} onChange={set('project_id')}>{options.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></Field>}
        <Field label="Camera name"><input required maxLength={120} placeholder="Main gate" value={f.name} onChange={set('name')} /></Field>
        {!camera && <Field label="Type" hint={network ? 'The server connects to the camera, so your browser never needs its address or password.' : 'Uses the camera of the laptop, tablet or phone on which you open it.'}><select value={f.source_type} onChange={set('source_type')}><option value="webcam">Laptop, tablet or phone camera</option><option value="rtsp">IP camera or recorder (RTSP)</option><option value="http">IP camera (HTTP MJPEG or HLS)</option></select></Field>}
        {network && <fieldset className="space-y-4 rounded border border-line bg-sunken p-4"><legend className="px-1 font-medium">Connection</legend>
          {camera && <p className="text-[14px] text-soft">Saved address: {camera.stream_host}. Leave the fields empty to keep it. Saved logins are encrypted and cannot be shown.</p>}
          <Field label="Stream address" hint={f.source_type === 'rtsp' ? 'From the camera manual or recorder menu, for example rtsp://203.0.113.10:554/stream1' : 'For example http://203.0.113.10/video.mjpg'}><input required={!camera} value={f.stream_url} onChange={set('stream_url')} autoComplete="off" spellCheck={false} /></Field>
          <div className="grid gap-4 sm:grid-cols-2"><Field label="User name" optional><input value={f.username} onChange={set('username')} autoComplete="off" /></Field><Field label="Password" optional><input type="password" value={f.password} onChange={set('password')} autoComplete="new-password" /></Field></div>
          {meta && !meta.limits.private_cameras && <p className="text-[14px] text-soft">This server runs in the cloud. It can only reach cameras with a public address, not addresses such as 192.168.x.x.</p>}
          <Button small busy={busy === 'test'} disabled={!f.stream_url} onClick={tryIt}>Test connection</Button>
          {test && (test.ok ? <div><Notice tone="ok">Connected. The camera sends {test.width} by {test.height} video.</Notice><img src={test.snapshot} alt="Current camera picture" className="mt-2 w-full rounded-sm" /></div> : <Notice tone="error">{test.error}</Notice>)}</fieldset>}
        <div className="grid gap-4 sm:grid-cols-2"><Field label="Location" optional><input maxLength={200} placeholder="North entrance, pole 2" value={f.location} onChange={set('location')} /></Field>
          <Field label="Work zone" optional><select value={f.work_zone} onChange={set('work_zone')}><option value="">Not specified</option>{zones.map(z => <option key={z}>{z}</option>)}</select></Field></div>
        {error && <Notice tone="error">{error}</Notice>}
        {confirmRemove && <Notice tone="warn">Remove this camera? Its login is erased. Violations it recorded stay on file. <button type="button" onClick={remove} className="font-semibold underline">Yes, remove it</button></Notice>}
        <div className="flex justify-between gap-2">{camera ? <Button kind="quiet" className="text-critical" busy={busy === 'remove'} onClick={() => setConfirmRemove(true)}>Remove camera</Button> : <span />}<span className="flex gap-2"><Button onClick={onClose}>Cancel</Button><Button type="submit" kind="primary" busy={busy === 'save'}>{camera ? 'Save' : 'Add camera'}</Button></span></div>
      </form>
    </Dialog>
  );
};
