import os
from pathlib import Path

def write(filepath, content):
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"Wrote {filepath}")

# 1. src/context/AuthContext.tsx
write("frontend/src/context/AuthContext.tsx", '''
import React, { createContext, useContext, useState, useEffect } from 'react';
import { User } from '../types';
import api from '../services/api';

interface AuthContextType {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (email: string, pass: string) => Promise<void>;
  switchRoleDemo: (role: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(() => {
    const saved = localStorage.getItem('buildsmart_user');
    return saved ? JSON.parse(saved) : null;
  });
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('buildsmart_token'));
  const [loading, setLoading] = useState(false);

  const login = async (email: string, pass: string) => {
    setLoading(true);
    try {
      const res = await api.post('/auth/login', { email, password: pass });
      const { access_token, user } = res.data;
      setToken(access_token);
      setUser(user);
      localStorage.setItem('buildsmart_token', access_token);
      localStorage.setItem('buildsmart_user', JSON.stringify(user));
    } finally {
      setLoading(false);
    }
  };

  const switchRoleDemo = async (role: string) => {
    const emailMap: Record<string, string> = {
      builder: 'builder@buildsmart.ai',
      pm: 'pm@buildsmart.ai',
      site_engineer: 'engineer@buildsmart.ai',
      contractor: 'contractor@buildsmart.ai',
      worker: 'worker@buildsmart.ai',
      admin: 'admin@buildsmart.ai',
    };
    const passMap: Record<string, string> = {
      builder: 'builder123',
      pm: 'pm123',
      site_engineer: 'engineer123',
      contractor: 'contractor123',
      worker: 'worker123',
      admin: 'admin123',
    };
    const targetEmail = emailMap[role] || 'builder@buildsmart.ai';
    const targetPass = passMap[role] || 'builder123';
    await login(targetEmail, targetPass);
  };

  const logout = () => {
    setUser(null);
    setToken(null);
    localStorage.removeItem('buildsmart_token');
    localStorage.removeItem('buildsmart_user');
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, switchRoleDemo, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within AuthProvider');
  return context;
};
''')

# 2. src/context/ProjectContext.tsx
write("frontend/src/context/ProjectContext.tsx", '''
import React, { createContext, useContext, useState, useEffect } from 'react';
import { Project } from '../types';
import api from '../services/api';

interface ProjectContextType {
  projects: Project[];
  selectedProject: Project | null;
  setSelectedProject: (p: Project | null) => void;
  refreshProjects: () => Promise<void>;
  loading: boolean;
}

const ProjectContext = createContext<ProjectContextType | undefined>(undefined);

export const ProjectProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProject, setSelectedProject] = useState<Project | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshProjects = async () => {
    try {
      setLoading(true);
      const res = await api.get('/projects');
      setProjects(res.data);
      if (res.data.length > 0 && !selectedProject) {
        setSelectedProject(res.data[0]);
      }
    } catch (err) {
      console.error("Failed to load projects", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshProjects();
  }, []);

  return (
    <ProjectContext.Provider value={{ projects, selectedProject, setSelectedProject, refreshProjects, loading }}>
      {children}
    </ProjectContext.Provider>
  );
};

export const useProject = () => {
  const context = useContext(ProjectContext);
  if (!context) throw new Error('useProject must be used within ProjectProvider');
  return context;
};
''')

