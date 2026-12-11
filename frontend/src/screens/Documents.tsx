import React, { useState } from 'react';
import { FileImage, FileSpreadsheet, FileText, FolderArchive, MoreHorizontal, Ruler, Search, Trash2, Upload as UploadIcon, Users } from 'lucide-react';
import { useOrg } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { explain, invalidate, send, useApi } from '../lib/data';
import { day, media } from '../lib/format';
import { navigate, useRoute } from '../lib/router';
import { Button, Confirm, cx, Dialog, Empty, Field, Loading, Menu, menuItem, Notice, Page, Tag, toast } from '../ui/kit';
import { ProjectPicker } from './ProjectPicker';

interface Doc { id: number; title: string; category: string; file_url: string; file_type: string; file_size: string; uploaded_by: string; created_at: string; shared: boolean; shared_with_contractors: boolean; can_delete: boolean; can_share: boolean }
const CATEGORY: Record<string, string> = { plans: 'Plans and drawings', permits: 'Permits', certificates: 'Certificates', inspection_reports: 'Inspection reports', site_reports: 'Site reports', photos: 'Photos', contracts: 'Contracts', invoices: 'Invoices', bills: 'Bills' };
const COMMERCIAL = ['contracts', 'invoices', 'bills'];
const icon = (t: string): [React.ElementType, string] => /PNG|JPE?G|WEBP/.test(t) ? [FileImage, 'bg-[#f3ecf8] text-[#8b3a9e]'] : /XLS|CSV/.test(t) ? [FileSpreadsheet, 'bg-ok-tint text-ok'] : /DWG|DXF/.test(t) ? [Ruler, 'bg-tint text-accent'] : t === 'ZIP' ? [FolderArchive, 'bg-medium-tint text-medium'] : [FileText, t === 'PDF' ? 'bg-critical-tint text-critical' : 'bg-low-tint text-soft'];

export default function DocumentsScreen() {
  const { project } = useSafety(); const { org } = useOrg(); const { query } = useRoute(); const category = query.get('category') ?? '';
  const [search, setSearch] = useState(''); const [removing, setRemoving] = useState<Doc | null>(null);
  const { data, error, loading, reload } = useApi<Doc[]>(project ? `/site-data/documents?project_id=${project.id}` : null);
  const adding = query.get('new') === 'documents';
  if (!project) return <Page title="Documents"><ProjectPicker text="Documents are kept per project." /></Page>;
  const can = (c: string) => project.capabilities.includes(c);
  const visible = Object.entries(CATEGORY).filter(([k]) => can('documents.commercial') || !COMMERCIAL.includes(k) || data?.some(d => d.category === k));
  const shown = (data ?? []).filter(d => (!category || d.category === category) && `${d.title} ${d.uploaded_by}`.toLowerCase().includes(search.toLowerCase()));
  const go = (q: object) => navigate('documents', { category: category || null, ...q }, true);
  const share = async (d: Doc, body: object, text: string) => { try { await send('patch', `/site-data/documents/${d.id}`, body); invalidate('/site-data/documents'); toast(text); } catch (e) { toast(explain(e), 'error'); } };
  return (
    <Page title="Documents" lead={project.name} actions={can('documents.upload') && <Button kind="primary" onClick={() => go({ new: 'documents' })}><UploadIcon size={16} aria-hidden="true" />Upload</Button>}>
      {error && <Notice tone="error" onRetry={reload} className="mb-4">{error}</Notice>}
      <div className="grid gap-4 lg:grid-cols-[230px_minmax(0,1fr)]">
        <nav aria-label="Categories" className="scroll-thin -mx-4 flex gap-1 overflow-x-auto px-4 lg:mx-0 lg:block lg:space-y-0.5 lg:px-0">{[['', 'All documents'], ...visible].map(([k, t]) => { const n = (data ?? []).filter(d => !k || d.category === k).length; return <button key={k} type="button" aria-pressed={category === k} onClick={() => go({ category: k || null })} className={cx('flex shrink-0 items-center justify-between gap-3 rounded-md px-3 py-2 text-left lg:w-full', category === k ? 'bg-panel font-semibold shadow-card ring-1 ring-line' : 'text-soft hover:bg-low-tint')}>{t}{n > 0 && <span className="tabular text-[13.5px] font-normal text-soft">{n}</span>}</button>; })}</nav>
        <div className="panel min-w-0 self-start">
          <div className="border-b border-line p-3"><div className="relative sm:w-72"><Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-soft" aria-hidden="true" /><input type="search" aria-label="Find a document" placeholder="Title or person" value={search} onChange={e => setSearch(e.target.value)} className="field !min-h-[36px] !py-1.5 !pl-9" /></div></div>
          {loading ? <div className="px-5"><Loading /></div> : shown.length ? <ul>{shown.map(d => { const [Icon, look] = icon(d.file_type); return (
            <li key={d.id} className="flex items-center gap-3.5 border-t border-line px-4 py-3 first:border-t-0 hover:bg-[#f7f9ff]"><span className={cx('grid h-10 w-10 shrink-0 place-items-center rounded-lg', look)}><Icon size={20} strokeWidth={1.8} aria-hidden="true" /></span>
              <div className="min-w-0 flex-1"><a href={media(d.file_url)} target="_blank" rel="noreferrer" className="block truncate font-semibold hover:text-accent hover:underline">{d.title}</a><p className="truncate text-[13.5px] text-soft">{[!category && CATEGORY[d.category], `${d.file_type} ${d.file_size}`].filter(Boolean).join(', ')}</p></div>
              <span className="hidden flex-wrap justify-end gap-1 md:flex">{d.can_share && d.shared && <Tag tone="accent">Client</Tag>}{d.can_share && d.shared_with_contractors && <Tag tone="accent">Contractors</Tag>}</span>
              <p className="hidden w-40 text-[13.5px] text-soft sm:block">{d.uploaded_by}<span className="block">{day(d.created_at)}</span></p>
              {(d.can_delete || d.can_share) ? <Menu label={`Actions for ${d.title}`} className="iconbtn" trigger={<MoreHorizontal size={18} aria-hidden="true" />} width="w-64">{close => <>
                {d.can_share && <><button type="button" className={menuItem} onClick={() => { close(); void share(d, { shared: !d.shared }, d.shared ? 'No longer shared with the client.' : 'The client can open this document.'); }}><Users size={16} className="text-soft" aria-hidden="true" />{d.shared ? 'Stop sharing with the client' : 'Share with the client'}</button><button type="button" className={menuItem} onClick={() => { close(); void share(d, { shared_with_contractors: !d.shared_with_contractors }, d.shared_with_contractors ? 'No longer shared with contractors.' : 'Contractors can open this document.'); }}><Users size={16} className="text-soft" aria-hidden="true" />{d.shared_with_contractors ? 'Stop sharing with contractors' : 'Share with contractors'}</button></>}
                {d.can_delete && <button type="button" className={cx(menuItem, 'text-critical')} onClick={() => { close(); setRemoving(d); }}><Trash2 size={16} aria-hidden="true" />Delete</button>}</>}</Menu> : <span className="w-[34px]" />}</li>); })}</ul>
            : !error && <Empty icon={FileText} title={data?.length ? 'No document matches' : 'No documents yet'} action={!data?.length && can('documents.upload') && <Button kind="primary" onClick={() => go({ new: 'documents' })}>Upload a document</Button>}>{data?.length ? 'Try another category or word.' : org?.role === 'customer' || org?.role === 'contractor' ? 'Documents the project team shares with you appear here.' : 'Keep drawings, permits and certificates here. Only people on this project can open them.'}</Empty>}
        </div></div>
      {adding && can('documents.upload') && <Upload pid={project.id} start={category} categories={visible.filter(([k]) => can('documents.commercial') || !COMMERCIAL.includes(k))} onClose={() => go({})} />}
      {removing && <Confirm danger title={`Delete ${removing.title}?`} action="Delete for good" onClose={() => setRemoving(null)} onConfirm={async () => { try { await send('delete', `/site-data/documents/${removing.id}`); } catch (e) { throw new Error(explain(e)); } invalidate('/site-data/documents'); toast('Document deleted.'); }}>The file is removed for everyone. This cannot be undone.</Confirm>}
    </Page>);
}

