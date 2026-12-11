import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Bell, Building2, Check, ChevronsUpDown, CloudOff, HardHat, LogOut, Menu as MenuIcon, Moon, Plus, Search, Sun, User as UserIcon, X } from 'lucide-react';
import { clearCache, invalidate, send, useApi } from '../lib/data';
import { ago } from '../lib/format';
import { href, navigate, useRoute } from '../lib/router';
import { leave } from '../lib/auth';
import { useUser } from '../lib/session';
import type { Notice as Note } from '../lib/types';
import { subscribeConnectionState } from '../services/api';
import type { ConnectionState } from '../services/api';
import { Mark } from '../ui/icons';
import { Avatar, Caret, cx, Menu, menuItem, Skeleton, Spinner } from '../ui/kit';
import { ThemeToggle } from '../ui/Theme';
import { setTheme, useDark } from '../lib/theme';
import { CreateMenu } from './create';
import { useNav } from './nav';
import { useOrg } from './OrgContext';
import { useSafety } from './SafetyContext';

export const ConnectionBanner = () => {
  const [state, set] = useState<ConnectionState>('ok');
  const [online, setOnline] = useState(navigator.onLine);
  useEffect(() => subscribeConnectionState(set), []);
  useEffect(() => { const f = () => setOnline(navigator.onLine); window.addEventListener('online', f); window.addEventListener('offline', f); return () => { window.removeEventListener('online', f); window.removeEventListener('offline', f); }; }, []);
  if (online && state !== 'slow') return null;
  return <div role="status" className="no-print flex items-center justify-center gap-2.5 bg-hivis px-4 py-1.5 text-center text-[14px] font-medium text-plate">{online ? <><Spinner />Connecting to the server. After a quiet period this can take up to a minute.</> : <><CloudOff size={16} aria-hidden="true" />You are offline. Changes cannot be saved.</>}</div>;
};

const OrgSwitcher = () => {
  const { org, orgs, switchTo } = useOrg();
  if (!org) return null;
  return (
    <Menu label={`Organisation: ${org.name}`} align="left" width="w-64" className="flex w-full items-center gap-2.5 rounded-lg border border-plate-line bg-plate-2 px-2.5 py-2 text-left transition-colors hover:border-plate-soft/50"
      trigger={<><span aria-hidden="true" className="grid h-8 w-8 shrink-0 place-items-center rounded-md bg-white/10 font-head text-[15px] font-semibold text-white">{org.name.slice(0, 1).toUpperCase()}</span><span className="min-w-0 flex-1"><span className="block truncate text-[14.5px] font-semibold leading-tight text-white">{org.name}</span><span className="block truncate text-[12.5px] leading-tight text-plate-soft">{org.role_label}</span></span><ChevronsUpDown size={15} className="shrink-0 text-plate-soft" aria-hidden="true" /></>}>
      {close => <>
        <p className="px-3.5 pb-1 pt-1 text-[13px] text-soft">Your organisations</p>
        {orgs.map(o => <button key={o.id} type="button" aria-current={o.id === org.id || undefined} onClick={() => { close(); if (o.id !== org.id) { switchTo(o.id); navigate('dashboard'); } }} className={menuItem}><Building2 size={17} className="shrink-0 text-soft" aria-hidden="true" /><span className="min-w-0 flex-1"><span className="block truncate font-medium">{o.name}</span><span className="block text-[13px] leading-tight text-soft">{o.role_label}</span></span>{o.id === org.id && <Check size={16} className="text-accent" aria-hidden="true" />}</button>)}
        <div className="mt-1.5 border-t border-line pt-1.5"><a href={href('organisations/new')} onClick={close} className={menuItem}><Plus size={17} className="text-soft" aria-hidden="true" />New organisation</a></div>
      </>}
    </Menu>);
};

const ProjectPicker = () => {
  const { projects, project, selectProject } = useSafety();
  const [q, setQ] = useState('');
  if (!projects.length) return null;
  const shown = projects.filter(p => `${p.name} ${p.code} ${p.location}`.toLowerCase().includes(q.toLowerCase()));
  return (
    <Menu label={`Project: ${project?.name ?? 'All projects'}`} align="left" width="w-[min(330px,calc(100vw-32px))]" className="flex max-w-[44vw] max-[359px]:max-w-[calc(100vw-204px)] items-center gap-2 rounded-md px-2.5 py-1.5 font-semibold transition-colors hover:bg-page sm:max-w-[300px]"
      trigger={<><HardHat size={18} strokeWidth={1.9} className="shrink-0 text-accent" aria-hidden="true" /><span className="truncate">{project?.name ?? 'All projects'}</span><Caret /></>}>
      {close => { const pick = (id: number | null) => { selectProject(id); close(); setQ(''); }; return <>
        {projects.length > 6 && <div className="px-2 pb-1.5"><input autoFocus type="search" aria-label="Find a project" placeholder="Find a project" value={q} onChange={e => setQ(e.target.value)} className="field" /></div>}
        <div className="scroll-thin max-h-[52vh] overflow-y-auto">
          {projects.length > 1 && !q && <button type="button" onClick={() => pick(null)} className={menuItem}><span className="flex-1 font-medium">All projects</span>{!project && <Check size={16} className="text-accent" aria-hidden="true" />}</button>}
          {shown.map(p => <button key={p.id} type="button" onClick={() => pick(p.id)} className={menuItem}><span className="min-w-0 flex-1"><span className="block truncate font-medium">{p.name}</span><span className="block truncate text-[13px] leading-tight text-soft">{p.location || p.code}</span></span>{project?.id === p.id && <Check size={16} className="text-accent" aria-hidden="true" />}</button>)}
          {!shown.length && <p className="px-3.5 py-2 text-soft">No project matches.</p>}
        </div></>; }}
    </Menu>);
};

