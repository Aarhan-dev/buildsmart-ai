import { useEffect, useState } from 'react';
import { useOrg, useOrgUrl } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import api from '../services/api';
import { explain, useApi } from '../lib/data';
import { day, utc } from '../lib/format';
import { Avatar, Button, Empty, Loading, Notice, Page } from '../ui/kit';

interface Log { id: number; user: string; action: string; module: string; project_name: string | null; description: string; old: string | null; new: string | null; at: string }
export default function ActivityScreen() {
  const { can } = useOrg(); const { project } = useSafety(); const url = useOrgUrl();
  const [text, setText] = useState(''); const [q, setQ] = useState(''); const [module, setModule] = useState(''); const [more, setMore] = useState<Log[]>([]); const [end, setEnd] = useState(false); const [busy, setBusy] = useState(false); const [problem, setProblem] = useState('');
  const base = url(`activity?limit=50${project ? `&project_id=${project.id}` : ''}${q ? `&q=${encodeURIComponent(q)}` : ''}${module ? `&module=${encodeURIComponent(module)}` : ''}`)!;
  const { data, error, loading, reload } = useApi<Log[]>(base);
  useEffect(() => { const t = setTimeout(() => setQ(text.trim()), 300); return () => clearTimeout(t); }, [text]);
  useEffect(() => { setMore([]); setEnd(false); }, [base]);
  const rows = [...(data ?? []), ...more];
  const [modules, setModules] = useState<string[]>([]);
  useEffect(() => { if (data) setModules(m => [...new Set([...m, ...data.map(r => r.module)])].sort()); }, [data]);
  const older = async () => { setBusy(true); setProblem(''); try { const r = (await api.get<Log[]>(`${base}&before=${encodeURIComponent(rows[rows.length - 1].at)}`)).data; setMore(m => [...m, ...r.filter(x => !rows.some(y => y.id === x.id))]); if (r.length < 50) setEnd(true); } catch (e) { setProblem(explain(e)); } finally { setBusy(false); } };
  const of = (s: string) => day(`${utc(s)!.toLocaleDateString('sv')}`);
  return (
    <Page title="Activity log" lead={can('audit.view') ? `Who changed what${project ? ` in ${project.name}` : ''}. Entries cannot be edited or deleted.` : 'Your own actions and those on projects you manage.'}>
      <div className="panel"><div className="flex flex-wrap gap-2 border-b border-line p-3"><input type="search" aria-label="Search the log" placeholder="Person, action or text" value={text} onChange={e => setText(e.target.value)} className="field !min-h-[36px] !py-1.5 sm:!w-72" /><select aria-label="Area" value={module} onChange={e => setModule(e.target.value)} className="field !min-h-[36px] !w-auto !py-1.5"><option value="">All areas</option>{modules.map(m => <option key={m}>{m}</option>)}</select></div>
        {(error || problem) && <div className="p-4"><Notice tone="error" onRetry={error ? reload : undefined}>{error || problem}</Notice></div>}
        {loading ? <div className="px-4"><Loading /></div> : rows.length ? <ol>{rows.map((r, i) => <li key={r.id}>{(i === 0 || of(rows[i - 1].at) !== of(r.at)) && <p className="border-y border-line bg-sunken px-5 py-1.5 text-[13.5px] font-medium text-soft first:border-t-0">{of(r.at)}</p>}
          <div className="flex gap-3.5 px-5 py-2.5"><Avatar name={r.user} size={30} /><div className="min-w-0 flex-1"><p><strong className="font-semibold">{r.user}</strong> <span className="text-soft">{r.action.charAt(0).toLowerCase() + r.action.slice(1)}</span> {r.description}</p><p className="text-[13.5px] text-soft">{[utc(r.at)!.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' }), r.module, !project && r.project_name].filter(Boolean).join(', ')}</p>
            {(r.old || r.new) && <details className="mt-0.5 text-[14px]"><summary className="w-fit text-accent hover:underline">What changed</summary><dl className="mt-1 grid grid-cols-[56px_minmax(0,1fr)] gap-x-2 rounded-md bg-sunken px-3 py-2">{r.old && <><dt className="text-soft">Before</dt><dd className="break-words">{r.old}</dd></>}{r.new && <><dt className="text-soft">After</dt><dd className="break-words">{r.new}</dd></>}</dl></details>}</div></div></li>)}</ol> : <Empty title="Nothing found">{q || module ? 'Try another word or area.' : 'Changes appear here as people work.'}</Empty>}
        {rows.length >= 50 && !end && <div className="border-t border-line p-3 text-center"><Button busy={busy} onClick={older}>Show older entries</Button></div>}
      </div></Page>);
}