# 3. src/components/layout/Navbar.tsx
write("frontend/src/components/layout/Navbar.tsx", '''
import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useProject } from '../../context/ProjectContext';
import { 
  Building2, Search, Bell, Sparkles, User, LogOut, ChevronDown, 
  ShieldCheck, AlertTriangle, CheckCircle, ExternalLink, HardHat
} from 'lucide-react';
import api from '../../services/api';
import { NotificationItem } from '../../types';

interface NavbarProps {
  onOpenAssistant: () => void;
  onOpenGlobalSearch: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({ onOpenAssistant, onOpenGlobalSearch }) => {
  const { user, switchRoleDemo, logout } = useAuth();
  const { projects, selectedProject, setSelectedProject } = useProject();
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [showNotifs, setShowNotifs] = useState(false);
  const [showRoleMenu, setShowRoleMenu] = useState(false);

  const fetchNotifs = async () => {
    try {
      const res = await api.get('/intelligence/notifications');
      setNotifications(res.data);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchNotifs();
    const interval = setInterval(fetchNotifs, 15000);
    return () => clearInterval(interval);
  }, []);

  const unreadCount = notifications.filter(n => !n.is_read).length;

  const markRead = async (id: number) => {
    try {
      await api.put(`/intelligence/notifications/${id}/read`);
      setNotifications(prev => prev.map(n => n.id === id ? { ...n, is_read: true } : n));
    } catch (e) {
      console.error(e);
    }
  };

  const roleLabels: Record<string, { title: string; color: string }> = {
    builder: { title: 'Builder / Owner', color: 'bg-amber-500/20 text-amber-300 border-amber-500/30' },
    pm: { title: 'Project Manager', color: 'bg-blue-500/20 text-blue-300 border-blue-500/30' },
    site_engineer: { title: 'Site Engineer', color: 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30' },
    contractor: { title: 'Contractor', color: 'bg-purple-500/20 text-purple-300 border-purple-500/30' },
    worker: { title: 'Worker', color: 'bg-cyan-500/20 text-cyan-300 border-cyan-500/30' },
    admin: { title: 'System Admin', color: 'bg-rose-500/20 text-rose-300 border-rose-500/30' },
  };

  const currentRole = roleLabels[user?.role || 'builder'] || roleLabels.builder;

  return (
    <header className="sticky top-0 z-30 flex h-16 w-full items-center justify-between border-b border-slate-800 bg-slate-900/90 px-4 backdrop-blur-md lg:px-6">
      {/* Brand & Project Selector */}
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/20">
            <HardHat className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-base font-bold tracking-tight text-white flex items-center gap-1.5">
              BuildSmart <span className="text-amber-400 text-xs px-1.5 py-0.5 rounded bg-amber-500/10 border border-amber-500/20">AI</span>
            </h1>
          </div>
        </div>

        {/* Global Project Switcher Dropdown */}
        <div className="relative hidden md:block">
          <select 
            value={selectedProject?.id || ''}
            onChange={(e) => {
              const val = e.target.value;
              if (val === 'all') {
                setSelectedProject(null);
              } else {
                const found = projects.find(p => p.id === Number(val));
                if (found) setSelectedProject(found);
              }
            }}
            className="h-9 rounded-lg border border-slate-700 bg-slate-800/80 px-3 pr-8 text-xs font-medium text-slate-200 focus:border-amber-500 focus:outline-none focus:ring-1 focus:ring-amber-500 cursor-pointer"
          >
            <option value="all">🏢 All Projects (Portfolio View)</option>
            {projects.map(p => (
              <option key={p.id} value={p.id}>
                📍 {p.name} ({p.project_code})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Center Search Trigger */}
      <div className="flex-1 max-w-md mx-4 hidden lg:block">
        <button 
          onClick={onOpenGlobalSearch}
          className="w-full flex items-center justify-between px-3 py-1.5 rounded-lg bg-slate-800/60 border border-slate-700/80 text-xs text-slate-400 hover:text-slate-200 hover:border-slate-600 transition shadow-inner"
        >
          <span className="flex items-center gap-2">
            <Search className="h-3.5 w-3.5 text-slate-400" />
            <span>Search projects, workers, tasks, inventory, incidents...</span>
          </span>
          <kbd className="px-1.5 py-0.5 rounded bg-slate-900 border border-slate-700 text-[10px] text-slate-400">⌘K</kbd>
        </button>
      </div>

      {/* Right Action Icons & Role Switcher */}
      <div className="flex items-center gap-3">
        {/* AI Assistant Button */}
        <button 
          onClick={onOpenAssistant}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-gradient-to-r from-amber-500 to-orange-500 text-slate-950 font-semibold text-xs shadow-md shadow-amber-500/20 hover:brightness-110 active:scale-95 transition"
        >
          <Sparkles className="h-4 w-4" />
          <span className="hidden sm:inline">AI Builder Assistant</span>
        </button>

        {/* Notifications Popover */}
        <div className="relative">
          <button 
            onClick={() => setShowNotifs(!showNotifs)}
            className="relative p-2 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800 transition"
          >
            <Bell className="h-4 w-4" />
            {unreadCount > 0 && (
              <span className="absolute top-1 right-1 flex h-4 w-4 items-center justify-center rounded-full bg-rose-500 text-[10px] font-bold text-white ring-2 ring-slate-900">
                {unreadCount}
              </span>
            )}
          </button>

          {showNotifs && (
            <div className="absolute right-0 mt-2 w-80 sm:w-96 rounded-xl border border-slate-800 bg-slate-900 p-3 shadow-2xl z-50 animate-in fade-in slide-in-from-top-2">
              <div className="flex items-center justify-between pb-2 border-b border-slate-800 mb-2">
                <span className="text-xs font-bold text-slate-200">Alerts & Notifications</span>
                <span className="text-[10px] text-slate-400">{unreadCount} unread</span>
              </div>
              <div className="max-h-72 overflow-y-auto space-y-2">
                {notifications.length === 0 ? (
                  <p className="text-xs text-slate-500 text-center py-4">No notifications</p>
                ) : (
                  notifications.map(n => (
                    <div 
                      key={n.id} 
                      onClick={() => markRead(n.id)}
                      className={`p-2.5 rounded-lg border text-xs cursor-pointer transition ${
                        n.is_read 
                          ? 'border-slate-800/60 bg-slate-900/40 text-slate-400' 
                          : 'border-amber-500/30 bg-amber-500/5 text-slate-200'
                      }`}
                    >
                      <div className="flex items-center justify-between font-semibold">
                        <span className="flex items-center gap-1.5">
                          {n.priority === 'high' ? (
                            <AlertTriangle className="h-3.5 w-3.5 text-rose-400" />
                          ) : (
                            <CheckCircle className="h-3.5 w-3.5 text-amber-400" />
                          )}
                          {n.title}
                        </span>
                        {!n.is_read && <span className="h-1.5 w-1.5 rounded-full bg-amber-400"></span>}
                      </div>
                      <p className="mt-1 text-[11px] text-slate-300 leading-snug">{n.message}</p>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>

        {/* Role Demo Switcher */}
        <div className="relative">
          <button 
            onClick={() => setShowRoleMenu(!showRoleMenu)}
            className={`flex items-center gap-2 px-2.5 py-1.5 rounded-lg border text-xs font-medium transition ${currentRole.color}`}
          >
            <span>{currentRole.title}</span>
            <ChevronDown className="h-3.5 w-3.5" />
          </button>

          {showRoleMenu && (
            <div className="absolute right-0 mt-2 w-52 rounded-xl border border-slate-800 bg-slate-900 p-2 shadow-2xl z-50 space-y-1 text-xs">
              <div className="px-2 py-1 text-[10px] font-semibold text-slate-400 uppercase tracking-wider">
                Switch Role (Demo)
              </div>
              {[
                { key: 'builder', label: 'Builder / Owner' },
                { key: 'pm', label: 'Project Manager' },
                { key: 'site_engineer', label: 'Site Engineer' },
                { key: 'contractor', label: 'Contractor' },
                { key: 'worker', label: 'Worker' },
                { key: 'admin', label: 'System Admin' },
              ].map(r => (
                <button 
                  key={r.key}
                  onClick={() => {
                    switchRoleDemo(r.key);
                    setShowRoleMenu(false);
                  }}
                  className={`w-full text-left px-2.5 py-1.5 rounded-md hover:bg-slate-800 transition flex items-center justify-between ${
                    user?.role === r.key ? 'text-amber-400 font-bold bg-amber-500/10' : 'text-slate-300'
                  }`}
                >
                  {r.label}
                  {user?.role === r.key && <span className="text-[10px]">✓</span>}
                </button>
              ))}
              <div className="border-t border-slate-800 my-1"></div>
              <button 
                onClick={logout}
                className="w-full text-left px-2.5 py-1.5 rounded-md text-rose-400 hover:bg-rose-500/10 transition flex items-center gap-1.5"
              >
                <LogOut className="h-3.5 w-3.5" /> Logout
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};
''')

