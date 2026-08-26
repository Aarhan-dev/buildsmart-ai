import React from 'react';
import { 
  LayoutDashboard, Building, Building2, ShoppingBag, 
  HardHat, Layers, Users, DollarSign, Calendar, 
  Video, ShieldAlert, Sparkles, Printer, FolderKanban,
  Settings, UserCheck, FileText, X
} from 'lucide-react';

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  isOpenMobile?: boolean;
  onCloseMobile?: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ 
  activeTab, 
  setActiveTab,
  isOpenMobile = false,
  onCloseMobile
}) => {
  const menuItems = [
    { id: 'dashboard', label: 'Executive Dashboard', icon: LayoutDashboard },
    { id: 'projects', label: 'Projects Hub', icon: FolderKanban },
    { id: 'project-settings', label: 'Project Settings & Revisions', icon: Settings },
    { id: 'towers', label: 'Towers & Custom Floors', icon: Building },
    { id: 'inventory', label: 'Flats & Unit Matrix', icon: Building2 },
    { id: 'sales', label: 'Sales & Customers', icon: ShoppingBag },
    { id: 'tasks', label: 'Tasks & Milestones', icon: HardHat },
    { id: 'materials', label: 'Materials & Stock', icon: Layers },
    { id: 'workforce', label: 'Workforce Roster', icon: Users },
    { id: 'stakeholders', label: 'Contractors & Vendors', icon: Users },
    { id: 'finance', label: 'Project Finance', icon: DollarSign },
    { id: 'documents', label: 'Documents & Plans', icon: FileText },
    { id: 'daily-reports', label: 'Daily Site Logs', icon: Calendar },
    { id: 'cameras', label: 'Site AI Cameras', icon: Video },
    { id: 'safety', label: 'Safety & Incidents', icon: ShieldAlert },
    { id: 'ai-insights', label: 'AI Intelligence', icon: Sparkles },
    { id: 'reports', label: 'Export / Print Audit', icon: Printer },
  ];

  const adminItems = [
    { id: 'team', label: 'Team & RBAC', icon: UserCheck },
    { id: 'company-settings', label: 'Company Settings', icon: Settings },
  ];

  const handleSelectTab = (id: string) => {
    setActiveTab(id);
    if (onCloseMobile) onCloseMobile();
  };

  const sidebarContent = (
    <div className="flex flex-col justify-between h-full select-none">
      <div className="p-3 space-y-4 overflow-y-auto">
        {/* Mobile Close Header */}
        <div className="md:hidden flex items-center justify-between px-3 py-2 border-b border-slate-800">
          <span className="font-bold text-white text-xs">Navigation Menu</span>
          <button onClick={onCloseMobile} className="p-1 text-slate-400 hover:text-white">
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="space-y-1">
          <div className="px-3 py-1 text-[10px] font-bold text-slate-400 uppercase tracking-wider">
            Operations & Inventory
          </div>
          {menuItems.map(item => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => handleSelectTab(item.id)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-semibold transition ${
                  isActive
                    ? 'bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/10'
                    : 'text-slate-400 hover:text-slate-100 hover:bg-slate-900'
                }`}
              >
                <Icon className={`h-4 w-4 ${isActive ? 'text-slate-950' : 'text-slate-400'}`} />
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </div>

        <div className="space-y-1 pt-2 border-t border-slate-900">
          <div className="px-3 py-1 text-[10px] font-bold text-slate-400 uppercase tracking-wider">
            Organization & Admin
          </div>
          {adminItems.map(item => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => handleSelectTab(item.id)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-semibold transition ${
                  isActive
                    ? 'bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/10'
                    : 'text-slate-400 hover:text-slate-100 hover:bg-slate-900'
                }`}
              >
                <Icon className={`h-4 w-4 ${isActive ? 'text-slate-950' : 'text-slate-400'}`} />
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Footer Info */}
      <div className="p-4 border-t border-slate-800/80 bg-slate-950 text-[10px] text-slate-400">
        <div className="font-bold text-slate-300">BuildSmart AI Platform</div>
        <div>Indian Builder Edition • Multi-Tenant</div>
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
