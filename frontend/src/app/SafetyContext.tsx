import React, { createContext, useContext, useMemo } from 'react';
import { invalidate, useApi } from '../lib/data';
import type { Cap, Meta, MyInvite, SafetyProject } from '../lib/types';

interface Safety {
  meta?: Meta; projects: SafetyProject[]; project: SafetyProject | null; ready: boolean; error?: string; reload: () => void;
  invites: MyInvite[]; unread: number; selectProject: (id: number | null) => void;
  /** On the selected project, or on any project when none is selected. */
  can: (cap: Cap, projectId?: number | null) => boolean;
  withCap: (cap: Cap) => SafetyProject[]; category: (id: string) => Meta['categories'][number] | undefined;
}
const Ctx = createContext<Safety | null>(null);
export const useSafety = () => useContext(Ctx)!;

const SCOPE_KEY = 'safesite_project_scope';

/** The projects of the open organisation, the person's role in each, and the project the whole app is looking at. */
export const SafetyProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { data: meta } = useApi<Meta>('/meta');
  const list = useApi<SafetyProject[]>('/projects');
  const invites = useApi<MyInvite[]>('/invites');
  const notices = useApi<{ unread: number }>('/notifications?limit=10');
  const [scope, setScope] = React.useState<number | null>(() => Number(localStorage.getItem(SCOPE_KEY)) || null);
  const projects = useMemo(() => list.data ?? [], [list.data]);
  const project = projects.find(p => p.id === scope) ?? (projects.length === 1 ? projects[0] : null);

  const value = useMemo<Safety>(() => ({
    meta, projects, project, ready: !!list.data, error: list.error, reload: () => invalidate('/projects', '/invites'), invites: invites.data ?? [], unread: notices.data?.unread ?? 0,
    selectProject: id => { if (id) localStorage.setItem(SCOPE_KEY, String(id)); else localStorage.removeItem(SCOPE_KEY); setScope(id); },
    can: (cap, id) => { const p = id ? projects.find(x => x.id === id) : project; return p ? p.capabilities.includes(cap) : !id && projects.some(x => x.capabilities.includes(cap)); },
    withCap: cap => projects.filter(p => p.capabilities.includes(cap)), category: id => meta?.categories.find(c => c.id === id),
  }), [meta, projects, project, list.data, list.error, invites.data, notices.data]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
};