# 4. src/components/layout/Sidebar.tsx
write("frontend/src/components/layout/Sidebar.tsx", '''
import React from 'react';
import { 
  LayoutDashboard, FolderKanban, CheckSquare, ShieldAlert, Video, 
  Users, Layers, DollarSign, FileText, ClipboardList, Sparkles, 
  FileSpreadsheet, Settings, Building, HardHat
} from 'lucide-react';

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  role?: string;
}

export const Sidebar: React.FC<SidebarProps> = ({ activeTab, setActiveTab, role = 'builder' }) => {
  const menuItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard, roles: ['builder', 'pm', 'site_engineer', 'contractor', 'worker', 'admin'] },
    { id: 'projects', label: 'Projects', icon: FolderKanban, roles: ['builder', 'pm', 'site_engineer', 'contractor', 'admin'] },
    { id: 'tasks', label: 'Tasks & Gantt', icon: CheckSquare, roles: ['builder', 'pm', 'site_engineer', 'contractor', 'worker', 'admin'] },
    { id: 'monitoring', label: 'AI Site Cameras', icon: Video, badge: 'LIVE', roles: ['builder', 'pm', 'site_engineer', 'admin'] },
    { id: 'safety', label: 'Safety & PPE', icon: ShieldAlert, roles: ['builder', 'pm', 'site_engineer', 'admin'] },
    { id: 'workforce', label: 'Labour & Workforce', icon: Users, roles: ['builder', 'pm', 'site_engineer', 'admin'] },
    { id: 'materials', label: 'Materials & Stock', icon: Layers, roles: ['builder', 'pm', 'site_engineer', 'contractor', 'admin'] },
    { id: 'stakeholders', label: 'Vendors & Subs', icon: Building, roles: ['builder', 'pm', 'admin'] },
    { id: 'finance', label: 'Finance & Costs', icon: DollarSign, roles: ['builder', 'pm', 'admin'] },
    { id: 'daily-reports', label: 'Daily Site Logs', icon: ClipboardList, roles: ['builder', 'pm', 'site_engineer', 'admin'] },
    { id: 'documents', label: 'Documents & Plans', icon: FileText, roles: ['builder', 'pm', 'site_engineer', 'contractor', 'admin'] },
    { id: 'insights', label: 'AI Insights', icon: Sparkles, badge: 'AI', roles: ['builder', 'pm', 'site_engineer', 'admin'] },
    { id: 'reports-export', label: 'Executive Reports', icon: FileSpreadsheet, roles: ['builder', 'pm', 'site_engineer', 'admin'] },
  ];

  const filteredItems = menuItems.filter(item => item.roles.includes(role));

  return (
    <aside className="w-64 border-r border-slate-800 bg-slate-900/60 p-4 flex flex-col justify-between hidden md:flex min-h-[calc(100vh-4rem)]">
      <div className="space-y-1">
        <div className="px-3 py-2 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
          Main Navigation
        </div>
        {filteredItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium transition ${
                isActive 
                  ? 'bg-amber-500 text-slate-950 font-bold shadow-md shadow-amber-500/20' 
                  : 'text-slate-400 hover:text-slate-100 hover:bg-slate-800/80'
              }`}
            >
              <div className="flex items-center gap-2.5">
                <Icon className={`h-4 w-4 ${isActive ? 'text-slate-950' : 'text-slate-400'}`} />
                <span>{item.label}</span>
              </div>
              {item.badge && (
                <span className={`text-[9px] font-bold px-1.5 py-0.5 rounded ${
                  isActive ? 'bg-slate-950 text-amber-400' : 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                }`}>
                  {item.badge}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Bottom Status Card */}
      <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-3 text-xs">
        <div className="flex items-center justify-between text-slate-400 mb-1.5">
          <span className="text-[11px] font-semibold text-slate-300 flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse"></span>
            AI Vision Engine
          </span>
          <span className="text-[10px] text-emerald-400 font-bold">ONLINE</span>
        </div>
        <p className="text-[10px] text-slate-500 leading-tight">
          PPE detection & restricted zone ray-casting active on 4 camera streams.
        </p>
      </div>
    </aside>
  );
};
''')

