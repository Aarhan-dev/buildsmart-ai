import React from 'react';
import { 
  LayoutDashboard, Building, Building2, ShoppingBag, 
  HardHat, Layers, Users, DollarSign, Calendar, 
  Video, ShieldAlert, Sparkles, Printer, FolderKanban,
  Settings, UserCheck, FileText, History, X
} from 'lucide-react';

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  isOpenMobile?: boolean;
  onCloseMobile?: () => void;
}

interface NavSection {
  title: string;
  items: {
    id: string;
    label: string;
    icon: React.ElementType;
    badge?: string;
  }[];
}

export const Sidebar: React.FC<SidebarProps> = ({ 
  activeTab, 
  setActiveTab,
  isOpenMobile = false,
  onCloseMobile
}) => {
  const navSections: NavSection[] = [
    {
      title: 'Overview',
      items: [
        { id: 'dashboard', label: 'Executive Dashboard', icon: LayoutDashboard },
      ]
    },
    {
      title: 'Projects & Inventory',
      items: [
        { id: 'projects', label: 'Projects Hub', icon: FolderKanban },
        { id: 'towers', label: 'Towers & Custom Floors', icon: Building },
        { id: 'inventory', label: 'Flats & Unit Matrix', icon: Building2 },
        { id: 'project-settings', label: 'Project Settings', icon: Settings },
      ]
    },
    {
      title: 'Site Operations',
      items: [
        { id: 'tasks', label: 'Tasks & Milestones', icon: HardHat },
        { id: 'workforce', label: 'Workforce Roster', icon: Users },
        { id: 'materials', label: 'Materials & Stock', icon: Layers },
        { id: 'stakeholders', label: 'Contractors & Vendors', icon: Users },
        { id: 'daily-reports', label: 'Daily Site Logs', icon: Calendar },
        { id: 'documents', label: 'Documents & Plans', icon: FileText },
      ]
    },
    {
      title: 'Sales & Finance',
      items: [
        { id: 'sales', label: 'Sales & Customers', icon: ShoppingBag },
        { id: 'finance', label: 'Project Finance & Cashflow', icon: DollarSign },
      ]
    },
    {
      title: 'AI & Monitoring',
      items: [
        { id: 'cameras', label: 'Site AI Cameras', icon: Video },
        { id: 'safety', label: 'Safety & Incidents', icon: ShieldAlert },
        { id: 'ai-insights', label: 'AI Intelligence', icon: Sparkles },
      ]
    },
    {
      title: 'Governance & Admin',
      items: [
        { id: 'audit', label: 'Audit Trail & Logs', icon: History },
        { id: 'reports', label: 'Export / Print Reports', icon: Printer },
        { id: 'team', label: 'Team & RBAC', icon: UserCheck },
        { id: 'company-settings', label: 'Company Settings', icon: Settings },
      ]
    }
  ];

  const handleSelectTab = (id: string) => {
    setActiveTab(id);
    if (onCloseMobile) onCloseMobile();
  };

  const sidebarContent = (
    <div className="flex flex-col justify-between h-full select-none">
      <div className="p-3 space-y-4 overflow-y-auto custom-scrollbar">
        {/* Mobile Close Header */}
        <div className="md:hidden flex items-center justify-between px-3 py-2 border-b border-slate-800">
          <span className="font-bold text-white text-xs">Navigation Menu</span>
          <button onClick={onCloseMobile} className="p-1 text-slate-400 hover:text-white">
            <X className="h-4 w-4" />
          </button>
        </div>

        {navSections.map(section => (
          <div key={section.title} className="space-y-1">
            <div className="px-3 py-1 text-[10px] font-bold text-slate-500 uppercase tracking-wider">
              {section.title}
            </div>
            {section.items.map(item => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => handleSelectTab(item.id)}
                  className={`w-full flex items-center justify-between px-3 py-2 rounded-xl text-xs font-semibold transition ${
                    isActive
                      ? 'bg-amber-500 text-slate-950 font-bold shadow-md shadow-amber-500/10'
                      : 'text-slate-400 hover:text-slate-100 hover:bg-slate-900/80'
                  }`}
                >
                  <div className="flex items-center gap-2.5 truncate">
                    <Icon className={`h-4 w-4 shrink-0 ${isActive ? 'text-slate-950' : 'text-slate-400'}`} />
                    <span className="truncate">{item.label}</span>
                  </div>
                  {item.badge && (
                    <span className="px-1.5 py-0.5 text-[9px] font-bold rounded-full bg-amber-500/20 text-amber-300">
                      {item.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        ))}
      </div>

      {/* Footer Info */}
      <div className="p-3 border-t border-slate-800/80 bg-slate-950/80 text-[10px] text-slate-400">
        <div className="flex items-center justify-between">
          <div className="font-bold text-slate-300">BuildSmart AI</div>
          <span className="px-1.5 py-0.5 rounded bg-slate-800 text-slate-400 font-mono text-[9px]">v2.5</span>
        </div>
        <div className="text-slate-500 mt-0.5">Enterprise Construction OS</div>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Persistent Sidebar */}
      <aside className="hidden md:flex w-64 border-r border-slate-800 bg-slate-950 flex-col justify-between shrink-0">
        {sidebarContent}
      </aside>

      {/* Mobile Drawer Overlay */}
      {isOpenMobile && (
        <div className="fixed inset-0 z-40 md:hidden flex">
          <div className="fixed inset-0 bg-black/80 backdrop-blur-sm" onClick={onCloseMobile} />
          <div className="relative w-72 max-w-[80vw] bg-slate-950 border-r border-slate-800 z-50 h-full shadow-2xl">
            {sidebarContent}
          </div>
        </div>
      )}
    </>
  );
};
