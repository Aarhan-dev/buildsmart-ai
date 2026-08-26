import os
from pathlib import Path

def write(filepath, content):
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"Wrote {filepath}")

# 1. src/components/layout/Navbar.tsx
write("frontend/src/components/layout/Navbar.tsx", '''
import React from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { 
  Building2, Search, Sparkles, Plus, FolderKanban, 
  Layers, CheckCircle2, ChevronDown
} from 'lucide-react';
import { formatINR } from '../../utils/formatters';

interface NavbarProps {
  onOpenSearch: () => void;
  onOpenAssistant: () => void;
  onOpenCreateProject: () => void;
  onOpenWizard: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({ 
  onOpenSearch, 
  onOpenAssistant, 
  onOpenCreateProject,
  onOpenWizard 
}) => {
  const { company, projects, selectedProject, setSelectedProject, metrics } = useBuilderData();

  return (
    <header className="h-16 border-b border-slate-800 bg-slate-950/80 backdrop-blur-md px-6 flex items-center justify-between sticky top-0 z-30">
      {/* Left: Company & Project Selector */}
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/20">
            <Building2 className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-sm font-black text-white tracking-tight leading-tight flex items-center gap-1.5">
              <span>{company?.name || 'BuildSmart'}</span>
              <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-400 font-bold font-mono">PRO</span>
            </h1>
            <p className="text-[10px] text-slate-400">Construction & Real-Estate Platform</p>
          </div>
        </div>

        {/* Project Selector Dropdown */}
        {projects.length > 0 && (
          <div className="hidden md:flex items-center gap-2 pl-4 border-l border-slate-800">
            <FolderKanban className="h-4 w-4 text-amber-400" />
            <select
              value={selectedProject?.id || ''}
              onChange={(e) => {
                const p = projects.find(proj => proj.id === e.target.value);
                setSelectedProject(p || null);
              }}
              className="bg-slate-900 border border-slate-800 rounded-xl px-3 py-1.5 text-xs font-bold text-slate-200 focus:border-amber-500 focus:outline-none cursor-pointer max-w-[220px] truncate"
            >
              {projects.map(p => (
                <option key={p.id} value={p.id}>{p.name} ({p.project_code})</option>
              ))}
            </select>

            {selectedProject && (
              <button
                onClick={onOpenWizard}
                className="px-2.5 py-1 rounded-lg bg-slate-900 hover:bg-slate-800 text-[11px] font-bold text-amber-400 border border-slate-800 flex items-center gap-1"
                title="Open Setup Wizard"
              >
                <span>Wizard ({selectedProject.setup_completed_steps || 1}/9)</span>
              </button>
            )}
          </div>
        )}
      </div>

      {/* Right: Actions */}
      <div className="flex items-center gap-3 text-xs">
        {/* Search */}
        <button
          onClick={onOpenSearch}
          className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-slate-400 hover:text-slate-200 border border-slate-800 transition"
        >
          <Search className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">Search records...</span>
          <kbd className="hidden sm:inline-block px-1.5 py-0.5 rounded bg-slate-950 border border-slate-800 text-[10px] font-mono text-slate-500">⌘K</kbd>
        </button>

        {/* Create Project CTA */}
        <button
          onClick={onOpenCreateProject}
          className="hidden sm:flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-amber-400 font-bold border border-slate-800 transition"
        >
          <Plus className="h-3.5 w-3.5" />
          <span>New Project</span>
        </button>

        {/* AI Assistant Button */}
        <button
          onClick={onOpenAssistant}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/20 hover:brightness-110 active:scale-95 transition"
        >
          <Sparkles className="h-3.5 w-3.5" />
          <span>AI Assistant</span>
        </button>
      </div>
    </header>
  );
};
''')

# 2. src/components/layout/Sidebar.tsx
write("frontend/src/components/layout/Sidebar.tsx", '''
import React from 'react';
import { 
  LayoutDashboard, Building, Building2, ShoppingBag, 
  HardHat, Layers, Users, DollarSign, Calendar, 
  Video, ShieldAlert, Sparkles, Printer, FolderKanban
} from 'lucide-react';

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ activeTab, setActiveTab }) => {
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
    { id: 'daily-reports', label: 'Daily Site Logs', icon: Calendar },
    { id: 'cameras', label: 'Site AI Cameras', icon: Video },
    { id: 'safety', label: 'Safety & Incidents', icon: ShieldAlert },
    { id: 'ai-insights', label: 'AI Intelligence', icon: Sparkles },
    { id: 'reports', label: 'Export / Print Audit', icon: Printer },
  ];

  return (
    <aside className="w-64 border-r border-slate-800 bg-slate-950 flex flex-col justify-between shrink-0 select-none">
      <div className="p-3 space-y-1 overflow-y-auto">
        <div className="px-3 py-2 text-[10px] font-bold text-slate-400 uppercase tracking-wider">
          Operations & Inventory
        </div>
        {menuItems.map(item => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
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

      {/* Footer Info */}
      <div className="p-4 border-t border-slate-800/80 bg-slate-950 text-[10px] text-slate-400">
        <div className="font-bold text-slate-300">BuildSmart AI Platform</div>
        <div>Indian Builder Edition • v2.0</div>
      </div>
    </aside>
  );
};
''')