# 5. src/components/ai/AIAssistantDrawer.tsx
write("frontend/src/components/ai/AIAssistantDrawer.tsx", '''
import React, { useState, useEffect, useRef } from 'react';
import { Sparkles, X, Send, Bot, User, HardHat, AlertCircle, ArrowRight } from 'lucide-react';
import api from '../../services/api';
import { useProject } from '../../context/ProjectContext';

interface AIAssistantDrawerProps {
  isOpen: boolean;
  onClose: () => void;
}

interface Message {
  role: 'user' | 'assistant';
  content: string;
  category?: string;
  suggested_actions?: string[];
  timestamp: string;
}

export const AIAssistantDrawer: React.FC<AIAssistantDrawerProps> = ({ isOpen, onClose }) => {
  const { selectedProject } = useProject();
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      content: "Hello! I'm **BuildSmart AI Assistant**. I have live access to your construction database (budgets, schedules, materials, workforce, safety incidents, and cameras).\\n\\nHow can I help you today?",
      suggested_actions: [
        "What is the status of my projects?",
        "How much have we spent so far?",
        "Which materials are running low?",
        "Show safety violations & PPE compliance"
      ],
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (isOpen) {
      bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isOpen]);

  const handleSend = async (queryText?: string) => {
    const textToSend = queryText || input;
    if (!textToSend.trim() || loading) return;

    const userMsg: Message = {
      role: 'user',
      content: textToSend,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const res = await api.post('/intelligence/assistant', {
        query: textToSend,
        project_id: selectedProject?.id || null
      });

      const aiMsg: Message = {
        role: 'assistant',
        content: res.data.answer,
        category: res.data.category,
        suggested_actions: res.data.suggested_actions,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      };
      setMessages(prev => [...prev, aiMsg]);
    } catch (err) {
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: "⚠️ Unable to query construction database right now. Please try again.",
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-y-0 right-0 z-50 w-full sm:w-[460px] bg-slate-900 border-l border-slate-800 shadow-2xl flex flex-col animate-in slide-in-from-right duration-300">
      {/* Header */}
      <div className="flex items-center justify-between px-5 py-4 border-b border-slate-800 bg-slate-950/80">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-tr from-amber-500 to-orange-500 text-slate-950 font-bold shadow-md shadow-amber-500/20">
            <Sparkles className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-white flex items-center gap-2">
              BuildSmart AI Assistant
              <span className="text-[10px] font-normal px-2 py-0.5 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-emerald-400">
                DB Grounded
              </span>
            </h2>
            <p className="text-[11px] text-slate-400">
              {selectedProject ? `Context: ${selectedProject.name}` : 'Context: All Projects'}
            </p>
          </div>
        </div>
        <button 
          onClick={onClose}
          className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      {/* Chat Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4 text-xs">
        {messages.map((m, i) => (
          <div key={i} className={`flex gap-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            {m.role === 'assistant' && (
              <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-amber-500/10 border border-amber-500/30 text-amber-400 mt-0.5">
                <Bot className="h-4 w-4" />
              </div>
            )}
            <div className={`max-w-[85%] rounded-xl p-3.5 ${
              m.role === 'user' 
                ? 'bg-amber-500 text-slate-950 font-medium' 
                : 'bg-slate-800/80 border border-slate-700/60 text-slate-200 shadow-sm'
            }`}>
              <div className="whitespace-pre-line leading-relaxed text-[12px]">
                {m.content}
              </div>

              {m.suggested_actions && m.suggested_actions.length > 0 && (
                <div className="mt-3 pt-2.5 border-t border-slate-700/50 space-y-1.5">
                  <div className="text-[10px] font-semibold text-slate-400">Suggested Queries:</div>
                  <div className="flex flex-wrap gap-1.5">
                    {m.suggested_actions.map((act, idx) => (
                      <button
                        key={idx}
                        onClick={() => handleSend(act)}
                        className="text-[11px] px-2 py-1 rounded bg-slate-900/80 border border-slate-700 hover:border-amber-500/60 hover:text-amber-300 text-left transition flex items-center gap-1"
                      >
                        <span>{act}</span>
                        <ArrowRight className="h-2.5 w-2.5 text-amber-400" />
                      </button>
                    ))}
                  </div>
                </div>
              )}
              <div className={`text-[9px] mt-1 text-right ${m.role === 'user' ? 'text-slate-800' : 'text-slate-500'}`}>
                {m.timestamp}
              </div>
            </div>
            {m.role === 'user' && (
              <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-slate-800 text-slate-300 mt-0.5">
                <User className="h-4 w-4" />
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div className="flex gap-3">
            <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-amber-500/10 border border-amber-500/30 text-amber-400">
              <Bot className="h-4 w-4 animate-spin" />
            </div>
            <div className="bg-slate-800/80 rounded-xl p-3 text-xs text-slate-400 flex items-center gap-2">
              <span className="h-1.5 w-1.5 rounded-full bg-amber-400 animate-bounce"></span>
              <span className="h-1.5 w-1.5 rounded-full bg-amber-400 animate-bounce delay-150"></span>
              <span className="h-1.5 w-1.5 rounded-full bg-amber-400 animate-bounce delay-300"></span>
              <span>Querying construction database...</span>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input Form */}
      <div className="p-3 border-t border-slate-800 bg-slate-950/90">
        <form 
          onSubmit={(e) => { e.preventDefault(); handleSend(); }}
          className="flex items-center gap-2"
        >
          <input 
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about budget, schedule, PPE, stock..."
            className="flex-1 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none focus:ring-1 focus:ring-amber-500"
          />
          <button 
            type="submit"
            disabled={!input.trim() || loading}
            className="flex h-9 w-9 items-center justify-center rounded-lg bg-amber-500 text-slate-950 font-bold hover:brightness-110 disabled:opacity-40 transition"
          >
            <Send className="h-4 w-4" />
          </button>
        </form>
      </div>
    </div>
  );
};
''')