const Upload: React.FC<{ pid: number; start: string; categories: [string, string][]; onClose: () => void }> = ({ pid, start, categories, onClose }) => {
  const { meta } = useSafety();
  const [file, setFile] = useState<File | null>(null); const [title, setTitle] = useState(''); const [category, setCategory] = useState(categories.some(c => c[0] === start) ? start : 'plans');
  const [pct, setPct] = useState<number | null>(null); const [error, setError] = useState('');
  const save = async (e: React.FormEvent) => {
    e.preventDefault(); if (!file) return; setPct(0); setError('');
    const b = new FormData(); b.append('file', file); b.append('project_id', String(pid)); b.append('title', title); b.append('category', category);
    try { await send('post', '/site-data/documents/upload', b, { timeout: 0, onUploadProgress: (p: any) => setPct(p.total ? p.loaded / p.total : 0) }); invalidate('/site-data/documents'); toast('Document uploaded.'); onClose(); } catch (err) { setError(explain(err)); setPct(null); }
  };
  return <Dialog title="Upload a document" onClose={onClose}><form onSubmit={save} className="space-y-4">
    <Field label="File" hint={`PDF, Office, image, CAD or ZIP, up to ${meta?.limits.document_mb ?? 25} MB.`}><input type="file" required accept=".pdf,.doc,.docx,.xls,.xlsx,.csv,.ppt,.pptx,.txt,.png,.jpg,.jpeg,.webp,.dwg,.dxf,.zip" onChange={e => { const f = e.target.files?.[0] ?? null; const stem = (x: File | null) => x?.name.replace(/\.[^.]+$/, '') ?? ''; if (f && (!title || title === stem(file))) setTitle(stem(f)); setFile(f); }} /></Field>
    <Field label="Title"><input required maxLength={255} value={title} onChange={e => setTitle(e.target.value)} /></Field><Field label="Category"><select value={category} onChange={e => setCategory(e.target.value)}>{categories.map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></Field>
    {pct !== null && <progress value={pct} max={1} className="h-2 w-full accent-accent" aria-label="Upload progress" />}{error && <Notice tone="error">{error}</Notice>}
    <div className="flex justify-end gap-2"><Button onClick={onClose}>Cancel</Button><Button type="submit" kind="primary" busy={pct !== null}>Upload</Button></div></form></Dialog>;
};
