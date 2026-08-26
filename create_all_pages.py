import os
from pathlib import Path

def write(filepath, content):
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"Wrote {filepath}")

# 1. src/components/common/GlobalSearchModal.tsx
write("frontend/src/components/common/GlobalSearchModal.tsx", '''
import React, { useState, useEffect } from 'react';
import { Search, X, FolderKanban, Users, Layers, CheckSquare, ShieldAlert, FileText, ArrowRight } from 'lucide-react';
import api from '../../services/api';

interface GlobalSearchModalProps {
  isOpen: boolean;
  onClose: () => void;
  onNavigate: (tab: string) => void;
}

export const GlobalSearchModal: React.FC<GlobalSearchModalProps> = ({ isOpen, onClose, onNavigate }) => {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const timer = setTimeout(async () => {
      if (query.trim().length > 1) {
        setLoading(true);
        try {
          const res = await api.get(`/dashboard/search?q=${encodeURIComponent(query)}`);
          setResults(res.data);
        } catch (e) {
          console.error(e);
        } finally {
          setLoading(false);
        }
      } else {
        setResults(null);
      }
    }, 250);
    return () => clearTimeout(timer);
  }, [query]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-20 bg-black/80 backdrop-blur-sm p-4">
      <div className="w-full max-w-2xl rounded-2xl border border-slate-800 bg-slate-900 shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-200">
        {/* Search Input Bar */}
        <div className="flex items-center px-4 py-3.5 border-b border-slate-800 bg-slate-950">
          <Search className="h-5 w-5 text-amber-400 mr-3 shrink-0" />
          <input
            type="text"
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search across all projects, workers, tasks, inventory, safety incidents, documents..."
            className="flex-1 bg-transparent text-sm text-slate-100 placeholder-slate-500 focus:outline-none"
          />
          <button onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800">
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Results List */}
        <div className="max-h-96 overflow-y-auto p-4 space-y-4 text-xs">
          {loading && (
            <div className="text-center py-8 text-slate-400">Searching database...</div>
          )}

          {!loading && results && (
            <div className="space-y-4">
              {/* Projects */}
              {results.projects?.length > 0 && (
                <div>
                  <div className="text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                    <FolderKanban className="h-3.5 w-3.5 text-amber-400" /> Projects ({results.projects.length})
                  </div>
                  <div className="space-y-1">
                    {results.projects.map((p: any) => (
                      <div key={p.id} onClick={() => { onNavigate('projects'); onClose(); }} className="p-2 rounded-lg bg-slate-800/60 hover:bg-slate-800 flex items-center justify-between cursor-pointer transition">
                        <div>
                          <div className="font-semibold text-slate-200">{p.title}</div>
                          <div className="text-[10px] text-slate-400 font-mono">{p.subtitle}</div>
                        </div>
                        <ArrowRight className="h-3.5 w-3.5 text-slate-500" />
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Workers */}
              {results.workers?.length > 0 && (
                <div>
                  <div className="text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                    <Users className="h-3.5 w-3.5 text-blue-400" /> Workforce ({results.workers.length})
                  </div>
                  <div className="space-y-1">
                    {results.workers.map((w: any) => (
                      <div key={w.id} onClick={() => { onNavigate('workforce'); onClose(); }} className="p-2 rounded-lg bg-slate-800/60 hover:bg-slate-800 flex items-center justify-between cursor-pointer transition">
                        <div>
                          <div className="font-semibold text-slate-200">{w.title}</div>
                          <div className="text-[10px] text-slate-400">{w.subtitle}</div>
                        </div>
                        <ArrowRight className="h-3.5 w-3.5 text-slate-500" />
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Materials */}
              {results.materials?.length > 0 && (
                <div>
                  <div className="text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                    <Layers className="h-3.5 w-3.5 text-emerald-400" /> Materials ({results.materials.length})
                  </div>
                  <div className="space-y-1">
                    {results.materials.map((m: any) => (
                      <div key={m.id} onClick={() => { onNavigate('materials'); onClose(); }} className="p-2 rounded-lg bg-slate-800/60 hover:bg-slate-800 flex items-center justify-between cursor-pointer transition">
                        <div>
                          <div className="font-semibold text-slate-200">{m.title}</div>
                          <div className="text-[10px] text-emerald-400">{m.subtitle}</div>
                        </div>
                        <ArrowRight className="h-3.5 w-3.5 text-slate-500" />
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Tasks */}
              {results.tasks?.length > 0 && (
                <div>
                  <div className="text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                    <CheckSquare className="h-3.5 w-3.5 text-purple-400" /> Tasks ({results.tasks.length})
                  </div>
                  <div className="space-y-1">
                    {results.tasks.map((t: any) => (
                      <div key={t.id} onClick={() => { onNavigate('tasks'); onClose(); }} className="p-2 rounded-lg bg-slate-800/60 hover:bg-slate-800 flex items-center justify-between cursor-pointer transition">
                        <div>
                          <div className="font-semibold text-slate-200">{t.title}</div>
                          <div className="text-[10px] text-slate-400">{t.subtitle}</div>
                        </div>
                        <ArrowRight className="h-3.5 w-3.5 text-slate-500" />
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Incidents */}
              {results.incidents?.length > 0 && (
                <div>
                  <div className="text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                    <ShieldAlert className="h-3.5 w-3.5 text-rose-400" /> Safety Incidents ({results.incidents.length})
                  </div>
                  <div className="space-y-1">
                    {results.incidents.map((inc: any) => (
                      <div key={inc.id} onClick={() => { onNavigate('safety'); onClose(); }} className="p-2 rounded-lg bg-slate-800/60 hover:bg-slate-800 flex items-center justify-between cursor-pointer transition">
                        <div>
                          <div className="font-semibold text-slate-200">{inc.title}</div>
                          <div className="text-[10px] text-rose-300 line-clamp-1">{inc.subtitle}</div>
                        </div>
                        <ArrowRight className="h-3.5 w-3.5 text-slate-500" />
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {!loading && !results && query.trim().length === 0 && (
            <div className="text-center py-8 text-slate-500">
              Type keywords such as "rebar", "cement", "Skyline", "helmet", "David Chen", or "permit" to find records.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
''')