# 6. src/components/ai/CameraLiveMonitor.tsx
write("frontend/src/components/ai/CameraLiveMonitor.tsx", '''
import React, { useState, useEffect, useRef } from 'react';
import { Camera, RestrictedZone } from '../../types';
import { 
  Play, Pause, RefreshCw, AlertTriangle, ShieldCheck, ShieldAlert, 
  Maximize2, Eye, Sliders, HardHat, Sparkles
} from 'lucide-react';
import api from '../../services/api';

interface CameraLiveMonitorProps {
  camera: Camera;
  onOpenZoneEditor?: (camera: Camera) => void;
}

export const CameraLiveMonitor: React.FC<CameraLiveMonitorProps> = ({ camera, onOpenZoneEditor }) => {
  const [isPlaying, setIsPlaying] = useState(true);
  const [detectionData, setDetectionData] = useState<any>(null);
  const [zones, setZones] = useState<RestrictedZone[]>([]);
  const [analyzing, setAnalyzing] = useState(false);
  const [forceViolation, setForceViolation] = useState(false);
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const fetchZones = async () => {
    try {
      const res = await api.get(`/ai-monitoring/zones?camera_id=${camera.id}`);
      setZones(res.data);
    } catch (e) {
      console.error(e);
    }
  };

  const runDetection = async (forced = false) => {
    try {
      setAnalyzing(true);
      const res = await api.post(`/ai-monitoring/process-stream/${camera.id}?force_violation=${forced}`);
      setDetectionData(res.data);
    } catch (e) {
      console.error(e);
    } finally {
      setAnalyzing(false);
    }
  };

  useEffect(() => {
    fetchZones();
    runDetection(false);
    const interval = setInterval(() => {
      if (isPlaying) runDetection(false);
    }, 4000);
    return () => clearInterval(interval);
  }, [camera.id, isPlaying]);

  // Render bounding boxes & restricted zones on Canvas overlay
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // 1. Draw Restricted Zones
    zones.forEach(zone => {
      try {
        const coords = JSON.parse(zone.polygon_coords);
        if (coords.length >= 3) {
          ctx.beginPath();
          ctx.moveTo(coords[0][0] * canvas.width, coords[0][1] * canvas.height);
          for (let i = 1; i < coords.length; i++) {
            ctx.lineTo(coords[i][0] * canvas.width, coords[i][1] * canvas.height);
          }
          ctx.closePath();
          ctx.fillStyle = 'rgba(239, 68, 68, 0.25)';
          ctx.fill();
          ctx.lineWidth = 2;
          ctx.strokeStyle = '#ef4444';
          ctx.setLineDash([4, 4]);
          ctx.stroke();
          ctx.setLineDash([]);

          // Label
          ctx.fillStyle = '#ef4444';
          ctx.font = 'bold 10px sans-serif';
          ctx.fillText(`⚠️ ${zone.zone_name}`, coords[0][0] * canvas.width + 4, coords[0][1] * canvas.height + 14);
        }
      } catch (err) {
        console.error(err);
      }
    });

    // 2. Draw Worker Detections & PPE Indicators
    if (detectionData?.detections) {
      detectionData.detections.forEach((d: any) => {
        const [x, y, w, h] = d.bbox;
        const rx = x * canvas.width;
        const ry = y * canvas.height;
        const rw = w * canvas.width;
        const rh = h * canvas.height;

        const isCompliant = d.has_helmet && d.has_vest && !d.in_restricted_zone;
        const color = isCompliant ? '#10b981' : '#f59e0b';
        const isHazard = d.in_restricted_zone || !d.has_helmet;

        ctx.strokeStyle = isHazard ? '#ef4444' : color;
        ctx.lineWidth = 2;
        ctx.strokeRect(rx, ry, rw, rh);

        // Header Tag
        ctx.fillStyle = isHazard ? 'rgba(239, 68, 68, 0.85)' : 'rgba(16, 185, 129, 0.85)';
        ctx.fillRect(rx, ry - 18, rw, 18);

        ctx.fillStyle = '#ffffff';
        ctx.font = 'bold 9px sans-serif';
        ctx.fillText(`${d.worker_track_id} (${Math.round(d.confidence * 100)}%)`, rx + 3, ry - 5);

        // PPE Badges below
        let badgeY = ry + rh + 12;
        ctx.font = '9px sans-serif';
        
        ctx.fillStyle = d.has_helmet ? '#10b981' : '#ef4444';
        ctx.fillText(`Helmet: ${d.has_helmet ? 'YES' : 'NO'}`, rx, badgeY);

        ctx.fillStyle = d.has_vest ? '#10b981' : '#ef4444';
        ctx.fillText(`Vest: ${d.has_vest ? 'YES' : 'NO'}`, rx + 55, badgeY);
      });
    }
  }, [detectionData, zones]);

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 overflow-hidden shadow-lg flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between px-3.5 py-2.5 bg-slate-950/80 border-b border-slate-800">
        <div className="flex items-center gap-2">
          <span className={`h-2.5 w-2.5 rounded-full ${camera.status === 'online' ? 'bg-emerald-400 animate-pulse' : 'bg-rose-500'}`} />
          <span className="text-xs font-bold text-white truncate max-w-[200px]">{camera.name}</span>
          <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-400 font-mono">
            {camera.camera_code}
          </span>
        </div>
        <div className="flex items-center gap-1.5">
          {onOpenZoneEditor && (
            <button 
              onClick={() => onOpenZoneEditor(camera)}
              className="text-[10px] flex items-center gap-1 px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-amber-300 transition"
              title="Edit Restricted Zones"
            >
              <Sliders className="h-3 w-3" />
              <span>Zones ({zones.length})</span>
            </button>
          )}
          <button 
            onClick={() => runDetection(true)}
            disabled={analyzing}
            className="text-[10px] flex items-center gap-1 px-2 py-1 rounded bg-rose-500/20 text-rose-300 border border-rose-500/30 hover:bg-rose-500/30 transition"
            title="Simulate Violation Detection"
          >
            <AlertTriangle className="h-3 w-3" />
            <span>Test PPE Breach</span>
          </button>
        </div>
      </div>

      {/* Video & AI Canvas Container */}
      <div className="relative aspect-video bg-black flex items-center justify-center overflow-hidden">
        {/* Background Visual / Video */}
        {camera.stream_type === 'mock_feed' && camera.stream_url ? (
          <video
            ref={videoRef}
            src={camera.stream_url}
            autoPlay
            loop
            muted
            playsInline
            className="w-full h-full object-cover"
          />
        ) : (
          <div className="w-full h-full flex flex-col items-center justify-center bg-slate-950 text-slate-500 relative">
            <img 
              src="https://images.unsplash.com/photo-1541888946425-d0fbb18086f6?w=800&auto=format&fit=crop&q=80" 
              alt="Site Camera Feed"
              className="absolute inset-0 w-full h-full object-cover opacity-60"
            />
          </div>
        )}

        {/* AI Canvas Overlay */}
        <canvas 
          ref={canvasRef}
          width={640}
          height={360}
          className="absolute inset-0 w-full h-full pointer-events-none"
        />

        {/* Top Stream Status Overlay */}
        <div className="absolute top-2 left-2 flex items-center gap-2 pointer-events-none">
          <div className="bg-slate-900/90 backdrop-blur-md px-2 py-0.5 rounded text-[10px] font-mono text-emerald-400 border border-emerald-500/30 flex items-center gap-1.5">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-ping"></span>
            AI PPE DETECTOR • {camera.fps} FPS
          </div>
        </div>

        {/* Bottom Compliance Stat Strip */}
        <div className="absolute bottom-2 inset-x-2 flex items-center justify-between bg-slate-950/80 backdrop-blur-md px-3 py-1 rounded-lg text-[11px] border border-slate-800">
          <span className="text-slate-300">
            Workers Detected: <strong className="text-white">{detectionData?.workers_detected || 0}</strong>
          </span>
          <span className="text-slate-300 flex items-center gap-1">
            PPE Compliance: <strong className={`${(detectionData?.compliance_rate || 100) >= 90 ? 'text-emerald-400' : 'text-amber-400'}`}>
              {detectionData?.compliance_rate || 100}%
            </strong>
          </span>
          <span className="text-[10px] text-slate-400">
            {camera.location}
          </span>
        </div>
      </div>

      {/* Footer Details */}
      <div className="px-3.5 py-2 bg-slate-950/50 border-t border-slate-800 text-[11px] flex items-center justify-between">
        <div className="flex items-center gap-2 text-slate-400">
          <span>Resolution: <strong className="text-slate-300">{camera.resolution}</strong></span>
          <span>•</span>
          <span>Feed: <strong className="text-slate-300">{camera.stream_type}</strong></span>
        </div>
        <button 
          onClick={() => setIsPlaying(!isPlaying)}
          className="text-slate-400 hover:text-white transition flex items-center gap-1"
        >
          {isPlaying ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
          <span>{isPlaying ? 'Pause Feed' : 'Resume Feed'}</span>
        </button>
      </div>
    </div>
  );
};
''')

