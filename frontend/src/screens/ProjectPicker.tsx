import { ChevronRight } from 'lucide-react';
import { useSafety } from '../app/SafetyContext';
import { Empty, Loading } from '../ui/kit';

/** For the few pages that only make sense inside one project. */
export const ProjectPicker = ({ text }: { text: string }) => {
  const { projects, ready, selectProject } = useSafety();
  if (!ready) return <Loading />;
  if (!projects.length) return <div className="panel"><Empty title="No projects yet">{text}</Empty></div>;
  return <section className="panel max-w-[620px] overflow-hidden"><h2 className="px-5 pt-4 text-[18px]">Choose a project</h2><p className="px-5 pb-3 text-soft">{text}</p><ul>{projects.map(p => <li key={p.id} className="border-t border-line"><button type="button" onClick={() => selectProject(p.id)} className="flex w-full items-center gap-3 px-5 py-3 text-left hover:bg-[#f7f9ff]"><span className="min-w-0 flex-1"><span className="block truncate font-semibold">{p.name}</span><span className="block truncate text-[13.5px] text-soft">{p.location}</span></span><ChevronRight size={17} className="text-faint" aria-hidden="true" /></button></li>)}</ul></section>;
};