# 2. src/pages/Dashboard.tsx
write("frontend/src/pages/Dashboard.tsx", '''
import React, { useState, useEffect } from 'react';
import { useProject } from '../../context/ProjectContext';
import { 
  Building2, Users, Layers, ShieldAlert, DollarSign, CheckSquare, 
  AlertTriangle, TrendingUp, ArrowUpRight, ArrowDownRight, Clock,
  Calendar, CheckCircle, ShieldCheck, Sparkles, Activity
} from 'lucide-react';
import { 
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, 
  Legend, PieChart, Pie, Cell, LineChart, Line, AreaChart, Area
} from 'recharts';
import api from '../../services/api';

interface DashboardProps {
  onNavigate: (tab: string) => void;
  onOpenAssistant: () => void;
}

export const Dashboard: React.FC<DashboardProps> = ({ onNavigate, onOpenAssistant }) => {
  const { selectedProject, projects } = useProject();
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        setLoading(true);
        const res = await api.get('/dashboard/stats');
        setStats(res.data);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchStats();
  }, [selectedProject]);

  if (loading || !stats) {
    return (
      <div className="p-8 flex items-center justify-center min-h-[60vh]">
        <div className="text-center space-y-3">
          <div className="h-8 w-8 border-2 border-amber-400 border-t-transparent rounded-full animate-spin mx-auto"></div>
          <p className="text-xs text-slate-400 font-medium">Aggregating construction site metrics & AI telemetry...</p>
        </div>
      </div>
    );
  }

  const COLORS = ['#f59e0b', '#3b82f6', '#10b981', '#a855f7', '#ec4899', '#06b6d4'];

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Top Banner: Core Principle "Planned vs Actual" */}
      <div className="rounded-2xl border border-amber-500/30 bg-gradient-to-r from-amber-500/10 via-slate-900 to-slate-900 p-5 shadow-xl flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <span className="px-2 py-0.5 rounded-full bg-amber-500 text-slate-950 text-[10px] font-black uppercase tracking-wide">
              Core Principle
            </span>
            <h2 className="text-base font-bold text-white">
              Connect Planned Baseline ⟷ Live Construction Reality
            </h2>
          </div>
          <p className="text-xs text-slate-300 max-w-2xl">
            BuildSmart AI synchronizes project engineering plans with continuous computer vision surveillance, real-time inventory drawdowns, and safety telemetry.
          </p>
        </div>

        <button 
          onClick={onOpenAssistant}
          className="flex items-center gap-2 px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs shadow-lg shadow-amber-500/20 hover:brightness-110 active:scale-95 transition shrink-0"
        >
          <Sparkles className="h-4 w-4" />
          <span>Ask AI Assistant</span>
        </button>
      </div>

      {/* KPI Cards Grid (Row 1) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Active Projects & Progress */}
        <div 
          onClick={() => onNavigate('projects')}
          className="rounded-xl border border-slate-800 bg-slate-900/80 p-4 hover:border-slate-700 transition cursor-pointer group shadow-sm"
        >
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-semibold">Active Projects</span>
            <div className="p-2 rounded-lg bg-amber-500/10 text-amber-400 group-hover:scale-110 transition">
              <Building2 className="h-4 w-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-black text-white">{stats.active_projects}</span>
            <span className="text-xs text-emerald-400 font-semibold flex items-center">
              Avg {stats.avg_completion}% Done
            </span>
          </div>
          <div className="mt-3 h-1.5 w-full rounded-full bg-slate-800 overflow-hidden">
            <div className="h-full bg-amber-500 rounded-full" style={{ width: `${stats.avg_completion}%` }}></div>
          </div>
        </div>

        {/* Financial Overview */}
        <div 
          onClick={() => onNavigate('finance')}
          className="rounded-xl border border-slate-800 bg-slate-900/80 p-4 hover:border-slate-700 transition cursor-pointer group shadow-sm"
        >
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-semibold">Total Capital Budget</span>
            <div className="p-2 rounded-lg bg-blue-500/10 text-blue-400 group-hover:scale-110 transition">
              <DollarSign className="h-4 w-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-black text-white">${(stats.total_budget / 1000000).toFixed(1)}M</span>
            <span className="text-xs text-slate-400">
              Spent: ${(stats.total_spent / 1000000).toFixed(1)}M
            </span>
          </div>
          <div className="mt-3 text-[11px] text-slate-400 flex items-center justify-between">
            <span>Remaining: ${(stats.remaining_budget / 1000000).toFixed(1)}M</span>
            <span className="text-amber-400 font-semibold">
              {Math.round((stats.total_spent / stats.total_budget) * 100)}% Burn
            </span>
          </div>
        </div>

        {/* Workforce Active on Site */}
        <div 
          onClick={() => onNavigate('workforce')}
          className="rounded-xl border border-slate-800 bg-slate-900/80 p-4 hover:border-slate-700 transition cursor-pointer group shadow-sm"
        >
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-semibold">Workers on Site</span>
            <div className="p-2 rounded-lg bg-emerald-500/10 text-emerald-400 group-hover:scale-110 transition">
              <Users className="h-4 w-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-black text-white">{stats.active_workers_on_site}</span>
            <span className="text-xs text-emerald-400 font-semibold">
              of {stats.total_workers} Registered
            </span>
          </div>
          <div className="mt-3 text-[11px] text-slate-400 flex items-center justify-between">
            <span>AI Checked In: 100%</span>
            <span className="text-emerald-400 font-semibold">Active Roster</span>
          </div>
        </div>

        {/* AI Safety Score */}
        <div 
          onClick={() => onNavigate('safety')}
          className="rounded-xl border border-slate-800 bg-slate-900/80 p-4 hover:border-slate-700 transition cursor-pointer group shadow-sm"
        >
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-semibold">Site Safety Score</span>
            <div className="p-2 rounded-lg bg-rose-500/10 text-rose-400 group-hover:scale-110 transition">
              <ShieldAlert className="h-4 w-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-black text-emerald-400">{stats.safety_score} / 100</span>
            <span className="text-xs text-rose-400 font-semibold">
              {stats.open_safety_incidents} Open Incidents
            </span>
          </div>
          <div className="mt-3 text-[11px] text-slate-400 flex items-center justify-between">
            <span>PPE Compliance: 94.5%</span>
            <span className="text-amber-400 font-semibold">{stats.material_shortages} Low Stock</span>
          </div>
        </div>
      </div>

      {/* Main Charts & Analytics Row (Row 2) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Project Progress Planned vs Actual */}
        <div className="lg:col-span-2 rounded-2xl border border-slate-800 bg-slate-900/80 p-5 shadow-md flex flex-col justify-between">
          <div className="flex items-center justify-between pb-4 border-b border-slate-800">
            <div>
              <h3 className="text-sm font-bold text-white">Project Progress: Planned vs Actual</h3>
              <p className="text-xs text-slate-400">Comparing engineering baseline schedule against site execution</p>
            </div>
            <button 
              onClick={() => onNavigate('tasks')}
              className="text-xs font-semibold text-amber-400 hover:underline flex items-center gap-1"
            >
              View Gantt <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="h-64 mt-4">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats.project_progress} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <XAxis dataKey="code" stroke="#64748b" fontSize={11} />
                <YAxis stroke="#64748b" fontSize={11} domain={[0, 100]} />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', fontSize: '12px' }}
                />
                <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }} />
                <Bar dataKey="planned" name="Planned Baseline %" fill="#475569" radius={[4, 4, 0, 0]} />
                <Bar dataKey="actual" name="Actual Progress %" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Workforce Distribution by Trade */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5 shadow-md flex flex-col justify-between">
          <div className="flex items-center justify-between pb-4 border-b border-slate-800">
            <div>
              <h3 className="text-sm font-bold text-white">Workforce Distribution</h3>
              <p className="text-xs text-slate-400">Active personnel by specialized trade</p>
            </div>
            <button 
              onClick={() => onNavigate('workforce')}
              className="text-xs font-semibold text-amber-400 hover:underline flex items-center gap-1"
            >
              Roster <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="h-64 mt-4 flex items-center justify-center">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={stats.workforce_distribution}
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={80}
                  paddingAngle={4}
                  dataKey="count"
                  nameKey="role"
                >
                  {stats.workforce_distribution.map((entry: any, index: number) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip 
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', fontSize: '12px' }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Row 3: Budget vs Spend Bar Chart & Live Activity Stream */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Budget vs Expenditure by Project */}
        <div className="lg:col-span-2 rounded-2xl border border-slate-800 bg-slate-900/80 p-5 shadow-md">
          <div className="flex items-center justify-between pb-4 border-b border-slate-800">
            <div>
              <h3 className="text-sm font-bold text-white">Portfolio Capital: Budget vs Expenditure</h3>
              <p className="text-xs text-slate-400">Financial allocation and disbursements per site ($)</p>
            </div>
            <button 
              onClick={() => onNavigate('finance')}
              className="text-xs font-semibold text-amber-400 hover:underline flex items-center gap-1"
            >
              Finance Ledger <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="h-64 mt-4">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats.financials} margin={{ top: 10, right: 10, left: 10, bottom: 0 }}>
                <XAxis dataKey="name" stroke="#64748b" fontSize={11} tickFormatter={(v) => v.split(' ')[0]} />
                <YAxis stroke="#64748b" fontSize={11} tickFormatter={(v) => `$${(v/1000000).toFixed(0)}M`} />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', fontSize: '12px' }}
                  formatter={(value: any) => [`$${Number(value).toLocaleString()}`, '']}
                />
                <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }} />
                <Bar dataKey="Budget" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Spent" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Live Site Recent Activity Stream */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5 shadow-md flex flex-col">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800 mb-3">
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <Activity className="h-4 w-4 text-amber-400" />
              Recent Site Activity
            </h3>
            <span className="text-[10px] text-slate-400">Live stream</span>
          </div>

          <div className="space-y-3 overflow-y-auto max-h-72">
            {stats.recent_activity.map((act: any, i: number) => (
              <div key={i} className="flex items-start gap-3 p-2.5 rounded-xl bg-slate-950/60 border border-slate-800/80 text-xs">
                <div className={`p-1.5 rounded-lg shrink-0 mt-0.5 ${
                  act.severity === 'high' ? 'bg-rose-500/20 text-rose-400' :
                  act.severity === 'warning' ? 'bg-amber-500/20 text-amber-400' :
                  act.severity === 'success' ? 'bg-emerald-500/20 text-emerald-400' :
                  'bg-blue-500/20 text-blue-400'
                }`}>
                  {act.severity === 'high' ? <ShieldAlert className="h-3.5 w-3.5" /> :
                   act.severity === 'warning' ? <AlertTriangle className="h-3.5 w-3.5" /> :
                   act.severity === 'success' ? <CheckCircle className="h-3.5 w-3.5" /> :
                   <Clock className="h-3.5 w-3.5" />}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-200 truncate">{act.title}</span>
                    <span className="text-[10px] text-slate-500 shrink-0">{act.time}</span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-0.5 leading-snug">{act.desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
''')