# 7. src/components/ai/ZoneEditorModal.tsx
write("frontend/src/components/ai/ZoneEditorModal.tsx", '''
import React, { useState, useRef, useEffect } from 'react';
import { Camera, RestrictedZone } from '../../types';
import { X, Plus, Trash2, Save, ShieldAlert, Undo } from 'lucide-react';
import api from '../../services/api';

interface ZoneEditorModalProps {
  camera: Camera | null;
  onClose: () => void;
  onSaved: () => void;
}

export const ZoneEditorModal: React.FC<ZoneEditorModalProps> = ({ camera, onClose, onSaved }) => {
  const [zones, setZones] = useState<RestrictedZone[]>([]);
  const [zoneName, setZoneName] = useState('Crane Swing Hazard Zone');
  const [severity, setSeverity] = useState('critical');
  const [points, setPoints] = useState<[number, number][]>([]);
  const [isDrawing, setIsDrawing] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const fetchZones = async () => {
    if (!camera) return;
    try {
      const res = await api.get(`/ai-monitoring/zones?camera_id=${camera.id}`);
      setZones(res.data);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchZones();
  }, [camera]);

  const redraw = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Existing saved zones
    zones.forEach(z => {
      try {
        const poly = JSON.parse(z.polygon_coords);
        if (poly.length >= 3) {
          ctx.beginPath();
          ctx.moveTo(poly[0][0] * canvas.width, poly[0][1] * canvas.height);
          for (let i = 1; i < poly.length; i++) {
            ctx.lineTo(poly[i][0] * canvas.width, poly[i][1] * canvas.height);
          }
          ctx.closePath();
          ctx.fillStyle = 'rgba(239, 68, 68, 0.25)';
          ctx.fill();
          ctx.strokeStyle = '#ef4444';
          ctx.lineWidth = 2;
          ctx.stroke();

          ctx.fillStyle = '#ef4444';
          ctx.font = 'bold 11px sans-serif';
          ctx.fillText(`⚠️ ${z.zone_name}`, poly[0][0] * canvas.width + 4, poly[0][1] * canvas.height + 14);
        }
      } catch (e) {}
    });

    // Currently drawing polygon points
    if (points.length > 0) {
      ctx.beginPath();
      ctx.moveTo(points[0][0] * canvas.width, points[0][1] * canvas.height);
      for (let i = 1; i < points.length; i++) {
        ctx.lineTo(points[i][0] * canvas.width, points[i][1] * canvas.height);
      }
      if (points.length >= 3) {
        ctx.closePath();
        ctx.fillStyle = 'rgba(245, 158, 11, 0.3)';
        ctx.fill();
      }
      ctx.strokeStyle = '#f59e0b';
      ctx.lineWidth = 2;
      ctx.setLineDash([4, 4]);
      ctx.stroke();
      ctx.setLineDash([]);

      // Draw vertices
      points.forEach(([px, py]) => {
        ctx.beginPath();
        ctx.arc(px * canvas.width, py * canvas.height, 4, 0, Math.PI * 2);
        ctx.fillStyle = '#fbbf24';
        ctx.fill();
      });
    }
  };

  useEffect(() => {
    redraw();
  }, [points, zones]);

  const handleCanvasClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    if (!isDrawing) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const nx = (e.clientX - rect.left) / rect.width;
    const ny = (e.clientY - rect.top) / rect.height;
    setPoints(prev => [...prev, [Number(nx.toFixed(3)), Number(ny.toFixed(3))]]);
  };

  const handleSaveZone = async () => {
    if (!camera || points.length < 3) return;
    try {
      await api.post('/ai-monitoring/zones', {
        camera_id: camera.id,
        zone_name: zoneName,
        polygon_coords: JSON.stringify(points),
        severity: severity,
        is_active: true
      });
      setPoints([]);
      setIsDrawing(false);
      await fetchZones();
      onSaved();
    } catch (e) {
      console.error(e);
    }
  };

  const handleDeleteZone = async (id: number) => {
    try {
      await api.delete(`/ai-monitoring/zones/${id}`);
      await fetchZones();
      onSaved();
    } catch (e) {
      console.error(e);
    }
  };

  if (!camera) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
      <div className="w-full max-w-4xl rounded-2xl border border-slate-800 bg-slate-900 shadow-2xl overflow-hidden flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-950">
          <div className="flex items-center gap-2">
            <ShieldAlert className="h-5 w-5 text-rose-500" />
            <div>
              <h2 className="text-base font-bold text-white">Restricted Safety Zone Polygon Editor</h2>
              <p className="text-xs text-slate-400">Define AI intrusion detection perimeters on {camera.name}</p>
            </div>
          </div>
          <button onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800">
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Canvas Viewport */}
          <div className="lg:col-span-2 space-y-2">
            <div className="relative aspect-video bg-black rounded-xl overflow-hidden border border-slate-800">
              <img 
                src="https://images.unsplash.com/photo-1541888946425-d0fbb18086f6?w=800&auto=format&fit=crop&q=80" 
                alt="Camera frame" 
                className="absolute inset-0 w-full h-full object-cover opacity-70"
              />
              <canvas
                ref={canvasRef}
                width={640}
                height={360}
                onClick={handleCanvasClick}
                className={`absolute inset-0 w-full h-full ${isDrawing ? 'cursor-crosshair' : 'cursor-default'}`}
              />
            </div>
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>{isDrawing ? `Click on frame to place polygon points (${points.length} placed)` : 'Click "Draw New Zone" to begin'}</span>
              {points.length > 0 && (
                <button 
                  onClick={() => setPoints(p => p.slice(0, -1))}
                  className="flex items-center gap-1 text-slate-300 hover:text-white"
                >
                  <Undo className="h-3 w-3" /> Undo Point
                </button>
              )}
            </div>
          </div>

          {/* Controls & Saved Zones */}
          <div className="space-y-4 text-xs">
            <div className="rounded-xl border border-slate-800 bg-slate-950 p-4 space-y-3">
              <h3 className="font-bold text-white">Create New Restricted Zone</h3>
              
              <div>
                <label className="block text-slate-400 mb-1">Zone Name</label>
                <input 
                  type="text" 
                  value={zoneName}
                  onChange={(e) => setZoneName(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-200"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Violation Severity</label>
                <select 
                  value={severity}
                  onChange={(e) => setSeverity(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-200"
                >
                  <option value="medium">Medium Priority</option>
                  <option value="high">High Priority</option>
                  <option value="critical">Critical (Immediate Stop-Work)</option>
                </select>
              </div>

              {!isDrawing ? (
                <button
                  onClick={() => { setIsDrawing(true); setPoints([]); }}
                  className="w-full py-2 rounded-lg bg-amber-500 text-slate-950 font-bold hover:brightness-110 transition flex items-center justify-center gap-1.5"
                >
                  <Plus className="h-4 w-4" /> Start Drawing Polygon
                </button>
              ) : (
                <div className="flex gap-2">
                  <button
                    onClick={handleSaveZone}
                    disabled={points.length < 3}
                    className="flex-1 py-2 rounded-lg bg-emerald-500 text-slate-950 font-bold hover:brightness-110 disabled:opacity-40 transition flex items-center justify-center gap-1"
                  >
                    <Save className="h-4 w-4" /> Save Zone ({points.length} pts)
                  </button>
                  <button
                    onClick={() => { setIsDrawing(false); setPoints([]); }}
                    className="px-3 py-2 rounded-lg bg-slate-800 text-slate-300 hover:bg-slate-700"
                  >
                    Cancel
                  </button>
                </div>
              )}
            </div>

            {/* Saved Zones List */}
            <div className="rounded-xl border border-slate-800 bg-slate-950 p-4 space-y-2">
              <h3 className="font-bold text-white">Active Zones ({zones.length})</h3>
              {zones.length === 0 ? (
                <p className="text-slate-500">No restricted zones defined on this camera.</p>
              ) : (
                zones.map(z => (
                  <div key={z.id} className="flex items-center justify-between p-2 rounded-lg bg-slate-900 border border-slate-800">
                    <div>
                      <div className="font-semibold text-slate-200">{z.zone_name}</div>
                      <div className="text-[10px] text-rose-400 uppercase font-mono">{z.severity}</div>
                    </div>
                    <button 
                      onClick={() => handleDeleteZone(z.id)}
                      className="p-1 text-slate-400 hover:text-rose-400 transition"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
''')

print("Contexts and layout components created.")