/** Opens what a notification is about, in the organisation it belongs to. */
export const openNotice = (n: Note, org: number | undefined, switchTo: (id: number) => void) => {
  if (!n.read) send('post', '/notifications/read', { ids: [n.id] }).then(() => invalidate('/notifications')).catch(() => undefined);
  if (n.org_id && n.org_id !== org) switchTo(n.org_id);
  const target = n.violation_id ? `violations/${n.violation_id}` : n.link || (n.project_id ? `projects/${n.project_id}` : 'notifications');
  window.location.hash = `#/${target}`;
};
const Notifications = () => {
  const { unread } = useSafety();
  const { org, switchTo } = useOrg();
  const { data } = useApi<{ unread: number; items: Note[] }>('/notifications?limit=10');
  return (
    <Menu label={unread ? `Notifications, ${unread} unread` : 'Notifications'} width="w-[min(390px,calc(100vw-24px))]" className="iconbtn relative"
      trigger={<><Bell size={19} aria-hidden="true" />{unread > 0 && <span className="absolute right-0 top-0 min-w-[17px] rounded-full bg-critical px-1 text-center text-[11.5px] font-semibold leading-[17px] text-white">{unread > 99 ? '99+' : unread}</span>}</>}>
      {close => <>
        <div className="flex items-center justify-between px-4 pb-2 pt-1"><span className="font-head text-[17px] font-semibold">Notifications</span>{unread > 0 && <button type="button" className="text-[14px] font-medium text-accent hover:underline" onClick={() => send('post', '/notifications/read', {}).then(() => invalidate('/notifications'))}>Mark all read</button>}</div>
        <ul className="scroll-thin max-h-[58vh] overflow-y-auto border-y border-line">
          {data?.items.map(n => <li key={n.id} className="border-t border-line first:border-t-0"><button type="button" onClick={() => { close(); openNotice(n, org?.id, switchTo); }} className={cx('flex w-full gap-3 px-4 py-2.5 text-left hover:bg-page', !n.read && 'bg-tint/60')}><span aria-hidden="true" className={cx('mt-[7px] h-2 w-2 shrink-0 rounded-full', n.read ? 'bg-transparent' : 'bg-accent')} /><span className="min-w-0"><span className={cx('block leading-snug', !n.read && 'font-semibold')}>{n.title}</span>{n.body && <span className="line-clamp-2 block text-[13.5px] text-soft">{n.body}</span>}<span className="block text-[13px] text-soft">{ago(n.created_at)}</span></span></button></li>)}
          {!data && <li className="space-y-2 p-4"><Skeleton /><Skeleton className="w-1/2" /></li>}
          {data && !data.items.length && <li className="px-4 py-8 text-center text-soft">Nothing new. Assignments, approvals and safety alerts show up here.</li>}
        </ul>
        <a href={href('notifications')} onClick={close} className="block px-4 pb-1 pt-2 text-center text-[14px] font-semibold text-accent hover:underline">All notifications</a>
      </>}
    </Menu>);
};

const ThemeItem: React.FC<{ close: () => void }> = ({ close }) => {
  const dark = useDark(); const Icon = dark ? Sun : Moon;
  return <button type="button" onClick={() => { setTheme(dark ? 'light' : 'dark'); close(); }} className={menuItem}><Icon size={17} aria-hidden="true" className="text-soft" />{dark ? 'Light mode' : 'Dark mode'}</button>;
};

export const signOut = () => { clearCache(); leave(); window.location.hash = '#/login'; };

