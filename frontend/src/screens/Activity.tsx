import { useState } from 'react';
import { useSafety } from '../app/SafetyContext';
import { useApi } from '../lib/data';
import { dayTime } from '../lib/format';
import { Button, Empty, Loading, Notice, Page } from '../ui/kit';

interface Log { id: number; user_name: string; action: string; module: string; description: string; old_value: string | null; new_value: string | null; created_at: string }

export default function ActivityScreen() {
  const { project, can } = useSafety();
  const [text, setText] = useState(''); const [search, setSearch] = useState(''); const [skip, setSkip] = useState(0);
  const { data, error, loading, reload } = useApi<Log[]>(`/audit-logs?limit=51&skip=${skip}${project ? `&project_id=${project.id}` : ''}${search ? `&search=${encodeURIComponent(search)}` : ''}`);
  const all = can('audit.view', project?.id);
  return (
    <Page wide title="Activity log" lead={all ? `Who changed what${project ? ` in ${project.name}` : ''}. Entries cannot be edited or deleted.` : 'Your own actions. Managers see everyone’s.'}>
      <div className="panel">
        <form role="search" className="flex gap-2 border-b border-line p-3" onSubmit={e => { e.preventDefault(); setSkip(0); setSearch(text.trim()); }}><input type="search" aria-label="Search the log" placeholder="Search by person, action or text" value={text} onChange={e => { setText(e.target.value); if (!e.target.value) setSearch(''); }} className="field max-w-sm" /><Button type="submit">Search</Button></form>
        {error && <div className="p-4"><Notice tone="error" onRetry={reload}>{error}</Notice></div>}
        {loading ? <div className="px-5"><Loading /></div> : data?.length ? <ul>{data.slice(0, 50).map(l => <li key={l.id} className="grid gap-x-6 gap-y-0.5 border-t border-line px-4 py-2.5 first:border-t-0 sm:px-5 md:grid-cols-[170px_190px_minmax(0,1fr)]"><time className="text-[14px] text-soft">{dayTime(l.created_at)}</time><span className="truncate">{l.user_name}</span><span className="min-w-0 break-words"><strong className="font-semibold">{l.action}</strong>{l.description && l.description !== l.action && <> {l.description}</>}{l.old_value && l.new_value && <span className="block text-[14px] text-soft">{l.old_value} changed to {l.new_value}</span>}</span></li>)}</ul> : !error && <Empty title={search ? 'Nothing matches' : 'Nothing recorded yet'} />}
        {(skip > 0 || (data?.length ?? 0) > 50) && <div className="flex justify-between border-t border-line p-3"><Button small disabled={!skip} onClick={() => setSkip(s => Math.max(0, s - 50))}>Newer</Button><Button small disabled={(data?.length ?? 0) <= 50} onClick={() => setSkip(s => s + 50)}>Older</Button></div>}
      </div>
    </Page>);
}
