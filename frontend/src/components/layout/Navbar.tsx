import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { 
  Building2, Search, Sparkles, Plus, FolderKanban, 
  ChevronDown, User, LogOut, Settings, Users, Menu, X
} from 'lucide-react';

interface NavbarProps {
  onOpenSearch: () => void;
  onOpenAssistant: () => void;
  onOpenCreateProject: () => void;
  onOpenWizard: () => void;
  onNavigate: (tab: string) => void;
  onToggleMobileMenu: () => void;
  isMobileMenuOpen: boolean;
}

export const Navbar: React.FC<NavbarProps> = ({ 
  onOpenSearch, 
  onOpenAssistant, 
  onOpenCreateProject,
  onOpenWizard,
  onNavigate,
  onToggleMobileMenu,
  isMobileMenuOpen
}) => {
  const { company, currentUser, logout, projects, selectedProject, setSelectedProject } = useBuilderData();
  const [showProfileMenu, setShowProfileMenu] = useState(false);

  return (
    <header className="h-16 border-b border-slate-800 bg-slate-950/90 backdrop-blur-md px-4 sm:px-6 flex items-center justify-between sticky top-0 z-30">
      {/* Left: Mobile Toggle + Company & Project */}
      <div className="flex items-center gap-3">
        {/* Mobile Hamburger Toggle */}
        <button
          onClick={onToggleMobileMenu}
          className="md:hidden p-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-300 hover:text-white"
          title="Toggle Navigation Menu"
        >
          {isMobileMenuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
        </button>

        <div className="flex items-center gap-2.5 cursor-pointer" onClick={() => onNavigate('dashboard')}>
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/20 shrink-0">
            <Building2 className="h-5 w-5" />
          </div>
          <div className="hidden sm:block">
            <h1 className="text-sm font-black text-white tracking-tight leading-tight flex items-center gap-1.5">
              <span>{company?.name || 'BuildSmart'}</span>
              <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-400 font-bold font-mono">PRO</span>
            </h1>
            <p className="text-[10px] text-slate-400">Construction Platform</p>
          </div>
        </div>

        {/* Project Selector Dropdown */}
        {projects.length > 0 && (
          <div className="flex items-center gap-2 pl-2 sm:pl-4 border-l border-slate-800">
            <FolderKanban className="h-4 w-4 text-amber-400 shrink-0" />
            <select
              value={selectedProject?.id || ''}
              onChange={(e) => {
                const p = projects.find(proj => proj.id === e.target.value);
                setSelectedProject(p || null);
              }}
              className="bg-slate-900 border border-slate-800 rounded-xl px-2 sm:px-3 py-1.5 text-xs font-bold text-slate-200 focus:border-amber-500 focus:outline-none cursor-pointer max-w-[130px] sm:max-w-[200px] truncate"
            >
              {projects.map(p => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
          </div>
        )}
      </div>

      {/* Right: Actions */}
      <div className="flex items-center gap-2 sm:gap-3 text-xs">
        {/* Search */}
        <button
          onClick={onOpenSearch}
          className="flex items-center gap-2 px-2.5 sm:px-3 py-1.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-slate-400 hover:text-slate-200 border border-slate-800 transition"
        >
          <Search className="h-3.5 w-3.5" />
          <span className="hidden lg:inline">Search...</span>
          <kbd className="hidden lg:inline-block px-1.5 py-0.5 rounded bg-slate-950 border border-slate-800 text-[10px] font-mono text-slate-500">⌘K</kbd>
        </button>

        {/* Create Project CTA */}
        <button
          onClick={onOpenCreateProject}
          className="hidden sm:flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-amber-400 font-bold border border-slate-800 transition"
        >
          <Plus className="h-3.5 w-3.5" />
          <span className="hidden md:inline">New Project</span>
        </button>

        {/* AI Assistant Button */}
        <button
          onClick={onOpenAssistant}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/20 hover:brightness-110 active:scale-95 transition"
        >
          <Sparkles className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">AI Assistant</span>
        </button>

        {/* User Profile Dropdown */}
        <div className="relative">
          <button
            onClick={() => setShowProfileMenu(!showProfileMenu)}
            className="flex items-center gap-1.5 p-1.5 rounded-xl bg-slate-900 border border-slate-800 hover:border-slate-700 transition text-slate-200"
          >
            <div className="h-7 w-7 rounded-lg bg-amber-500/20 text-amber-400 font-bold flex items-center justify-center">
              <User className="h-4 w-4" />
            </div>
            <ChevronDown className="h-3.5 w-3.5 text-slate-500" />
          </button>

          {showProfileMenu && (
            <div className="absolute right-0 mt-2 w-56 rounded-2xl border border-slate-800 bg-slate-900 shadow-2xl p-2 z-50 space-y-1 text-xs">
              <div className="px-3 py-2 border-b border-slate-800">
                <div className="font-bold text-white truncate">{currentUser?.full_name || 'Builder Admin'}</div>
                <div className="text-[10px] text-slate-400 truncate">{currentUser?.email || 'admin@buildsmart.ai'}</div>
              </div>
              <button
                onClick={() => { onNavigate('team'); setShowProfileMenu(false); }}
                className="w-full text-left px-3 py-2 rounded-xl hover:bg-slate-800 text-slate-200 flex items-center gap-2"
              >
                <Users className="h-3.5 w-3.5 text-amber-400" /> Team & Permissions
              </button>
              <button
                onClick={() => { onNavigate('company-settings'); setShowProfileMenu(false); }}
                className="w-full text-left px-3 py-2 rounded-xl hover:bg-slate-800 text-slate-200 flex items-center gap-2"
              >
                <Settings className="h-3.5 w-3.5 text-blue-400" /> Company Settings
              </button>
              <button
                onClick={() => { logout(); setShowProfileMenu(false); }}
                className="w-full text-left px-3 py-2 rounded-xl hover:bg-rose-500/10 text-rose-400 flex items-center gap-2"
              >
                <LogOut className="h-3.5 w-3.5" /> Log Out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};