export const Shell: React.FC<{ children: React.ReactNode; onSearch: () => void }> = ({ children, onSearch }) => {
  const user = useUser();
  const nav = useNav();
  const route = useRoute();
  const [open, setOpen] = useState(false);
  const main = useRef<HTMLElement>(null);
  const here = route.path[0] || 'dashboard';
  const path = route.path.join('/');
  const mac = useMemo(() => /Mac|iPhone|iPad/.test(navigator.platform), []);
  // A record opened over its list keeps the list where it was.
  const screen = useRef('');
  useEffect(() => { setOpen(false); if (screen.current !== here) main.current?.scrollTo(0, 0); screen.current = here; }, [path, here]);

  const side = (
    <>
      <div className="px-3 pb-3"><OrgSwitcher /></div>
      <nav aria-label="Main" className="scroll-plate min-h-0 flex-1 overflow-y-auto px-3 pb-6">
        {nav.map((g, i) => (
          <div key={g.title ?? i} className={i ? 'mt-5' : ''}>
            {g.title && <p className="px-2.5 pb-1 text-[12.5px] font-medium text-plate-soft/75">{g.title}</p>}
            <ul className="space-y-px">{g.items.map(({ to, label, icon: Icon }) => { const on = here === to; return (
              <li key={to}><a href={href(to)} aria-current={on ? 'page' : undefined} className={cx('relative flex items-center gap-2.5 rounded-md px-2.5 py-[6.5px] text-[14.5px] transition-colors', on ? 'bg-white/[.11] font-semibold text-white before:absolute before:-left-3 before:top-1.5 before:bottom-1.5 before:w-[3px] before:rounded-r-full before:bg-hivis' : 'text-plate-soft hover:bg-white/[.06] hover:text-white')}>
                <Icon size={17.5} strokeWidth={on ? 2.1 : 1.8} aria-hidden="true" className={on ? 'text-hivis' : ''} />{label}</a></li>); })}</ul>
          </div>))}
      </nav>
    </>);
  const brand = <a href={href('dashboard')} className="inline-flex items-center gap-2.5"><Mark size={28} /><span className="font-head text-[19px] font-semibold leading-none text-white">SafeSite 360</span></a>;
  return (
    <div className="flex h-dvh flex-col">
      <a href="#main" onClick={e => { e.preventDefault(); main.current?.focus(); }} className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-panel focus:p-3">Skip to content</a>
      <ConnectionBanner />
      <div className="flex min-h-0 flex-1">
        <aside className="no-print hidden w-[244px] shrink-0 flex-col bg-plate lg:flex"><div className="px-5 pb-4 pt-[18px]">{brand}</div>{side}</aside>
        {open && (
          <div className="no-print fixed inset-0 z-50 lg:hidden"><button type="button" aria-label="Close menu" onClick={() => setOpen(false)} className="fade-in absolute inset-0 bg-plate/60" />
            <aside className="absolute inset-y-0 left-0 flex w-[280px] max-w-[86vw] flex-col bg-plate" style={{ animation: 'fade .16s' }}><div className="flex items-center justify-between px-5 pb-4 pt-[18px]">{brand}<button type="button" aria-label="Close menu" onClick={() => setOpen(false)} className="p-1 text-plate-soft hover:text-white"><X size={20} /></button></div>{side}</aside></div>)}
        <div className="flex min-w-0 flex-1 flex-col">
          <header className="no-print z-30 flex h-[58px] shrink-0 items-center gap-1.5 border-b border-line bg-panel px-2.5 sm:px-5">
            <button type="button" aria-label="Open menu" onClick={() => setOpen(true)} className="iconbtn lg:hidden"><MenuIcon size={20} /></button>
            <ProjectPicker />
            <div className="ml-auto flex items-center gap-1 sm:gap-2">
              <button type="button" onClick={onSearch} className="hidden min-w-[220px] items-center gap-2 rounded-md border border-line bg-page px-3 py-[6px] text-left text-[14px] text-soft transition-colors hover:border-line-strong xl:flex"><Search size={16} aria-hidden="true" /><span className="flex-1">Search</span><kbd className="rounded border border-line bg-panel px-1.5 font-sans text-[12px]">{mac ? '⌘' : 'Ctrl'} K</kbd></button>
              <button type="button" onClick={onSearch} aria-label="Search" className="iconbtn xl:hidden"><Search size={19} /></button>
              <CreateMenu />
              <ThemeToggle className="iconbtn max-[379px]:hidden" />
              <Notifications />
              <Menu label="Account menu" className="ml-0.5 rounded-full p-0.5 hover:ring-2 hover:ring-line" trigger={<Avatar name={user?.full_name} size={32} />}>
                {close => <><div className="border-b border-line px-3.5 pb-2.5 pt-1"><p className="truncate font-semibold">{user?.full_name}</p><p className="truncate text-[13.5px] text-soft">{user?.email}</p></div>
                  <a href={href('profile')} onClick={close} className={cx(menuItem, 'mt-1')}><UserIcon size={17} aria-hidden="true" className="text-soft" />Profile and security</a>
                  <ThemeItem close={close} />
                  <button type="button" onClick={signOut} className={menuItem}><LogOut size={17} aria-hidden="true" className="text-soft" />Sign out</button></>}
              </Menu>
            </div>
          </header>
          <main id="main" ref={main} tabIndex={-1} className="scroll-thin min-h-0 flex-1 overflow-y-auto outline-none">{children}</main>
        </div>
      </div>
    </div>
  );
};