# 3. src/components/common/GlobalSearchModal.tsx
write("frontend/src/components/common/GlobalSearchModal.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Search, X, Building, Building2, User, HardHat, Layers, DollarSign, FolderKanban } from 'lucide-react';
import { formatINR } from '../../utils/formatters';

interface GlobalSearchModalProps {
  isOpen: boolean;
  onClose: () => void;
  onNavigate: (tab: string) => void;
}

export const GlobalSearchModal: React.FC<GlobalSearchModalProps> = ({ isOpen, onClose, onNavigate }) => {
  const { projects, towers, units, customers, workers, contractors, materials, tasks, expenses } = useBuilderData();
  const [query, setQuery] = useState('');

  if (!isOpen) return null;

  const q = query.toLowerCase().trim();

  const matchedProjects = q ? projects.filter(p => p.name.toLowerCase().includes(q) || p.project_code.toLowerCase().includes(q)) : [];
  const matchedTowers = q ? towers.filter(t => t.name.toLowerCase().includes(q)) : [];
  const matchedUnits = q ? units.filter(u => u.flat_no.toLowerCase().includes(q) || u.bhk.toLowerCase().includes(q)) : [];
  const matchedCustomers = q ? customers.filter(c => c.name.toLowerCase().includes(q) || c.phone.includes(q)) : [];
  const matchedWorkers = q ? workers.filter(w => w.name.toLowerCase().includes(q) || w.role.toLowerCase().includes(q)) : [];
  const matchedContractors = q ? contractors.filter(c => c.name.toLowerCase().includes(q) || c.category.toLowerCase().includes(q)) : [];
  const matchedMaterials = q ? materials.filter(m => m.name.toLowerCase().includes(q)) : [];
  const matchedTasks = q ? tasks.filter(t => t.name.toLowerCase().includes(q)) : [];

  const totalResults = matchedProjects.length + matchedTowers.length + matchedUnits.length + matchedCustomers.length + matchedWorkers.length + matchedContractors.length + matchedMaterials.length + matchedTasks.length;

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center bg-black/80 backdrop-blur-sm p-4 pt-20">
      <div className="w-full max-w-2xl rounded-3xl border border-slate-800 bg-slate-900 shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        {/* Search Bar */}
        <div className="p-4 border-b border-slate-800 flex items-center gap-3">
          <Search className="h-5 w-5 text-amber-400" />
          <input
            autoFocus
            type="text"
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder="Search projects, towers, flats, customers, workforce, contractors..."
            className="w-full bg-transparent text-sm text-slate-100 placeholder-slate-500 focus:outline-none"
          />
          <button onClick={onClose} className="p-1 text-slate-500 hover:text-white"><X className="h-5 w-5" /></button>
        </div>

        {/* Results List */}
        <div className="max-h-96 overflow-y-auto p-4 space-y-4 text-xs">
          {!q && (
            <div className="text-center py-8 text-slate-500">
              Type to search across your registered construction and real-estate records.
            </div>
          )}

          {q && totalResults === 0 && (
            <div className="text-center py-8 text-slate-500">
              No matching records found for "{query}".
            </div>
          )}

          {matchedProjects.length > 0 && (
            <div className="space-y-1">
              <span className="text-[10px] font-bold text-amber-400 uppercase">Projects</span>
              {matchedProjects.map(p => (
                <div key={p.id} onClick={() => { onNavigate('projects'); onClose(); }} className="p-2.5 rounded-xl bg-slate-950 border border-slate-800/80 hover:border-amber-500 cursor-pointer flex justify-between">
                  <span className="font-bold text-white">{p.name} ({p.project_code})</span>
                  <span className="text-slate-400">{p.location}</span>
                </div>
              ))}
            </div>
          )}

          {matchedUnits.length > 0 && (
            <div className="space-y-1">
              <span className="text-[10px] font-bold text-blue-400 uppercase">Flats / Inventory</span>
              {matchedUnits.map(u => (
                <div key={u.id} onClick={() => { onNavigate('inventory'); onClose(); }} className="p-2.5 rounded-xl bg-slate-950 border border-slate-800/80 hover:border-blue-500 cursor-pointer flex justify-between">
                  <span className="font-bold text-white">{u.flat_no} • {u.bhk}</span>
                  <span className="text-emerald-400 font-mono">{formatINR(u.total_price)}</span>
                </div>
              ))}
            </div>
          )}

          {matchedCustomers.length > 0 && (
            <div className="space-y-1">
              <span className="text-[10px] font-bold text-emerald-400 uppercase">Customers & Bookings</span>
              {matchedCustomers.map(c => (
                <div key={c.id} onClick={() => { onNavigate('sales'); onClose(); }} className="p-2.5 rounded-xl bg-slate-950 border border-slate-800/80 hover:border-emerald-500 cursor-pointer flex justify-between">
                  <span className="font-bold text-white">{c.name}</span>
                  <span className="text-slate-400">{c.phone}</span>
                </div>
              ))}
            </div>
          )}

          {matchedWorkers.length > 0 && (
            <div className="space-y-1">
              <span className="text-[10px] font-bold text-purple-400 uppercase">Workforce</span>
              {matchedWorkers.map(w => (
                <div key={w.id} onClick={() => { onNavigate('workforce'); onClose(); }} className="p-2.5 rounded-xl bg-slate-950 border border-slate-800/80 hover:border-purple-500 cursor-pointer flex justify-between">
                  <span className="font-bold text-white">{w.name} ({w.role})</span>
                  <span className="text-slate-400 font-mono">{w.worker_code}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
''')

# 4. src/components/ai/AIAssistantDrawer.tsx
write("frontend/src/components/ai/AIAssistantDrawer.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Sparkles, X, Send, Bot, User, CheckCircle2 } from 'lucide-react';
import { formatINR } from '../../utils/formatters';

interface AIAssistantDrawerProps {
  isOpen: boolean;
  onClose: () => void;
}

export const AIAssistantDrawer: React.FC<AIAssistantDrawerProps> = ({ isOpen, onClose }) => {
  const { company, selectedProject, projects, metrics, towers, units, customers, materials, tasks, expenses } = useBuilderData();
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState<Array<{ sender: 'user' | 'ai'; text: string }>>([
    {
      sender: 'ai',
      text: `Hello! I am your BuildSmart AI Assistant. Ask me anything about your construction progress, flat sales inventory, budget burn rate, or workforce attendance.`
    }
  ]);

  if (!isOpen) return null;

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userText = input.trim();
    setInput('');
    setMessages(prev => [...prev, { sender: 'user', text: userText }]);

    // Database grounded answer generator based on live builder data
    setTimeout(() => {
      let reply = '';
      const q = userText.toLowerCase();

      if (q.includes('project') || q.includes('status')) {
        reply = `You have ${projects.length} registered project(s). Currently viewing **${selectedProject?.name || 'All Projects'}** with budget of ${formatINR(metrics.totalBudget)}. Overall construction progress is at **${metrics.overallProgressPct}%**.`;
      } else if (q.includes('flat') || q.includes('unit') || q.includes('inventory') || q.includes('available')) {
        reply = `**Inventory Breakdown**: Total Units: **${metrics.totalUnits}**, Available: **${metrics.availableUnits}**, Booked: **${metrics.bookedUnits}**, Sold: **${metrics.soldUnits}**. Total locked agreement value is **${formatINR(metrics.agreementValue)}**.`;
      } else if (q.includes('sale') || q.includes('collect') || q.includes('outstanding') || q.includes('due') || q.includes('money')) {
        reply = `**Sales & Collections**: Total Agreement Value: **${formatINR(metrics.agreementValue)}**, Amount Collected to date: **${formatINR(metrics.collectedAmount)}**, Remaining Outstanding Balance: **${formatINR(metrics.outstandingAmount)}**.`;
      } else if (q.includes('budget') || q.includes('expense') || q.includes('spent')) {
        reply = `**Financial Overview**: Allocated Baseline Budget: **${formatINR(metrics.totalBudget)}**, Total Expenses Recorded: **${formatINR(metrics.totalSpent)}**, Remaining Unspent Balance: **${formatINR(metrics.remainingBudget)}**.`;
      } else if (q.includes('worker') || q.includes('labour') || q.includes('manpower')) {
        reply = `**Workforce**: There are **${metrics.activeWorkersCount} workers currently present on site** out of ${metrics.totalWorkersCount} total registered workers.`;
      } else if (q.includes('material') || q.includes('stock') || q.includes('cement')) {
        const low = materials.filter(m => m.current_stock < m.min_stock_level);
        reply = `**Material Stock**: Tracking ${materials.length} raw materials. ${low.length > 0 ? `⚠️ **${low.length} material(s) below minimum buffer threshold**: ${low.map(m => m.name).join(', ')}.` : '✅ All stock levels are within safe operating buffers.'}`;
      } else {
        reply = `For **${selectedProject?.name || 'your projects'}**: We have ${metrics.totalUnits} flats (${metrics.availableUnits} available), ${formatINR(metrics.totalSpent)} expenses recorded against ${formatINR(metrics.totalBudget)} budget, and ${metrics.activeWorkersCount} active workers on site.`;
      }

      setMessages(prev => [...prev, { sender: 'ai', text: reply }]);
    }, 300);
  };

  return (
    <div className="fixed inset-y-0 right-0 z-50 w-full sm:w-96 bg-slate-950 border-l border-slate-800 shadow-2xl flex flex-col justify-between animate-in slide-in-from-right duration-200">
      {/* Header */}
      <div className="p-4 border-b border-slate-800 flex items-center justify-between bg-slate-900/50">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-500 text-slate-950 font-bold">
            <Sparkles className="h-4 w-4" />
          </div>
          <div>
            <h3 className="font-bold text-white text-sm">BuildSmart AI Assistant</h3>
            <p className="text-[10px] text-emerald-400 flex items-center gap-1">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" /> Live Grounded Data
            </p>
          </div>
        </div>
        <button onClick={onClose} className="p-1 text-slate-500 hover:text-white"><X className="h-5 w-5" /></button>
      </div>

      {/* Message Chat Body */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4 text-xs">
        {messages.map((msg, idx) => (
          <div key={idx} className={`flex gap-2.5 ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
            {msg.sender === 'ai' && (
              <div className="h-6 w-6 rounded-lg bg-amber-500/10 text-amber-400 flex items-center justify-center shrink-0">
                <Bot className="h-3.5 w-3.5" />
              </div>
            )}
            <div className={`p-3 rounded-2xl max-w-[85%] leading-relaxed ${
              msg.sender === 'user' ? 'bg-amber-500 text-slate-950 font-medium' : 'bg-slate-900 border border-slate-800 text-slate-200'
            }`}>
              {msg.text}
            </div>
          </div>
        ))}
      </div>

      {/* Input Box */}
      <form onSubmit={handleSend} className="p-3 border-t border-slate-800 bg-slate-900/50 flex gap-2">
        <input
          type="text"
          value={input}
          onChange={e => setInput(e.target.value)}
          placeholder="Ask: 'How many flats available?', 'Sales collections'..."
          className="flex-1 rounded-xl bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
        />
        <button
          type="submit"
          className="p-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 shrink-0"
        >
          <Send className="h-4 w-4" />
        </button>
      </form>
    </div>
  );
};
''')

# 5. src/App.tsx
write("frontend/src/App.tsx", '''
import React, { useState, useEffect } from 'react';
import { BuilderDataProvider, useBuilderData } from './context/BuilderDataContext';
import { Navbar } from './components/layout/Navbar';
import { Sidebar } from './components/layout/Sidebar';
import { GlobalSearchModal } from './components/common/GlobalSearchModal';
import { AIAssistantDrawer } from './components/ai/AIAssistantDrawer';
import { CompanySetupModal } from './components/onboarding/CompanySetupModal';
import { CreateFirstProjectModal } from './components/onboarding/CreateFirstProjectModal';
import { ProjectWizardModal } from './components/onboarding/ProjectWizardModal';

// Pages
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
import { DailyReports } from './pages/DailyReports';
import { CameraHub } from './pages/CameraHub';
import { SafetyDashboard } from './pages/SafetyDashboard';
import { AIInsightsPage } from './pages/AIInsightsPage';
import { ReportsExport } from './pages/ReportsExport';

const MainAppContent: React.FC = () => {
  const { company, projects, selectedProject } = useBuilderData();
  const [activeTab, setActiveTab] = useState('dashboard');
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [isAssistantOpen, setIsAssistantOpen] = useState(false);
  const [isCreateProjectOpen, setIsCreateProjectOpen] = useState(false);
  const [isWizardOpen, setIsWizardOpen] = useState(false);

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

  // Show Step 1 Company Onboarding if no company setup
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
      />

      {/* Main Workspace */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Sidebar */}
        <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />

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
          {activeTab === 'daily-reports' && <DailyReports />}
          {activeTab === 'cameras' && <CameraHub />}
          {activeTab === 'safety' && <SafetyDashboard />}
          {activeTab === 'ai-insights' && <AIInsightsPage />}
          {activeTab === 'reports' && <ReportsExport />}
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
''')

print("Step 5: Layout, Search, AI Assistant, and App root completed.")
