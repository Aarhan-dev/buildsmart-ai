# 1. Update Navbar.tsx to include Hamburger button for mobile
navbar_code = '''import React, { useState } from 'react';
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
'''

# 2. Update Sidebar.tsx to handle mobile drawer overlay
sidebar_code = '''import React from 'react';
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
    { id: 'towers', label: 'Towers & Floors', icon: Building },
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
          {/* Backdrop */}
          <div className="fixed inset-0 bg-black/80 backdrop-blur-sm" onClick={onCloseMobile} />
          {/* Drawer Panel */}
          <div className="relative w-72 max-w-[80vw] bg-slate-950 border-r border-slate-800 z-50 h-full shadow-2xl">
            {sidebarContent}
          </div>
        </div>
      )}
    </>
  );
};
'''

# 3. Update App.tsx with mobile sidebar state
app_code = '''import React, { useState, useEffect } from 'react';
import { BuilderDataProvider, useBuilderData } from './context/BuilderDataContext';
import { Navbar } from './components/layout/Navbar';
import { Sidebar } from './components/layout/Sidebar';
import { GlobalSearchModal } from './components/common/GlobalSearchModal';
import { AIAssistantDrawer } from './components/ai/AIAssistantDrawer';
import { CompanySetupModal } from './components/onboarding/CompanySetupModal';
import { CreateFirstProjectModal } from './components/onboarding/CreateFirstProjectModal';
import { ProjectWizardModal } from './components/onboarding/ProjectWizardModal';

// Pages
import { AuthLandingPage } from './pages/AuthLandingPage';
import { Dashboard } from './pages/Dashboard';
import { ProjectsPage } from './pages/Projects';
import { TowersPage } from './pages/TowersPage';
import { UnitInventoryPage } from './pages/UnitInventoryPage';
import { SalesCustomersPage } from './pages/SalesCustomersPage';
import { Tasks } from './pages/Tasks';
import { Materials } from './pages/Materials';
import { Workforce } from './pages/Workforce';
import { Stakeholders } from './pages/Stakeholders';
import { Finance } from './pages/Finance';
import { Documents } from './pages/Documents';
import { DailyReports } from './pages/DailyReports';
import { CameraHub } from './pages/CameraHub';
import { SafetyDashboard } from './pages/SafetyDashboard';
import { AIInsightsPage } from './pages/AIInsightsPage';
import { ReportsExport } from './pages/ReportsExport';
import { TeamManagementPage } from './pages/TeamManagementPage';
import { CompanyProfileSettingsPage } from './pages/CompanyProfileSettingsPage';

const MainAppContent: React.FC = () => {
  const { currentUser, company, projects } = useBuilderData();
  const [activeTab, setActiveTab] = useState('dashboard');
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [isAssistantOpen, setIsAssistantOpen] = useState(false);
  const [isCreateProjectOpen, setIsCreateProjectOpen] = useState(false);
  const [isWizardOpen, setIsWizardOpen] = useState(false);
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

  // Keyboard shortcut for Cmd+K
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        setIsSearchOpen(prev => !prev);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  // 1. If not authenticated, show landing / auth page
  if (!currentUser) {
    return <AuthLandingPage />;
  }

  // 2. If authenticated but company profile not created yet, show onboarding
  if (!company) {
    return (
      <CompanySetupModal
        isOpen={true}
        onComplete={() => {}}
      />
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans antialiased">
      {/* Top Navigation */}
      <Navbar
        onOpenSearch={() => setIsSearchOpen(true)}
        onOpenAssistant={() => setIsAssistantOpen(true)}
        onOpenCreateProject={() => setIsCreateProjectOpen(true)}
        onOpenWizard={() => setIsWizardOpen(true)}
        onNavigate={setActiveTab}
        onToggleMobileMenu={() => setIsMobileMenuOpen(prev => !prev)}
        isMobileMenuOpen={isMobileMenuOpen}
      />

      {/* Main Workspace */}
      <div className="flex-1 flex overflow-hidden">
        {/* Sidebar (Desktop persistent + Mobile drawer) */}
        <Sidebar
          activeTab={activeTab}
          setActiveTab={setActiveTab}
          isOpenMobile={isMobileMenuOpen}
          onCloseMobile={() => setIsMobileMenuOpen(false)}
        />

        {/* Content View */}
        <main className="flex-1 overflow-y-auto bg-slate-950">
          {activeTab === 'dashboard' && (
            <Dashboard
              onNavigate={setActiveTab}
              onOpenCreateProject={() => setIsCreateProjectOpen(true)}
              onOpenAssistant={() => setIsAssistantOpen(true)}
            />
          )}
          {activeTab === 'projects' && (
            <ProjectsPage
              onOpenCreateModal={() => setIsCreateProjectOpen(true)}
              onOpenWizard={() => setIsWizardOpen(true)}
              onSelectProject={setActiveTab}
            />
          )}
          {activeTab === 'towers' && <TowersPage />}
          {activeTab === 'inventory' && <UnitInventoryPage />}
          {activeTab === 'sales' && <SalesCustomersPage />}
          {activeTab === 'tasks' && <Tasks />}
          {activeTab === 'materials' && <Materials />}
          {activeTab === 'workforce' && <Workforce />}
          {activeTab === 'stakeholders' && <Stakeholders />}
          {activeTab === 'finance' && <Finance />}
          {activeTab === 'documents' && <Documents />}
          {activeTab === 'daily-reports' && <DailyReports />}
          {activeTab === 'cameras' && <CameraHub />}
          {activeTab === 'safety' && <SafetyDashboard />}
          {activeTab === 'ai-insights' && <AIInsightsPage />}
          {activeTab === 'reports' && <ReportsExport />}
          {activeTab === 'team' && <TeamManagementPage />}
          {activeTab === 'company-settings' && <CompanyProfileSettingsPage />}
        </main>
      </div>

      {/* Global Search Modal */}
      <GlobalSearchModal
        isOpen={isSearchOpen}
        onClose={() => setIsSearchOpen(false)}
        onNavigate={setActiveTab}
      />

      {/* AI Assistant Drawer */}
      <AIAssistantDrawer
        isOpen={isAssistantOpen}
        onClose={() => setIsAssistantOpen(false)}
      />

      {/* Create Project Modal */}
      <CreateFirstProjectModal
        isOpen={isCreateProjectOpen}
        onClose={() => setIsCreateProjectOpen(false)}
        onProjectCreated={() => {
          setIsCreateProjectOpen(false);
          setIsWizardOpen(true);
        }}
      />

      {/* 9-Step Project Wizard Modal */}
      <ProjectWizardModal
        isOpen={isWizardOpen}
        onClose={() => setIsWizardOpen(false)}
      />
    </div>
  );
};

export function App() {
  return (
    <BuilderDataProvider>
      <MainAppContent />
    </BuilderDataProvider>
  );
}

export default App;
'''

with open("frontend/src/components/layout/Navbar.tsx", "w") as f:
    f.write(navbar_code.strip() + "\n")
with open("frontend/src/components/layout/Sidebar.tsx", "w") as f:
    f.write(sidebar_code.strip() + "\n")
with open("frontend/src/App.tsx", "w") as f:
    f.write(app_code.strip() + "\n")

print("Mobile navigation and drawer successfully integrated!")
