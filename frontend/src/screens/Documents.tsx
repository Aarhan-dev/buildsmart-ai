import { useState } from 'react';
import { useSafety } from '../app/SafetyContext';
import { useBuilderData } from '../context/BuilderDataContext';
import { explain, invalidate, send, useApi } from '../lib/data';
import { day, media } from '../lib/format';
import { Button, Dialog, Empty, Field, Loading, Notice, Page } from '../ui/kit';

interface Doc { id: number; title: string; category: string; file_url: string; file_type: string; file_size: string; uploaded_by: string; created_at: string }
const CATEGORY: Record<string, string> = { plans: 'Plans and drawings', permits: 'Permits', certificates: 'Certificates', inspection_reports: 'Inspection reports', site_reports: 'Site reports', photos: 'Photos', contracts: 'Contracts', invoices: 'Invoices', bills: 'Bills' };
const COMMERCIAL = ['contracts', 'invoices', 'bills'];
const COMMERCIAL_ROLES = ['owner', 'admin', 'project_manager', 'builder'];
const UPLOAD_ROLES = [...COMMERCIAL_ROLES, 'site_engineer', 'safety_officer', 'inspector'];

export default function DocumentsScreen() {
  const { project, projects, selectProject } = useSafety();
  const { currentUser } = useBuilderData();
  const [category, setCategory] = useState('');
  const [search, setSearch] = useState('');
  const [adding, setAdding] = useState(false);
  const [removing, setRemoving] = useState<Doc | null>(null);
  const [problem, setProblem] = useState('');
  const { data, error, loading, reload } = useApi<Doc[]>(project ? `/site-data/documents?project_id=${project.id}` : null);
  if (!project) return <Page title="Documents" lead="Documents are kept per project."><div className="flex flex-wrap gap-2">{projects.map(p => <Button key={p.id} onClick={() => selectProject(p.id)}>{p.name}</Button>)}</div></Page>;
  const visible = Object.entries(CATEGORY).filter(([k]) => COMMERCIAL_ROLES.includes(project.role) || !COMMERCIAL.includes(k));
  const shown = (data ?? []).filter(d => (!category || d.category === category) && `${d.title} ${d.uploaded_by}`.toLowerCase().includes(search.toLowerCase()));
  const remove = async () => { setProblem(''); try { await send('delete', `/site-data/documents/${removing!.id}`); invalidate('/site-data/documents'); setRemoving(null); } catch (e) { setProblem(explain(e)); setRemoving(null); } };
  const manager = project.capabilities.includes('project.edit');
  return (
    <Page wide title="Documents" lead={project.name} actions={UPLOAD_ROLES.includes(project.role) && <Button kind="primary" onClick={() => setAdding(true)}>Upload a document</Button>}>
      {(error || problem) && <Notice tone="error" onRetry={error ? reload : undefined} className="mb-4">{error || problem}</Notice>}
      {removing && <Notice tone="warn" className="mb-4">Delete {removing.title} for good? This cannot be undone. <button type="button" className="font-semibold underline" onClick={remove}>Delete it</button> or <button type="button" className="font-semibold underline" onClick={() => setRemoving(null)}>keep it</button></Notice>}
      <div className="panel">
        <div className="flex flex-wrap gap-2 border-b border-line p-3"><input type="search" aria-label="Search documents" placeholder="Search by title or person" value={search} onChange={e => setSearch(e.target.value)} className="field w-full sm:w-64" /><select aria-label="Category" value={category} onChange={e => setCategory(e.target.value)} className="field w-auto"><option value="">All categories</option>{visible.map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></div>
        {loading ? <div className="px-5"><Loading /></div> : shown.length ? <ul>{shown.map(d => (
          <li key={d.id} className="flex flex-wrap items-center justify-between gap-x-5 gap-y-2 border-t border-line px-4 py-3 first:border-t-0 sm:px-5"><div className="min-w-0 flex-1 basis-56"><a href={media(d.file_url)} target="_blank" rel="noreferrer" className="break-words font-semibold text-accent hover:underline">{d.title}</a><p className="text-[14px] text-soft">{CATEGORY[d.category] ?? d.category}, {d.file_type} {d.file_size}</p></div><p className="text-[14px] text-soft sm:w-48">{d.uploaded_by}<span className="block">{day(d.created_at)}</span></p>{(manager || d.uploaded_by === currentUser?.full_name) && <Button kind="quiet" small aria-label={`Delete ${d.title}`} onClick={() => setRemoving(d)}>Delete</Button>}</li>))}</ul>
          : !error && <Empty title={data?.length ? 'No document matches' : 'No documents yet'}>{data?.length ? 'Try another category or search.' : 'Keep plans, permits and certificates here. Only members of this project can open them.'}</Empty>}
      </div>
      {adding && <Upload pid={project.id} categories={visible} onClose={() => setAdding(false)} />}
    </Page>);
}

const Upload: React.FC<{ pid: number; categories: [string, string][]; onClose: () => void }> = ({ pid, categories, onClose }) => {
  const { meta } = useSafety();
  const [file, setFile] = useState<File | null>(null); const [title, setTitle] = useState(''); const [category, setCategory] = useState('plans');
  const [pct, setPct] = useState<number | null>(null); const [error, setError] = useState('');
  const save = async (e: React.FormEvent) => {
    e.preventDefault(); if (!file) return; setPct(0); setError('');
    const b = new FormData(); b.append('file', file); b.append('project_id', String(pid)); b.append('title', title); b.append('category', category);
    try { await send('post', '/site-data/documents/upload', b, { timeout: 0, onUploadProgress: (p: any) => setPct(p.total ? p.loaded / p.total : 0) }); invalidate('/site-data/documents'); onClose(); } catch (err) { setError(explain(err)); setPct(null); }
  };
  return <Dialog title="Upload a document" onClose={onClose}><form onSubmit={save} className="space-y-4">
    <Field label="File" hint={`PDF, Office, image, CAD or ZIP, up to ${meta?.limits.document_mb ?? 25} MB.`}><input type="file" required accept=".pdf,.doc,.docx,.xls,.xlsx,.csv,.ppt,.pptx,.txt,.png,.jpg,.jpeg,.webp,.dwg,.dxf,.zip" onChange={e => { const f = e.target.files?.[0] ?? null; setFile(f); if (f && !title) setTitle(f.name.replace(/\.[^.]+$/, '')); }} /></Field>
    <Field label="Title"><input required maxLength={255} value={title} onChange={e => setTitle(e.target.value)} /></Field><Field label="Category"><select value={category} onChange={e => setCategory(e.target.value)}>{categories.map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></Field>
    {pct !== null && <progress value={pct} max={1} className="h-2 w-full accent-accent" aria-label="Upload progress" />}{error && <Notice tone="error">{error}</Notice>}
    <div className="flex justify-end gap-2"><Button onClick={onClose}>Cancel</Button><Button type="submit" kind="primary" busy={pct !== null}>Upload</Button></div></form></Dialog>;
};