# 3. src/pages/Projects.tsx
write("frontend/src/pages/Projects.tsx", '''
import React, { useState } from 'react';
import { useProject } from '../../context/ProjectContext';
import { Project } from '../../types';
import { 
  Building2, Plus, Calendar, DollarSign, MapPin, ChevronRight, 
  TrendingUp, Clock, AlertTriangle, CheckCircle, Search, Filter 
} from 'lucide-react';
import api from '../../services/api';

interface ProjectsPageProps {
  onSelectProjectDetail: (p: Project) => void;
}

export const ProjectsPage: React.FC<ProjectsPageProps> = ({ onSelectProjectDetail }) => {
  const { projects, refreshProjects, setSelectedProject } = useProject();
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [showCreateModal, setShowCreateModal] = useState(false);

  // New Project Form state
  const [form, setForm] = useState({
    project_code: '',
    name: '',
    client: '',
    location: '',
    project_type: 'Commercial High-Rise',
    status: 'active',
    start_date: new Date().toISOString().split('T')[0],
    expected_end_date: '2027-06-30',
    budget: 15000000,
    spent: 0,
    planned_progress: 10,
    actual_progress: 10,
    description: '',
    cover_image: 'https://images.unsplash.com/photo-1541888946425-d0fbb18086f6?w=800&auto=format&fit=crop&q=80'
  });

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/projects', form);
      setShowCreateModal(false);
      await refreshProjects();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to create project');
    }
  };

  const filtered = projects.filter(p => {
    const matchesSearch = p.name.toLowerCase().includes(searchTerm.toLowerCase()) || p.project_code.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesStatus = statusFilter === 'all' || p.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight">Construction Projects</h2>
          <p className="text-xs text-slate-400">Oversee multi-site capital assets, progress baselines, and milestone health</p>
        </div>
        <button 
          onClick={() => setShowCreateModal(true)}
          className="flex items-center gap-2 px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs shadow-lg shadow-amber-500/20 hover:brightness-110 transition"
        >
          <Plus className="h-4 w-4" /> Create New Project
        </button>
      </div>

      {/* Filter & Search Bar */}
      <div className="flex flex-col sm:flex-row items-center gap-3">
        <div className="relative flex-1 w-full">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
          <input 
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search projects by name, code or location..."
            className="w-full pl-9 pr-4 py-2 rounded-xl bg-slate-900 border border-slate-800 text-xs text-slate-200 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="w-full sm:w-48 py-2 px-3 rounded-xl bg-slate-900 border border-slate-800 text-xs text-slate-200 focus:border-amber-500 focus:outline-none cursor-pointer"
        >
          <option value="all">All Statuses</option>
          <option value="active">Active</option>
          <option value="delayed">Delayed / Slippage</option>
          <option value="planning">Planning</option>
          <option value="completed">Completed</option>
        </select>
      </div>

      {/* Project Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {filtered.map(p => {
          const variance = p.planned_progress - p.actual_progress;
          const isDelayed = p.status === 'delayed' || variance > 3.0;

          return (
            <div 
              key={p.id}
              onClick={() => onSelectProjectDetail(p)}
              className="rounded-2xl border border-slate-800 bg-slate-900/90 overflow-hidden hover:border-slate-700 hover:shadow-2xl transition cursor-pointer flex flex-col group"
            >
              {/* Cover Image Header */}
              <div className="relative h-44 w-full bg-slate-950 overflow-hidden">
                <img 
                  src={p.cover_image || 'https://images.unsplash.com/photo-1541888946425-d0fbb18086f6?w=800&auto=format&fit=crop&q=80'} 
                  alt={p.name}
                  className="w-full h-full object-cover group-hover:scale-105 transition duration-500 opacity-80"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-slate-900 via-transparent to-transparent"></div>
                
                {/* Status Badges */}
                <div className="absolute top-3 left-3 flex items-center gap-1.5">
                  <span className="px-2 py-0.5 rounded-md bg-slate-950/80 backdrop-blur-md text-[10px] font-mono text-amber-400 border border-amber-500/30">
                    {p.project_code}
                  </span>
                  <span className={`px-2 py-0.5 rounded-md text-[10px] font-bold uppercase backdrop-blur-md ${
                    isDelayed ? 'bg-rose-500/80 text-white' : 'bg-emerald-500/80 text-white'
                  }`}>
                    {p.status}
                  </span>
                </div>

                <div className="absolute bottom-3 left-3 right-3 flex items-end justify-between">
                  <div>
                    <h3 className="text-base font-bold text-white truncate drop-shadow-md">{p.name}</h3>
                    <p className="text-[11px] text-slate-300 flex items-center gap-1 drop-shadow-md">
                      <MapPin className="h-3 w-3 text-amber-400" /> {p.location}
                    </p>
                  </div>
                </div>
              </div>

              {/* Body */}
              <div className="p-4 space-y-4 flex-1 flex flex-col justify-between text-xs">
                {/* Progress S-Curve / Bar */}
                <div>
                  <div className="flex items-center justify-between text-slate-300 mb-1.5">
                    <span>Actual Progress: <strong className="text-white">{p.actual_progress}%</strong></span>
                    <span className="text-slate-400">Planned: {p.planned_progress}%</span>
                  </div>
                  <div className="h-2 w-full bg-slate-800 rounded-full overflow-hidden flex">
                    <div 
                      className={`h-full rounded-full transition-all ${isDelayed ? 'bg-amber-500' : 'bg-emerald-500'}`} 
                      style={{ width: `${p.actual_progress}%` }}
                    />
                  </div>
                  {variance > 0 && (
                    <div className="mt-1 text-[10px] text-amber-400 flex items-center gap-1">
                      <AlertTriangle className="h-3 w-3" />
                      <span>{variance.toFixed(1)}% behind baseline schedule</span>
                    </div>
                  )}
                </div>

                {/* Metrics */}
                <div className="grid grid-cols-2 gap-2 pt-3 border-t border-slate-800/80 text-[11px]">
                  <div>
                    <span className="text-slate-500">Budget:</span>
                    <div className="font-bold text-slate-200">${(p.budget / 1000000).toFixed(1)}M</div>
                  </div>
                  <div>
                    <span className="text-slate-500">Spent:</span>
                    <div className="font-bold text-slate-200">${(p.spent / 1000000).toFixed(1)}M</div>
                  </div>
                  <div>
                    <span className="text-slate-500">Target Date:</span>
                    <div className="font-semibold text-slate-300">{p.expected_end_date}</div>
                  </div>
                  <div>
                    <span className="text-slate-500">Client:</span>
                    <div className="font-semibold text-slate-300 truncate">{p.client}</div>
                  </div>
                </div>

                {/* Footer Action */}
                <div className="pt-3 border-t border-slate-800 flex items-center justify-between text-amber-400 font-bold text-xs group-hover:text-amber-300">
                  <span>Open Project Control Hub</span>
                  <ChevronRight className="h-4 w-4 group-hover:translate-x-1 transition" />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Modal: Create Project */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-xl rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <h3 className="text-base font-bold text-white">Create New Construction Project</h3>
            <form onSubmit={handleCreate} className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-400 mb-1">Project Code</label>
                  <input required placeholder="PRJ-XX01" value={form.project_code} onChange={e => setForm({...form, project_code: e.target.value})} className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Project Name</label>
                  <input required placeholder="Grand Horizon Towers" value={form.name} onChange={e => setForm({...form, name: e.target.value})} className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-100" />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-400 mb-1">Client / Owner</label>
                  <input required placeholder="Horizon Real Estate Ltd" value={form.client} onChange={e => setForm({...form, client: e.target.value})} className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Location</label>
                  <input required placeholder="Sector 12, Bay Area" value={form.location} onChange={e => setForm({...form, location: e.target.value})} className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-100" />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="block text-slate-400 mb-1">Budget ($)</label>
                  <input type="number" required value={form.budget} onChange={e => setForm({...form, budget: Number(e.target.value)})} className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Start Date</label>
                  <input type="date" required value={form.start_date} onChange={e => setForm({...form, start_date: e.target.value})} className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Target End Date</label>
                  <input type="date" required value={form.expected_end_date} onChange={e => setForm({...form, expected_end_date: e.target.value})} className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-100" />
                </div>
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Project Description</label>
                <textarea rows={2} value={form.description} onChange={e => setForm({...form, description: e.target.value})} placeholder="Detailed structural scope..." className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-100" />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowCreateModal(false)} className="px-3 py-1.5 rounded-lg bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-4 py-1.5 rounded-lg bg-amber-500 text-slate-950 font-bold hover:brightness-110">Save Project</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
''')

