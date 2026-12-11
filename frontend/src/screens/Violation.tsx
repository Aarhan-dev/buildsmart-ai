import { useState } from 'react';
import { useSafety } from '../app/SafetyContext';
import { explain, invalidate, send, useApi } from '../lib/data';
import { clock, day, dayTime, media } from '../lib/format';
import { href } from '../lib/router';
import type { Member, Severity, ViolationDetail } from '../lib/types';
import { Evidence } from '../ui/evidence';
import { Button, cx, Dialog, Field, Loading, Notice, Page, Section, SEVERITY_LABEL, SeverityTag, StatusTag } from '../ui/kit';
import { SOURCE } from './Violations';

const ACTIONS: Record<string, { label: string; title: string; note: string; need?: boolean; kind?: 'primary' | 'plain' | 'danger'; help?: string }> = {
  confirm: { label: 'Confirm violation', title: 'Confirm this violation', note: 'Note', kind: 'primary' },
  inspect: { label: 'Ask for a site check', title: 'Ask for a check on site', note: 'What should they look at?', help: 'People who carry out inspections on this project will be notified.' },
  reject: { label: 'False positive', title: 'Mark as a false positive', note: 'Why is this not a violation?', need: true, help: 'It leaves the open list. The record and image are kept, and your verdict can be used to improve the model.' },
  assign: { label: 'Assign corrective action', title: 'Assign a corrective action', note: 'Note', kind: 'primary' },
  resolve: { label: 'Mark as resolved', title: 'What was done?', note: 'Describe the fix', need: true, kind: 'primary', help: 'Someone who can verify it will be asked to check the result.' },
  close: { label: 'Verify and close', title: 'Verify and close', note: 'Note', kind: 'primary', help: 'You confirm that the hazard is gone.' },
  return: { label: 'Send back', title: 'Send back for more work', note: 'What is still missing?', need: true },
  reopen: { label: 'Reopen', title: 'Reopen this violation', note: 'Why?', need: true },
};
const HISTORY: Record<string, string> = { detected: 'Detected', reported: 'Reported', confirm: 'Confirmed', reject: 'Marked as false positive', inspect: 'Site check requested', assign: 'Assigned', resolve: 'Marked as resolved', close: 'Verified and closed', return: 'Sent back', reopen: 'Reopened', comment: 'Comment', escalate: 'Escalated', overdue: 'Due date passed', severity: 'Severity changed', evidence_deleted: 'Image removed' };

