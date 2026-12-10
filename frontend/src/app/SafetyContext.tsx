import React, { createContext, useContext, useEffect, useMemo, useRef } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { invalidate, send, useApi } from '../lib/data';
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

/** Server-side projects, the role in each, and the project the whole app is looking at. */
export const SafetyProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const builder = useBuilderData();
  const { data: meta } = useApi<Meta>('/meta');
  const list = useApi<SafetyProject[]>('/projects');
  const invites = useApi<MyInvite[]>('/invites');
  const notices = useApi<{ unread: number }>('/notifications?limit=10');
  const [scope, setScope] = React.useState<number | null>(() => Number(localStorage.getItem(SCOPE_KEY)) || null);
  const projects = useMemo(() => list.data ?? [], [list.data]);
  const project = projects.find(p => p.id === scope) ?? (projects.length === 1 ? projects[0] : null);

  // Projects from earlier versions only exist in the workspace: register them once on the server.
  const importing = useRef(false);
  const { projects: workspace, workspaceStatus, addProject, updateProject, setSelectedProjectId, selectedProjectId } = builder;
  useEffect(() => {
    if (!list.data || importing.current || workspaceStatus !== 'WORKSPACE_READY') return;
    const known = new Set(list.data.map(p => p.client_ref));
    const missing = workspace.filter(p => !known.has(p.id));
    if (!missing.length) return;
    importing.current = true;
    send('post', '/projects/import', missing.map(p => ({
      client_ref: p.id, name: p.name || 'Untitled project', code: p.project_code || '', location: p.location || p.city || '', project_type: p.project_type || 'Residential',
      start_date: p.start_date || '', expected_end_date: p.expected_end_date || '', budget: Number(p.budget) || 0, description: p.description || '',
    }))).then((r: { linked: number }) => { if (r.linked) invalidate('/projects', '/dashboard'); }).catch(() => { importing.current = false; });
  }, [list.data, workspace, workspaceStatus]);

  // The project-records pages work on the owner's workspace; give new projects a place there.
  useEffect(() => {
    if (workspaceStatus === 'WORKSPACE_LOADING' || workspaceStatus === 'WORKSPACE_ERROR') return;
    const have = new Map(workspace.map(p => [p.id, p]));
    // The server copy of the name and place is the one people edit.
    projects.filter(p => p.role === 'owner' && p.client_ref).forEach(p => {
      const mine = have.get(p.client_ref!);
      if (mine && (mine.name !== p.name || mine.location !== p.location)) updateProject(p.client_ref!, { name: p.name, location: p.location });
    });
    projects.filter(p => p.role === 'owner' && p.client_ref && !have.has(p.client_ref)).forEach(p => addProject({
      name: p.name, project_code: p.code, location: p.location, project_type: p.project_type, start_date: p.start_date, expected_end_date: p.expected_end_date, budget: 0, status: 'in_progress', backend_project_id: p.id,
    } as any, p.client_ref!));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projects, workspaceStatus]);
  useEffect(() => {
    if (project?.client_ref && project.role === 'owner' && selectedProjectId !== project.client_ref) setSelectedProjectId(project.client_ref);
  }, [project, selectedProjectId, setSelectedProjectId]);

  // Refresh on return to the tab. Nothing polls in the background.
  useEffect(() => {
    const onFocus = () => { if (document.visibilityState === 'visible') invalidate('/notifications', '/dashboard', '/violations', '/invites'); };
    document.addEventListener('visibilitychange', onFocus);
    return () => document.removeEventListener('visibilitychange', onFocus);
  }, []);

  const value = useMemo<Safety>(() => ({
    meta, projects, project, ready: !!list.data, error: list.error, reload: () => invalidate('/projects', '/invites'), invites: invites.data ?? [], unread: notices.data?.unread ?? 0,
    selectProject: id => { if (id) localStorage.setItem(SCOPE_KEY, String(id)); else localStorage.removeItem(SCOPE_KEY); setScope(id); },
    can: (cap, id) => { const p = id ? projects.find(x => x.id === id) : project; return p ? p.capabilities.includes(cap) : !id && projects.some(x => x.capabilities.includes(cap)); },
    withCap: cap => projects.filter(p => p.capabilities.includes(cap)), category: id => meta?.categories.find(c => c.id === id),
  }), [meta, projects, project, list.data, list.error, invites.data, notices.data]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
};