# 4. src/pages/ProjectDetail.tsx
write("frontend/src/pages/ProjectDetail.tsx", '''
import React, { useState, useEffect } from 'react';
import { Project } from '../../types';
import { 
  ArrowLeft, Building2, MapPin, DollarSign, Calendar, Users, 
  Layers, ShieldAlert, CheckSquare, Sparkles, Video, FileText
} from 'lucide-react';
import api from '../../services/api';

interface ProjectDetailProps {
  project: Project;
  onBack: () => void;
  onNavigateTab: (tab: string) => void;
}

export const ProjectDetail: React.FC<ProjectDetailProps> = ({ project, onBack, onNavigateTab }) => {
  const [summary, setSummary] = useState<any>(null);
  const [milestones, setMilestones] = useState<any[]>([]);

  useEffect(() => {
    const load = async () => {
      try {
        const [sumRes, msRes] = await Promise.all([
          api.get(`/projects/${project.id}/summary`),
          api.get(`/tasks/milestones?project_id=${project.id}`)
        ]);
        setSummary(sumRes.data);
        setMilestones(msRes.data);
      } catch (e) {
        console.error(e);
      }
    };
    load();
  }, [project.id]);

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Top Breadcrumb */}
      <button 
        onClick={onBack}
        className="flex items-center gap-1.5 text-xs text-amber-400 hover:text-amber-300 font-semibold transition"
      >
        <ArrowLeft className="h-4 w-4" /> Back to All Projects
      </button>

      {/* Hero Card */}
      <div className="relative rounded-2xl border border-slate-800 bg-slate-900 p-6 overflow-hidden shadow-xl">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/30 text-[10px] font-mono">
                {project.project_code}
              </span>
              <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 text-[10px] font-bold uppercase">
                {project.status}
              </span>
            </div>
            <h1 className="text-2xl font-black text-white">{project.name}</h1>
            <p className="text-xs text-slate-300 flex items-center gap-1.5">
              <MapPin className="h-3.5 w-3.5 text-amber-400" /> {project.location} • Client: {project.client}
            </p>
          </div>

          {/* Quick Tab Jump Buttons */}
          <div className="flex flex-wrap gap-2">
            <button onClick={() => onNavigateTab('monitoring')} className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs flex items-center gap-1">
              <Video className="h-3.5 w-3.5 text-rose-400" /> Live Cameras
            </button>
            <button onClick={() => onNavigateTab('tasks')} className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs flex items-center gap-1">
              <CheckSquare className="h-3.5 w-3.5 text-amber-400" /> Tasks ({summary?.tasks_total || 0})
            </button>
            <button onClick={() => onNavigateTab('insights')} className="px-3 py-1.5 rounded-lg bg-amber-500 text-slate-950 font-bold text-xs flex items-center gap-1">
              <Sparkles className="h-3.5 w-3.5" /> AI Insights
            </button>
          </div>
        </div>
      </div>

      {/* Summary KPI Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
          <span className="text-slate-400">Total Budget</span>
          <div className="text-lg font-black text-white mt-1">${(project.budget / 1000000).toFixed(2)}M</div>
          <span className="text-[10px] text-slate-500">Disbursed: ${(project.spent / 1000000).toFixed(2)}M</span>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
          <span className="text-slate-400">Progress</span>
          <div className="text-lg font-black text-amber-400 mt-1">{project.actual_progress}%</div>
          <span className="text-[10px] text-slate-500">Planned: {project.planned_progress}%</span>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
          <span className="text-slate-400">Workers on Site</span>
          <div className="text-lg font-black text-emerald-400 mt-1">{summary?.workers_on_site || 0} active</div>
          <span className="text-[10px] text-slate-500">Biometric / AI verified</span>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
          <span className="text-slate-400">Open Incidents</span>
          <div className="text-lg font-black text-rose-400 mt-1">{summary?.open_incidents || 0} alerts</div>
          <span className="text-[10px] text-slate-500">PPE / Danger zones</span>
        </div>
      </div>

      {/* Milestones Timeline */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-4">
        <h3 className="text-sm font-bold text-white">Project Engineering Milestones</h3>
        <div className="space-y-3">
          {milestones.map((m, idx) => (
            <div key={m.id} className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between text-xs">
              <div className="flex items-center gap-3">
                <span className="flex h-6 w-6 items-center justify-center rounded-full bg-slate-800 text-[10px] font-bold text-amber-400">
                  {idx + 1}
                </span>
                <div>
                  <div className="font-bold text-slate-200">{m.title}</div>
                  <div className="text-[11px] text-slate-400">{m.description}</div>
                </div>
              </div>
              <div className="text-right">
                <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                  m.status === 'completed' ? 'bg-emerald-500/20 text-emerald-300' :
                  m.status === 'in_progress' ? 'bg-amber-500/20 text-amber-300' : 'bg-slate-800 text-slate-400'
                }`}>
                  {m.status} ({m.completion_percentage}%)
                </span>
                <div className="text-[10px] text-slate-500 mt-1">Target: {m.target_date}</div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
''')

print("Dashboard and Project pages written.")