export default function ViolationScreen({ id }: { id: number }) {
  const { data: v, error, status, reload } = useApi<ViolationDetail>(`/violations/${id}`);
  const [action, setAction] = useState<string | null>(null);
  const back = { href: href('violations'), label: 'Violations' };
  if (!v) return <Page title={error ? 'Violation unavailable' : 'Violation'} back={back}>{error ? <Notice tone="error" onRetry={status === 404 ? undefined : reload}>{error}</Notice> : <Loading />}</Page>;

  const facts: [string, React.ReactNode][] = [
    ['Project', v.project_name], ['Work zone', v.work_zone || 'Not specified'], ['Source', `${SOURCE[v.source]}${v.camera_name ? `: ${v.camera_name}` : ''}`],
    ...(v.job_id ? [['File', <a href={href(`monitoring/${v.source === 'video' ? 'videos' : 'photos'}/${v.job_id}`)} className="text-accent underline">{v.upload_name}</a>] as [string, React.ReactNode]] : []),
    ...(v.video_offset_s !== null ? [['Time in video', clock(v.video_offset_s)] as [string, React.ReactNode]] : []),
    ['First seen', dayTime(v.first_seen_at)], ...(dayTime(v.last_seen_at) !== dayTime(v.first_seen_at) && ['live', 'cctv'].includes(v.source) ? [['Last seen', dayTime(v.last_seen_at)] as [string, React.ReactNode]] : []),
    ...(v.reporter ? [['Reported by', v.reporter] as [string, React.ReactNode]] : []), ...(v.reviewer ? [['Reviewed by', `${v.reviewer}, ${dayTime(v.reviewed_at)}`] as [string, React.ReactNode]] : []), ...(v.verifier ? [['Verified by', `${v.verifier}, ${dayTime(v.closed_at)}`] as [string, React.ReactNode]] : []),
  ];
  return (
    <Page title={v.label} back={back} lead={<span className="flex flex-wrap items-center gap-x-3 gap-y-1">#{v.id}<SeverityTag value={v.severity} /><StatusTag value={v.status} overdue={v.overdue} />{v.escalated && <strong className="font-semibold text-critical">Escalated</strong>}</span>}
      actions={<>{v.can_escalate && <Button onClick={() => setAction('escalate')}>Escalate</Button>}{[...v.actions].sort((a, b) => Number(ACTIONS[a].kind === 'primary') - Number(ACTIONS[b].kind === 'primary')).map(a => <Button key={a} kind={ACTIONS[a].kind === 'primary' && a !== (v.status === 'confirmed' && v.actions.includes('assign') ? 'assign' : v.actions.find(x => ACTIONS[x].kind === 'primary' && !(x === 'assign' && v.status === 'assigned'))) ? 'plain' : ACTIONS[a].kind ?? 'plain'} onClick={() => setAction(a)}>{a === 'assign' && v.status === 'assigned' ? 'Change assignment' : ACTIONS[a].label}</Button>)}</>}>
      <div className="grid gap-4 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
        <div className="min-w-0 space-y-4">
          {(v.evidence_url || v.evidence_purged_at) && <figure className="panel overflow-hidden"><Evidence src={v.evidence_url} boxes={v.boxes} severity={v.severity} label={v.label} />
            <figcaption className="px-5 py-3 text-[14px] text-soft">{v.evidence_purged_at ? `The image was deleted on ${day(v.evidence_purged_at)} under the project's retention setting.` : v.confidence !== null
              ? <>Flagged by the detection model with {Math.round(v.confidence * 100)}% confidence{v.verified_frames && v.verified_frames > 1 ? `, after ${v.verified_frames} frames agreed` : ', from a single photo'}. The model can be wrong: look at the image before you decide.</> : 'Photo attached to the report.'}</figcaption></figure>}
          {v.description && <Section title="Description"><p className="whitespace-pre-line">{v.description}</p></Section>}
          <History v={v} />
        </div>
        <div className="min-w-0 space-y-4">
          <Section title="Corrective action">
            {v.corrective_action ? <dl className="space-y-3"><div><dt className="text-[14px] text-soft">What to do</dt><dd className="whitespace-pre-line">{v.corrective_action}</dd></div><div className="grid grid-cols-2 gap-3"><div><dt className="text-[14px] text-soft">Responsible</dt><dd className="font-semibold">{v.assignee ?? 'Nobody'}</dd></div><div><dt className="text-[14px] text-soft">Due</dt><dd className={cx('font-semibold', v.overdue && 'text-critical')}>{day(v.due_date)}</dd></div></div>
              {v.resolution_notes && <div><dt className="text-[14px] text-soft">Resolution by {v.resolver}, {dayTime(v.resolved_at)}</dt><dd className="whitespace-pre-line">{v.resolution_notes}</dd></div>}</dl>
              : v.resolution_notes ? <p>{v.resolution_notes}<span className="block text-[14px] text-soft">{v.resolver}, {dayTime(v.resolved_at)}</span></p> : <p className="text-soft">{v.status === 'needs_review' || v.status === 'needs_inspection' ? 'Confirm the violation first, then assign the fix.' : v.status === 'false_positive' ? 'None needed.' : 'Nobody is responsible yet.'}</p>}
          </Section>
          <Section title="Details"><dl className="grid grid-cols-[112px_minmax(0,1fr)] gap-x-3 gap-y-2">{facts.map(([k, val]) => <FactRow key={k} k={k} v={val} />)}</dl></Section>
        </div>
      </div>
      {action && <ActionDialog v={v} action={action} onClose={() => setAction(null)} />}
    </Page>
  );
}
const FactRow = ({ k, v }: { k: string; v: React.ReactNode }) => <><dt className="text-soft">{k}</dt><dd className="min-w-0 break-words">{v}</dd></>;

const refresh = () => invalidate('/violations', '/dashboard', '/projects', '/reports', '/notifications', '/uploads');

const ActionDialog: React.FC<{ v: ViolationDetail; action: string; onClose: () => void }> = ({ v, action, onClose }) => {
  const { meta } = useSafety();
  const escalate = action === 'escalate';
  const spec = escalate ? { label: 'Escalate', title: 'Escalate to project management', note: 'Why does this need attention now?', need: true, help: 'The owner, administrators and project managers will be notified.', kind: 'danger' as const } : ACTIONS[action];
  const assign = action === 'assign';
  const { data: team } = useApi<{ members: Member[] }>(assign ? `/projects/${v.project_id}/members` : null);
  const [f, setF] = useState({ note: '', severity: v.severity as string, assigned_to: String(v.assigned_to ?? ''), corrective_action: v.corrective_action ?? '', due_date: v.due_date?.slice(0, 10) ?? '' });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<any>) => setF(x => ({ ...x, [k]: e.target.value }));
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError('');
    try {
      if (escalate) await send('post', `/violations/${v.id}/escalate`, { note: f.note });
      else await send('post', `/violations/${v.id}/actions`, { action, note: f.note, ...(action === 'confirm' || assign ? { severity: f.severity } : {}), ...(assign ? { assigned_to: Number(f.assigned_to), corrective_action: f.corrective_action, due_date: f.due_date ? new Date(`${f.due_date}T23:59:59`).toISOString() : null } : {}) });
      refresh(); onClose();
    } catch (err: any) { setError(explain(err)); setBusy(false); if (err?.response?.status === 409) invalidate('/violations'); }
  };
  return (
    <Dialog title={spec.title} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        {spec.help && <p className="text-soft">{spec.help}</p>}
        {assign && <>
          <Field label="Responsible person"><select required value={f.assigned_to} onChange={set('assigned_to')}><option value="">{team ? 'Choose a person' : 'Loading the team'}</option>{team?.members.filter(m => m.capabilities?.includes('violations.resolve')).map(m => <option key={m.user_id} value={m.user_id}>{m.name} ({meta?.roles.find(r => r.id === m.role)?.label ?? m.role_label})</option>)}</select></Field>
          <Field label="Corrective action"><textarea required rows={3} value={f.corrective_action} onChange={set('corrective_action')} /></Field>
          <Field label="Due date" optional><input type="date" min={new Date().toLocaleDateString('sv')} value={f.due_date} onChange={set('due_date')} /></Field></>}
        {(action === 'confirm' || assign) && <Field label="Severity"><select value={f.severity} onChange={set('severity')}>{(['critical', 'high', 'medium', 'low'] as Severity[]).map(s => <option key={s} value={s}>{SEVERITY_LABEL[s]}</option>)}</select></Field>}
        <Field label={spec.note} optional={!spec.need}><textarea required={spec.need} rows={3} value={f.note} onChange={set('note')} /></Field>
        {error && <Notice tone="error">{error}</Notice>}
        <div className="flex justify-end gap-2"><Button onClick={onClose}>Cancel</Button><Button type="submit" kind={spec.kind === 'danger' ? 'danger' : 'primary'} busy={busy}>{spec.label}</Button></div>
      </form>
    </Dialog>
  );
};

