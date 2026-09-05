import React from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { 
  Building2, Building, Layers, Users, DollarSign, ShieldAlert, 
  Plus, CheckCircle2, TrendingUp, Sparkles, FolderKanban, ShoppingBag, 
  ArrowUpRight, AlertTriangle, HardHat, Calendar
} from 'lucide-react';
import { formatINR, formatNumber } from '../utils/formatters';

interface DashboardProps {
  onNavigate: (tab: string) => void;
  onOpenCreateProject: () => void;
  onOpenAssistant: () => void;
}

export const Dashboard: React.FC<DashboardProps> = ({ onNavigate, onOpenCreateProject, onOpenAssistant }) => {
  const { company, projects, selectedProject, metrics, towers, units, customers, workspaceLoading } = useBuilderData();

  // Wait for the cloud workspace before deciding whether the builder has projects
  if (workspaceLoading) {
    return (
      <div className="p-8 min-h-[70vh] flex flex-col items-center justify-center text-center">
        <div className="h-10 w-10 rounded-full border-4 border-slate-700 border-t-amber-500 animate-spin mb-5" />
        <h2 className="text-lg font-bold text-white">Loading your workspace...</h2>
        <p className="text-xs text-slate-400 mt-2">
          Syncing your projects and construction data.
        </p>
      </div>
    );
  }

  // If builder has no projects, show clean, friendly empty state
  if (projects.length === 0) {
    return (
      <div className="p-8 max-w-4xl mx-auto min-h-[70vh] flex flex-col items-center justify-center text-center space-y-6">
        <div className="flex h-16 w-16 items-center justify-center rounded-3xl bg-amber-500/10 border border-amber-500/30 text-amber-400 shadow-xl shadow-amber-500/10">
          <FolderKanban className="h-8 w-8" />
        </div>

        <div className="space-y-2 max-w-lg">
          <h2 className="text-2xl font-black text-white tracking-tight">
            Welcome to {company?.name || 'BuildSmart AI'}
          </h2>
          <p className="text-xs text-slate-400 leading-relaxed">
            Create your first construction project to configure towers, floor levels, flat inventories, customer sales bookings, and site workforce.
          </p>
        </div>

        <button
          onClick={onOpenCreateProject}
          className="px-6 py-3 rounded-2xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 active:scale-95 transition flex items-center gap-2 shadow-xl shadow-amber-500/20 text-xs"
        >
          <Plus className="h-4 w-4" />
          <span>+ Create Your First Project</span>
        </button>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 w-full pt-8 border-t border-slate-800 text-left text-xs">
          <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800 space-y-1">
            <span className="font-bold text-slate-200">1. Project & Towers</span>
            <p className="text-slate-400 text-[11px]">Define RERA project codes, towers, and storeys.</p>
          </div>
          <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800 space-y-1">
            <span className="font-bold text-slate-200">2. Flat Inventory</span>
            <p className="text-slate-400 text-[11px]">Bulk generate 1/2/3 BHK units with carpet areas and base pricing.</p>
          </div>
          <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800 space-y-1">
            <span className="font-bold text-slate-200">3. Sales & Collections</span>
            <p className="text-slate-400 text-[11px]">Book customer agreements, record UPI/Cheque payments and track dues.</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Top Banner */}
      <div className="rounded-3xl border border-amber-500/30 bg-gradient-to-r from-amber-500/10 via-slate-900 to-slate-900 p-6 shadow-xl flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <span className="px-2 py-0.5 rounded-md bg-amber-500 text-slate-950 text-[10px] font-black uppercase">
              {company?.name || 'Builder Platform'}
            </span>
            <h2 className="text-base font-bold text-white">
              {selectedProject ? `${selectedProject.name} (${selectedProject.project_code})` : 'All Projects Overview'}
            </h2>
          </div>
          <p className="text-xs text-slate-300 max-w-2xl">
            {selectedProject ? selectedProject.location : 'Consolidated corporate portfolio metrics across all ongoing real-estate projects'}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={onOpenCreateProject}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 font-semibold text-xs transition border border-slate-700"
          >
            <Plus className="h-4 w-4 text-amber-400" />
            <span>New Project</span>
          </button>
          <button
            onClick={onOpenAssistant}
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs shadow-lg shadow-amber-500/20 hover:brightness-110 transition"
          >
            <Sparkles className="h-4 w-4" />
            <span>AI Assistant</span>
          </button>
        </div>
      </div>

      {/* Row 1: Real Estate & Sales Inventory KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
        {/* Total Units / Inventory */}
        <div 
          onClick={() => onNavigate('inventory')}
          className="rounded-2xl border border-slate-800 bg-slate-900 p-4 hover:border-slate-700 transition cursor-pointer space-y-3"
        >
          <div className="flex items-center justify-between text-slate-400">
            <span className="font-semibold">Flat / Unit Inventory</span>
            <div className="p-2 rounded-xl bg-blue-500/10 text-blue-400">
              <Building2 className="h-4 w-4" />
            </div>
          </div>
          <div>
            <span className="text-2xl font-black text-white">{metrics.totalUnits} Units</span>
            <div className="flex items-center gap-2 mt-1 text-[11px]">
              <span className="text-emerald-400 font-bold">{metrics.availableUnits} Available</span>
              <span className="text-slate-500">•</span>
              <span className="text-amber-400 font-bold">{metrics.bookedUnits} Booked</span>
              <span className="text-slate-500">•</span>
              <span className="text-purple-400 font-bold">{metrics.soldUnits} Sold</span>
            </div>
          </div>
          <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden flex">
            <div className="bg-emerald-500 h-full" style={{ width: `${metrics.totalUnits ? (metrics.availableUnits/metrics.totalUnits)*100 : 0}%` }} />
            <div className="bg-amber-500 h-full" style={{ width: `${metrics.totalUnits ? (metrics.bookedUnits/metrics.totalUnits)*100 : 0}%` }} />
            <div className="bg-purple-500 h-full" style={{ width: `${metrics.totalUnits ? (metrics.soldUnits/metrics.totalUnits)*100 : 0}%` }} />
          </div>
        </div>

        {/* Sales Value & Agreements */}
        <div 
          onClick={() => onNavigate('sales')}
          className="rounded-2xl border border-slate-800 bg-slate-900 p-4 hover:border-slate-700 transition cursor-pointer space-y-3"
        >
          <div className="flex items-center justify-between text-slate-400">
            <span className="font-semibold">Agreement Sales Value</span>
            <div className="p-2 rounded-xl bg-amber-500/10 text-amber-400">
              <ShoppingBag className="h-4 w-4" />
            </div>
          </div>
          <div>
            <span className="text-2xl font-black text-amber-400">{formatINR(metrics.agreementValue)}</span>
            <div className="text-[11px] text-slate-400 mt-1">
              {customers.length} Booked Customers
            </div>
          </div>
          <div className="text-[10px] text-slate-500 flex justify-between">
            <span>Collected: <strong className="text-emerald-400">{formatINR(metrics.collectedAmount)}</strong></span>
            <span>Due: <strong className="text-rose-400">{formatINR(metrics.outstandingAmount)}</strong></span>
          </div>
        </div>

        {/* Construction Budget vs Spent */}
        <div 
          onClick={() => onNavigate('finance')}
          className="rounded-2xl border border-slate-800 bg-slate-900 p-4 hover:border-slate-700 transition cursor-pointer space-y-3"
        >
          <div className="flex items-center justify-between text-slate-400">
            <span className="font-semibold">Construction Budget</span>
            <div className="p-2 rounded-xl bg-emerald-500/10 text-emerald-400">
              <DollarSign className="h-4 w-4" />
            </div>
          </div>
          <div>
            <span className="text-2xl font-black text-white">{formatINR(metrics.totalBudget)}</span>
            <div className="text-[11px] text-slate-400 mt-1">
              Spent: <strong className="text-slate-200">{formatINR(metrics.totalSpent)}</strong>
            </div>
          </div>
          <div className="text-[10px] text-slate-400 flex justify-between">
            <span>Remaining: <strong className="text-emerald-400">{formatINR(metrics.remainingBudget)}</strong></span>
            <span>{metrics.totalBudget ? Math.round((metrics.totalSpent / metrics.totalBudget) * 100) : 0}% Burn</span>
          </div>
        </div>

        {/* Workforce & Site Presence */}
        <div 
          onClick={() => onNavigate('workforce')}
          className="rounded-2xl border border-slate-800 bg-slate-900 p-4 hover:border-slate-700 transition cursor-pointer space-y-3"
        >
          <div className="flex items-center justify-between text-slate-400">
            <span className="font-semibold">Workforce on Site</span>
            <div className="p-2 rounded-xl bg-purple-500/10 text-purple-400">
              <Users className="h-4 w-4" />
            </div>
          </div>
          <div>
            <span className="text-2xl font-black text-white">{metrics.activeWorkersCount} Active</span>
            <div className="text-[11px] text-slate-400 mt-1">
              of {metrics.totalWorkersCount} Registered Workforce
            </div>
          </div>
          <div className="text-[10px] text-slate-400 flex justify-between">
            <span>Safety Alerts: <strong className="text-rose-400">{metrics.openIncidentsCount}</strong></span>
            <span className="text-emerald-400 font-bold">Live Roster</span>
          </div>
        </div>
      </div>

      {/* Row 2: Towers Overview & Quick Links */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Towers List */}
        <div className="lg:col-span-2 rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-4 shadow-sm text-xs">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h3 className="text-sm font-bold text-white">Towers & Construction Wings</h3>
              <p className="text-slate-400 text-[11px]">Building structures under active project execution</p>
            </div>
            <button 
              onClick={() => onNavigate('towers')}
              className="text-xs font-bold text-amber-400 hover:underline flex items-center gap-1"
            >
              Manage Towers <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
          </div>

          {towers.length === 0 ? (
            <div className="text-center py-8 text-slate-500 space-y-2">
              <Building className="h-8 w-8 mx-auto text-slate-600" />
              <p>No towers added to this project yet.</p>
              <button 
                onClick={() => onNavigate('towers')}
                className="px-3 py-1.5 rounded-lg bg-amber-500 text-slate-950 font-bold text-xs"
              >
                + Add Tower / Wing
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {towers.map(t => (
                <div key={t.id} className="p-3.5 rounded-2xl bg-slate-950 border border-slate-800 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-white text-sm">{t.name}</span>
                    <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono">
                      {t.floors_count} Floors
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-slate-400 text-[11px]">
                    <span>{t.units_count} Total Units</span>
                    <span className="text-amber-400 font-bold">{t.current_progress}% Done</span>
                  </div>
                  <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
                    <div className="bg-amber-500 h-full rounded-full" style={{ width: `${t.current_progress}%` }} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Quick Builder Operations */}
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-3 shadow-sm text-xs flex flex-col justify-between">
          <div>
            <h3 className="text-sm font-bold text-white mb-1">Quick Builder Operations</h3>
            <p className="text-slate-400 text-[11px] mb-4">Direct shortcuts to input real site data</p>

            <div className="space-y-2">
              <button 
                onClick={() => onNavigate('sales')}
                className="w-full text-left p-2.5 rounded-xl bg-slate-950 border border-slate-800 hover:border-slate-700 flex items-center justify-between text-slate-200 transition"
              >
                <div className="flex items-center gap-2">
                  <ShoppingBag className="h-4 w-4 text-amber-400" />
                  <span>Book Customer / Record Payment</span>
                </div>
                <ArrowUpRight className="h-3.5 w-3.5 text-slate-500" />
              </button>

              <button 
                onClick={() => onNavigate('tasks')}
                className="w-full text-left p-2.5 rounded-xl bg-slate-950 border border-slate-800 hover:border-slate-700 flex items-center justify-between text-slate-200 transition"
              >
                <div className="flex items-center gap-2">
                  <HardHat className="h-4 w-4 text-blue-400" />
                  <span>Add Construction Task / Milestone</span>
                </div>
                <ArrowUpRight className="h-3.5 w-3.5 text-slate-500" />
              </button>

              <button 
                onClick={() => onNavigate('finance')}
                className="w-full text-left p-2.5 rounded-xl bg-slate-950 border border-slate-800 hover:border-slate-700 flex items-center justify-between text-slate-200 transition"
              >
                <div className="flex items-center gap-2">
                  <DollarSign className="h-4 w-4 text-emerald-400" />
                  <span>Record Material / Labor Expense</span>
                </div>
                <ArrowUpRight className="h-3.5 w-3.5 text-slate-500" />
              </button>

              <button 
                onClick={() => onNavigate('daily-reports')}
                className="w-full text-left p-2.5 rounded-xl bg-slate-950 border border-slate-800 hover:border-slate-700 flex items-center justify-between text-slate-200 transition"
              >
                <div className="flex items-center gap-2">
                  <Calendar className="h-4 w-4 text-purple-400" />
                  <span>Submit Daily Site Log</span>
                </div>
                <ArrowUpRight className="h-3.5 w-3.5 text-slate-500" />
              </button>
            </div>
          </div>

          <div className="pt-3 border-t border-slate-800 text-[10px] text-slate-500 text-center">
            All figures recalculate dynamically in real-time.
          </div>
        </div>
      </div>
    </div>
  );
};
