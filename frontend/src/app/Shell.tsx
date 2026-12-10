import React, { useEffect, useRef, useState } from 'react';
import { Bell, Building, Building2, Calendar, Camera, ChevronDown, ClipboardCheck, DollarSign, FileBarChart, FileText, FileVideo, FolderKanban, HardHat, History, LayoutDashboard, Layers, LogOut, Menu, Printer, Search, Settings, ShoppingBag, TrendingUp, TriangleAlert, User as UserIcon, Users, UserCheck, X } from 'lucide-react';
import { useBuilderData } from '../context/BuilderDataContext';
import { clearCache } from '../lib/data';
import { href, useRoute } from '../lib/router';
import { Logo } from '../ui/icons';
import { cx } from '../ui/kit';
import { useSafety } from './SafetyContext';

interface Item { to: string; label: string; icon: React.ElementType; count?: number }

export const Shell: React.FC<{ children: React.ReactNode; onSearch: () => void; banner: React.ReactNode }> = ({ children, onSearch, banner }) => {
  const { currentUser, logout } = useBuilderData();
  const { projects, project, selectProject, unread, can, withCap, invites } = useSafety();
  const route = useRoute();
  const [open, setOpen] = useState(false);
  const [menu, setMenu] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);
  const main = useRef<HTMLElement>(null);
  const here = route.path[0] || 'dashboard';

  useEffect(() => { setOpen(false); setMenu(false); main.current?.scrollTo(0, 0); }, [route.path.join('/')]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!menu) return;
    const close = (e: MouseEvent | KeyboardEvent) => { if (e instanceof KeyboardEvent ? e.key === 'Escape' : !menuRef.current?.contains(e.target as Node)) setMenu(false); };
    document.addEventListener('mousedown', close); document.addEventListener('keydown', close);
    return () => { document.removeEventListener('mousedown', close); document.removeEventListener('keydown', close); };
  }, [menu]);

  const any = projects.length > 0;
  const contractorOnly = any && projects.every(p => p.role === 'contractor');
  const owns = projects.some(p => p.role === 'owner');
  // Each role sees the areas it can use.
  const groups: { title?: string; items: (Item | false)[] }[] = [
    { items: [
      { to: 'dashboard', label: contractorOnly ? 'My work' : 'Dashboard', icon: LayoutDashboard },
      any && { to: 'violations', label: 'Violations', icon: TriangleAlert },
      any && can('cameras.view') && { to: 'cameras', label: 'Cameras', icon: Camera },
      any && can('cameras.view') && { to: 'media', label: 'Photo and video', icon: FileVideo },
      any && { to: 'inspections', label: 'Inspections', icon: ClipboardCheck },
      any && withCap('reports.view').length > 0 && { to: 'reports', label: 'Reports', icon: FileBarChart },
    ] },
    { title: 'Project', items: [
      { to: 'projects', label: 'Projects', icon: FolderKanban, count: invites.length || undefined },
      any && { to: 'team', label: 'Team', icon: UserCheck },
      any && { to: 'documents', label: 'Documents', icon: FileText },
      any && { to: 'activity', label: 'Activity log', icon: History },
    ] },
    ...(owns ? [{ title: 'Construction records', items: [
      { to: 'business', label: 'Business overview', icon: TrendingUp }, { to: 'tasks', label: 'Tasks and milestones', icon: HardHat }, { to: 'workforce', label: 'Workforce', icon: Users },
      { to: 'materials', label: 'Materials', icon: Layers }, { to: 'stakeholders', label: 'Contractors and vendors', icon: Users }, { to: 'daily-reports', label: 'Daily site logs', icon: Calendar },
      { to: 'towers', label: 'Towers and floors', icon: Building }, { to: 'inventory', label: 'Units', icon: Building2 }, { to: 'sales', label: 'Sales and customers', icon: ShoppingBag },
      { to: 'finance', label: 'Finance', icon: DollarSign }, { to: 'statement', label: 'Project statement', icon: Printer }, { to: 'project-settings', label: 'Budget and timeline', icon: Settings }, { to: 'company', label: 'Company profile', icon: Building2 },
    ] }] : []),
  ];

  const nav = (
    <nav aria-label="Main" className="custom-scrollbar flex-1 overflow-y-auto px-3 pb-6 pt-3">
      {groups.map((g, i) => (
        <div key={i} className={i ? 'mt-5' : ''}>
          {g.title && <p className="px-2.5 pb-1 text-[13px] font-medium text-soft">{g.title}</p>}
          <ul>{g.items.filter(Boolean).map(it => { const { to, label, icon: Icon, count } = it as Item; const on = here === to; return (
            <li key={to}><a href={href(to)} aria-current={on ? 'page' : undefined} className={cx('flex items-center gap-2.5 rounded px-2.5 py-[7px] text-[15px]', on ? 'bg-tint font-semibold text-accent-strong' : 'text-ink hover:bg-page')}>
              <Icon size={18} strokeWidth={on ? 2.2 : 1.8} aria-hidden="true" className={on ? 'text-accent' : 'text-soft'} />{label}{count ? <span className="ml-auto rounded-full bg-accent px-1.5 text-[12.5px] font-semibold text-white">{count}</span> : null}</a></li>); })}</ul>
        </div>))}
    </nav>
  );

  return (
    <div className="flex h-dvh flex-col">
      <a href="#main" onClick={e => { e.preventDefault(); main.current?.focus(); }} className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-panel focus:p-3">Skip to content</a>
      {banner}
      <div className="flex min-h-0 flex-1">
        <aside className="no-print hidden w-[248px] shrink-0 flex-col border-r border-line bg-panel lg:flex"><a href={href('dashboard')} className="px-5 pb-2 pt-4"><Logo /></a>{nav}</aside>
        {open && (
          <div className="fixed inset-0 z-40 lg:hidden"><button type="button" aria-label="Close menu" onClick={() => setOpen(false)} className="absolute inset-0 bg-ink/50" />
            <aside className="absolute inset-y-0 left-0 flex w-[282px] max-w-[86vw] flex-col bg-panel"><div className="flex items-center justify-between px-5 pb-2 pt-4"><Logo /><button type="button" aria-label="Close menu" onClick={() => setOpen(false)} className="p-1 text-soft"><X size={20} /></button></div>{nav}</aside></div>)}
        <div className="flex min-w-0 flex-1 flex-col">
          <header className="no-print flex h-14 shrink-0 items-center gap-2 border-b border-line bg-panel px-3 sm:px-5">
            <button type="button" aria-label="Open menu" onClick={() => setOpen(true)} className="rounded p-2 hover:bg-page lg:hidden"><Menu size={20} /></button>
            {any && <label className="relative min-w-0 max-w-[320px] flex-1 sm:flex-none"><span className="sr-only">Project</span>
              <select value={project?.id ?? ''} onChange={e => selectProject(Number(e.target.value) || null)} className="w-full truncate rounded border border-transparent bg-transparent py-1.5 pl-2 pr-7 font-semibold hover:border-line-strong">
                {projects.length > 1 && <option value="">All projects</option>}{projects.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select></label>}
            <div className="ml-auto flex items-center gap-1">
              {owns && <button type="button" onClick={onSearch} aria-label="Search construction records" className="rounded p-2 text-soft hover:bg-page hover:text-ink"><Search size={19} /></button>}
              <a href={href('notifications')} aria-label={unread ? `Notifications, ${unread} unread` : 'Notifications'} className="relative rounded p-2 text-soft hover:bg-page hover:text-ink"><Bell size={19} />{unread > 0 && <span className="absolute right-0.5 top-0.5 min-w-[17px] rounded-full bg-critical px-1 text-center text-[11.5px] font-semibold leading-[17px] text-white">{unread > 99 ? '99+' : unread}</span>}</a>
              <div ref={menuRef} className="relative">
                <button type="button" aria-label="Account menu" aria-expanded={menu} aria-haspopup="true" onClick={() => setMenu(v => !v)} className="flex items-center gap-1.5 rounded p-1.5 hover:bg-page"><span aria-hidden="true" className="grid h-7 w-7 place-items-center rounded-full bg-tint text-[13px] font-semibold text-accent-strong">{(currentUser?.full_name || '?').split(' ').map(w => w[0]).slice(0, 2).join('')}</span><span className="hidden max-w-[150px] truncate text-[14.5px] md:block">{currentUser?.full_name}</span><ChevronDown size={15} aria-hidden="true" /></button>
                {menu && <div className="panel sheet-in absolute right-0 top-full z-30 mt-1 w-56 py-1 shadow-2xl"><p className="truncate border-b border-line px-3.5 py-2 text-[13.5px] text-soft">{currentUser?.email}</p>
                  <a href={href('profile')} className="flex items-center gap-2.5 px-3.5 py-2 hover:bg-page"><UserIcon size={17} aria-hidden="true" />Profile and security</a>
                  <button type="button" onClick={() => { clearCache(); logout(); window.location.hash = '#/login'; }} className="flex w-full items-center gap-2.5 px-3.5 py-2 text-left hover:bg-page"><LogOut size={17} aria-hidden="true" />Sign out</button></div>}
              </div>
            </div>
          </header>
          <main id="main" ref={main} tabIndex={-1} className="min-h-0 flex-1 overflow-y-auto outline-none">{children}</main>
        </div>
      </div>
    </div>
  );
};