const History: React.FC<{ v: ViolationDetail }> = ({ v }) => {
  const [note, setNote] = useState('');
  const [photo, setPhoto] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError('');
    const body = new FormData(); body.append('note', note); if (photo) body.append('photo', photo);
    try { await send('post', `/violations/${v.id}/comments`, body); setNote(''); setPhoto(null); refresh(); } catch (err) { setError(explain(err)); } finally { setBusy(false); }
  };
  return (
    <Section title="History">
      <ol className="space-y-4 border-l-2 border-line pl-4">
        {v.events.map(e => (
          <li key={e.id} className="relative"><span aria-hidden="true" className="absolute -left-[22px] top-[7px] h-2.5 w-2.5 rounded-full border-2 border-panel bg-line-strong" />
            <p><strong className="font-semibold">{HISTORY[e.action] ?? e.action}</strong> <span className="text-[14px] text-soft">{e.actor}, {dayTime(e.at)}</span></p>
            {e.note && <p className="whitespace-pre-line">{e.note}</p>}
            {e.attachment_url && <a href={media(e.attachment_url)} target="_blank" rel="noreferrer"><img src={media(e.attachment_url)} alt={`Attached by ${e.actor}`} loading="lazy" className="mt-1.5 max-h-52 rounded-sm border border-line" /></a>}
          </li>))}
      </ol>
      {v.can_comment && <form onSubmit={submit} className="mt-5 space-y-2.5 border-t border-line pt-4"><Field label="Add a comment"><textarea rows={2} value={note} onChange={e => setNote(e.target.value)} /></Field>
        {error && <Notice tone="error">{error}</Notice>}
        <div className="flex flex-wrap items-center justify-between gap-2"><label className="cursor-pointer font-medium text-accent hover:underline focus-within:underline"><input type="file" accept="image/jpeg,image/png,image/webp" className="sr-only" onChange={e => setPhoto(e.target.files?.[0] ?? null)} />{photo ? photo.name : 'Attach a photo'}</label><Button type="submit" small busy={busy} disabled={!note.trim() && !photo}>Post comment</Button></div></form>}
    </Section>
  );
};
