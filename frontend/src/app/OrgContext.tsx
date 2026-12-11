import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { clearCache, invalidate, useApi } from '../lib/data';
import { setFormats } from '../lib/format';
import { getOrg, setOrg } from '../lib/session';

export interface Preferences { currency: string; time_zone: string; date_format: string; units: string; modules: string[]; focus: string; notify_email: boolean }
export interface Org {
  id: number; name: string; role: string; role_label: string; everywhere: boolean; title: string; focus: string; permissions: string[]; any_permissions: string[];
  preferences: Preferences; kind: string; specialisation: string; size: string; country: string; location: string; website: string; contact_email: string; contact_phone: string; tax_id: string;
  needs: Record<string, any>; created_at: string;
}
export interface OrgInviteForMe { id: number; organisation: string; invited_by: string; role_label: string; expires_at: string }
interface Ctx {
  orgs: Org[]; org: Org | null; ready: boolean; error?: string; reload: () => void; switchTo: (id: number) => void; invites: OrgInviteForMe[];
  /** Holds the permission across the organisation. */ can: (p: string) => boolean;
  /** Holds it in the organisation or in at least one project. */ canAny: (...p: string[]) => boolean;
  module: (id: string) => boolean;
}
const C = createContext<Ctx | null>(null);
export const useOrg = () => useContext(C)!;
/** Address of something inside the open organisation, or null while none is open. */
export const useOrgUrl = () => { const { org } = useOrg(); return (path: string) => org ? `/orgs/${org.id}/${path}` : null; };

export const OrgProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const list = useApi<Org[]>('/orgs');
  const mine = useApi<OrgInviteForMe[]>('/my-invites');
  const [chosen, choose] = useState(getOrg);
  const orgs = useMemo(() => list.data ?? [], [list.data]);
  const org = orgs.find(o => o.id === chosen) ?? orgs[0] ?? null;
  if (org && getOrg() !== org.id) setOrg(org.id);
  if (org) setFormats(org.preferences);

  // Nothing polls: lists refresh when the person comes back to the tab.
  useEffect(() => {
    const back = () => { if (document.visibilityState === 'visible') invalidate('/notifications', '/dashboard', '/violations', '/my-invites', '/orgs'); };
    document.addEventListener('visibilitychange', back);
    return () => document.removeEventListener('visibilitychange', back);
  }, []);

  const value = useMemo<Ctx>(() => ({
    orgs, org, ready: !!list.data, error: list.error, reload: () => invalidate('/orgs', '/my-invites'), invites: mine.data ?? [],
    switchTo: id => { setOrg(id); clearCache(); choose(id); },
    can: p => !!org?.permissions.includes(p), canAny: (...p) => p.some(x => org?.any_permissions.includes(x) || org?.permissions.includes(x)),
    module: id => !org?.preferences.modules.length || org.preferences.modules.includes(id),
  }), [orgs, org, list.data, list.error, mine.data]);
  return <C.Provider value={value}>{children}</C.Provider>;
};
