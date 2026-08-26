import os
from pathlib import Path

def write(filepath, content):
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"Wrote {filepath}")

# 1. src/pages/Dashboard.tsx
write("frontend/src/pages/Dashboard.tsx", '''
import React from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { 
  Building2, Building, Layers, Users, DollarSign, ShieldAlert, 
  Plus, CheckCircle2, TrendingUp, Sparkles, FolderKanban, ShoppingBag, 
  ArrowUpRight, AlertTriangle, HardHat, Calendar
} from 'lucide-react';
import { formatINR, formatNumber } from '../../utils/formatters';

interface DashboardProps {
  onNavigate: (tab: string) => void;
  onOpenCreateProject: () => void;
  onOpenAssistant: () => void;
}

export const Dashboard: React.FC<DashboardProps> = ({ onNavigate, onOpenCreateProject, onOpenAssistant }) => {
  const { company, projects, selectedProject, metrics, towers, units, customers } = useBuilderData();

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
''')

# 2. src/pages/TowersPage.tsx
write("frontend/src/pages/TowersPage.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Building, Plus, Trash2, Layers, CheckCircle2, Sliders, ArrowRight } from 'lucide-react';

export const TowersPage: React.FC = () => {
  const { selectedProject, towers, addTower, deleteTower, updateTower, bulkGenerateFloors, bulkGenerateUnits } = useBuilderData();
  const [showAddTower, setShowAddTower] = useState(false);
  const [name, setName] = useState('Tower A');
  const [floorsCount, setFloorsCount] = useState(20);
  const [unitsPerFloor, setUnitsPerFloor] = useState(4);
  const [bhk, setBhk] = useState('2 BHK');
  const [carpet, setCarpet] = useState(700);
  const [basePrice, setBasePrice] = useState(6500000);

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  const handleCreateTower = (e: React.FormEvent) => {
    e.preventDefault();
    const created = addTower({
      project_id: selectedProject.id,
      name: name.trim() || 'Tower A',
      floors_count: Number(floorsCount),
      units_count: Number(floorsCount) * Number(unitsPerFloor),
      tower_type: 'Residential',
      current_progress: 0
    });

    bulkGenerateFloors(created.id, Number(floorsCount), Number(unitsPerFloor));
    bulkGenerateUnits({
      projectId: selectedProject.id,
      towerId: created.id,
      startFloor: 1,
      endFloor: Number(floorsCount),
      flatsPerFloor: Number(unitsPerFloor),
      bhk: bhk,
      carpetArea: Number(carpet),
      basePrice: Number(basePrice),
      otherCharges: 350000
    });

    setShowAddTower(false);
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Building className="h-5 w-5 text-amber-400" />
            Towers & Buildings Configuration
          </h2>
          <p className="text-xs text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Define building wings, storey heights, and unit capacities
          </p>
        </div>
        <button
          onClick={() => setShowAddTower(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
        >
          <Plus className="h-4 w-4" /> Add Tower
        </button>
      </div>

      {towers.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <Building className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No towers created yet</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">Add your first tower (e.g. Tower A, Wing 1) to configure floors and generate flats automatically.</p>
          </div>
          <button
            onClick={() => setShowAddTower(true)}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs"
          >
            + Add First Tower
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {towers.map(t => (
            <div key={t.id} className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-4 shadow-sm text-xs flex flex-col justify-between">
              <div className="space-y-3">
                <div className="flex items-start justify-between">
                  <div>
                    <h3 className="text-base font-bold text-white">{t.name}</h3>
                    <span className="text-[10px] text-amber-400 uppercase font-mono">{t.tower_type}</span>
                  </div>
                  <button 
                    onClick={() => deleteTower(t.id)}
                    className="p-1 text-slate-500 hover:text-rose-400 transition"
                    title="Delete Tower"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>

                <div className="grid grid-cols-2 gap-2 p-3 rounded-2xl bg-slate-950 border border-slate-800">
                  <div>
                    <span className="text-slate-500">Floors / Storeys:</span>
                    <div className="font-bold text-slate-200 text-sm mt-0.5">{t.floors_count} Levels</div>
                  </div>
                  <div>
                    <span className="text-slate-500">Flats / Units:</span>
                    <div className="font-bold text-slate-200 text-sm mt-0.5">{t.units_count} Units</div>
                  </div>
                </div>

                {/* Progress Control */}
                <div>
                  <div className="flex items-center justify-between text-[11px] mb-1">
                    <span className="text-slate-400">Construction Progress:</span>
                    <strong className="text-amber-400">{t.current_progress}%</strong>
                  </div>
                  <input
                    type="range"
                    min="0"
                    max="100"
                    value={t.current_progress}
                    onChange={(e) => updateTower(t.id, { current_progress: Number(e.target.value) })}
                    className="w-full accent-amber-500 cursor-pointer"
                  />
                </div>
              </div>

              <div className="pt-3 border-t border-slate-800 text-[11px] text-slate-500 flex items-center justify-between">
                <span>Floors & Units active in inventory</span>
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Add Tower Modal */}
      {showAddTower && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white">Add Tower & Generate Flats</h3>
            <form onSubmit={handleCreateTower} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Tower / Wing Name</label>
                <input required value={name} onChange={e => setName(e.target.value)} placeholder="e.g. Tower A" className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Total Storeys / Floors</label>
                  <input type="number" required value={floorsCount} onChange={e => setFloorsCount(Number(e.target.value))} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Flats per Floor</label>
                  <input type="number" required value={unitsPerFloor} onChange={e => setUnitsPerFloor(Number(e.target.value))} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div className="grid grid-cols-3 gap-2">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">BHK</label>
                  <select value={bhk} onChange={e => setBhk(e.target.value)} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-2 py-2 text-slate-100">
                    <option value="1 BHK">1 BHK</option>
                    <option value="2 BHK">2 BHK</option>
                    <option value="3 BHK">3 BHK</option>
                    <option value="4 BHK">4 BHK</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Carpet (sq.ft)</label>
                  <input type="number" value={carpet} onChange={e => setCarpet(Number(e.target.value))} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-2 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Base Price (₹)</label>
                  <input type="number" value={basePrice} onChange={e => setBasePrice(Number(e.target.value))} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-2 py-2 text-slate-100" />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddTower(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Create & Generate Units</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
''')

# 3. src/pages/UnitInventoryPage.tsx
write("frontend/src/pages/UnitInventoryPage.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Unit, UnitStatus } from '../../types';
import { Building2, Plus, Filter, Search, CheckCircle2, User, DollarSign, Trash2 } from 'lucide-react';
import { formatINR, formatNumber } from '../../utils/formatters';

export const UnitInventoryPage: React.FC = () => {
  const { selectedProject, towers, units, addUnit, updateUnitStatus, deleteUnit } = useBuilderData();
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [towerFilter, setTowerFilter] = useState<string>('all');
  const [searchTerm, setSearchTerm] = useState('');
  const [showAddModal, setShowAddModal] = useState(false);

  const [form, setForm] = useState({
    flat_no: '',
    tower_id: towers[0]?.id || '',
    floor_number: 1,
    bhk: '2 BHK',
    carpet_area: 750,
    base_price: 6500000,
    other_charges: 300000,
    facing: 'East',
    parking: '1 Covered',
    status: 'available' as UnitStatus
  });

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  const handleAddUnit = (e: React.FormEvent) => {
    e.preventDefault();
    addUnit({
      project_id: selectedProject.id,
      tower_id: form.tower_id || towers[0]?.id || 'T1',
      flat_no: form.flat_no.trim(),
      floor_number: Number(form.floor_number),
      bhk: form.bhk,
      carpet_area: Number(form.carpet_area),
      built_up_area: Math.round(Number(form.carpet_area) * 1.25),
      super_built_up_area: Math.round(Number(form.carpet_area) * 1.45),
      facing: form.facing,
      parking: form.parking,
      base_price: Number(form.base_price),
      other_charges: Number(form.other_charges),
      total_price: Number(form.base_price) + Number(form.other_charges),
      status: form.status
    });
    setShowAddModal(false);
  };

  const filtered = units.filter(u => {
    const matchProj = u.project_id === selectedProject.id;
    const matchStatus = statusFilter === 'all' || u.status === statusFilter;
    const matchTower = towerFilter === 'all' || u.tower_id === towerFilter;
    const matchSearch = u.flat_no.toLowerCase().includes(searchTerm.toLowerCase()) || u.bhk.toLowerCase().includes(searchTerm.toLowerCase());
    return matchProj && matchStatus && matchTower && matchSearch;
  });

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Building2 className="h-5 w-5 text-blue-400" />
            Flats & Unit Inventory Management
          </h2>
          <p className="text-xs text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Real-time status matrix across all towers ({units.length} total units)
          </p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
        >
          <Plus className="h-4 w-4" /> Add Unit
        </button>
      </div>

      {/* Filters & Search */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="relative">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
          <input
            type="text"
            value={searchTerm}
            onChange={e => setSearchTerm(e.target.value)}
            placeholder="Search flat no (e.g. A-101, 3 BHK)..."
            className="w-full pl-9 pr-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-xs text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
          />
        </div>

        <select
          value={towerFilter}
          onChange={e => setTowerFilter(e.target.value)}
          className="py-2 px-3 rounded-xl bg-slate-900 border border-slate-800 text-xs text-slate-200 focus:border-amber-500 focus:outline-none"
        >
          <option value="all">All Towers / Wings</option>
          {towers.map(t => (
            <option key={t.id} value={t.id}>{t.name}</option>
          ))}
        </select>

        <select
          value={statusFilter}
          onChange={e => setStatusFilter(e.target.value)}
          className="py-2 px-3 rounded-xl bg-slate-900 border border-slate-800 text-xs text-slate-200 focus:border-amber-500 focus:outline-none"
        >
          <option value="all">All Statuses ({units.length})</option>
          <option value="available">🟢 Available</option>
          <option value="hold">🟡 On Hold</option>
          <option value="booked">🟠 Booked</option>
          <option value="sold">🟣 Sold</option>
        </select>
      </div>

      {units.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <Building2 className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No units added yet</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">Set up towers and floors or click below to manually add unit inventory.</p>
          </div>
          <button
            onClick={() => setShowAddModal(true)}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs"
          >
            + Add First Unit
          </button>
        </div>
      ) : (
        /* Inventory Matrix Grid */
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4 text-xs">
          {filtered.map(unit => {
            const tower = towers.find(t => t.id === unit.tower_id);
            return (
              <div 
                key={unit.id}
                className="rounded-2xl border border-slate-800 bg-slate-900 p-4 space-y-3 shadow-sm hover:border-slate-700 transition flex flex-col justify-between"
              >
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-white text-base">{unit.flat_no}</span>
                    <select
                      value={unit.status}
                      onChange={(e) => updateUnitStatus(unit.id, e.target.value as UnitStatus)}
                      className={`text-[10px] font-bold uppercase rounded-lg px-2 py-0.5 border cursor-pointer ${
                        unit.status === 'available' ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30' :
                        unit.status === 'booked' ? 'bg-amber-500/20 text-amber-300 border-amber-500/30' :
                        unit.status === 'sold' ? 'bg-purple-500/20 text-purple-300 border-purple-500/30' :
                        'bg-slate-800 text-slate-400 border-slate-700'
                      }`}
                    >
                      <option value="available">Available</option>
                      <option value="hold">On Hold</option>
                      <option value="booked">Booked</option>
                      <option value="sold">Sold</option>
                      <option value="cancelled">Cancelled</option>
                    </select>
                  </div>

                  <div className="text-[11px] text-slate-400">
                    {tower?.name || 'Main Tower'} • Floor {unit.floor_number} • <strong className="text-slate-200">{unit.bhk}</strong>
                  </div>

                  <div className="grid grid-cols-2 gap-2 p-2.5 rounded-xl bg-slate-950 border border-slate-800/80 text-[11px]">
                    <div>
                      <span className="text-slate-500">Carpet Area:</span>
                      <div className="font-semibold text-slate-200">{unit.carpet_area} sq.ft</div>
                    </div>
                    <div>
                      <span className="text-slate-500">Total Price:</span>
                      <div className="font-bold text-emerald-400 font-mono">{formatINR(unit.total_price)}</div>
                    </div>
                  </div>
                </div>

                <div className="pt-2 border-t border-slate-800 flex items-center justify-between text-[11px] text-slate-500">
                  <span>Facing: {unit.facing || 'East'}</span>
                  <button 
                    onClick={() => deleteUnit(unit.id)}
                    className="p-1 text-slate-500 hover:text-rose-400"
                    title="Delete unit"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Add Unit Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white">Add Unit to Inventory</h3>
            <form onSubmit={handleAddUnit} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Flat / Unit No</label>
                  <input required placeholder="e.g. A-1204" value={form.flat_no} onChange={e => setForm({...form, flat_no: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Tower</label>
                  <select value={form.tower_id} onChange={e => setForm({...form, tower_id: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    {towers.map(t => (
                      <option key={t.id} value={t.id}>{t.name}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-2">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Floor No</label>
                  <input type="number" required value={form.floor_number} onChange={e => setForm({...form, floor_number: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-2 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">BHK</label>
                  <select value={form.bhk} onChange={e => setForm({...form, bhk: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-2 py-2 text-slate-100">
                    <option value="1 BHK">1 BHK</option>
                    <option value="2 BHK">2 BHK</option>
                    <option value="3 BHK">3 BHK</option>
                    <option value="4 BHK">4 BHK</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Carpet (sq.ft)</label>
                  <input type="number" required value={form.carpet_area} onChange={e => setForm({...form, carpet_area: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-2 py-2 text-slate-100" />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Base Price (₹)</label>
                  <input type="number" required value={form.base_price} onChange={e => setForm({...form, base_price: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Other Charges (₹)</label>
                  <input type="number" value={form.other_charges} onChange={e => setForm({...form, other_charges: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Save Unit</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
''')

# 4. src/pages/SalesCustomersPage.tsx
write("frontend/src/pages/SalesCustomersPage.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Customer, PaymentMethod } from '../../types';
import { ShoppingBag, Plus, DollarSign, Calendar, User, Phone, CheckCircle2, CreditCard, Trash2 } from 'lucide-react';
import { formatINR, formatDate } from '../../utils/formatters';

export const SalesCustomersPage: React.FC = () => {
  const { selectedProject, towers, units, customers, payments, addCustomer, deleteCustomer, addPayment } = useBuilderData();
  const [showAddCustomer, setShowAddCustomer] = useState(false);
  const [showAddPayment, setShowAddPayment] = useState(false);
  const [selectedCustForPayment, setSelectedCustForPayment] = useState<Customer | null>(null);

  const [custForm, setCustForm] = useState({
    name: '',
    phone: '',
    email: '',
    address: '',
    pan: '',
    tower_id: towers[0]?.id || '',
    unit_id: '',
    agreement_value: 7500000,
    booking_date: new Date().toISOString().split('T')[0],
    booking_amount: 500000,
    payment_plan: 'Construction Linked Plan (CLP)'
  });

  const [payForm, setPayForm] = useState({
    amount: 500000,
    date: new Date().toISOString().split('T')[0],
    payment_method: 'Bank Transfer' as PaymentMethod,
    transaction_ref: '',
    notes: 'Installment payment',
    receipt_no: `RCP-${Date.now().toString().slice(-4)}`
  });

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  const handleCreateCustomer = (e: React.FormEvent) => {
    e.preventDefault();
    if (!custForm.name.trim() || !custForm.phone.trim()) {
      alert('Please fill customer name and phone');
      return;
    }

    addCustomer({
      project_id: selectedProject.id,
      tower_id: custForm.tower_id || towers[0]?.id || '',
      unit_id: custForm.unit_id || units[0]?.id || '',
      name: custForm.name.trim(),
      phone: custForm.phone.trim(),
      email: custForm.email.trim(),
      address: custForm.address,
      pan: custForm.pan,
      agreement_value: Number(custForm.agreement_value),
      booking_date: custForm.booking_date,
      booking_amount: Number(custForm.booking_amount),
      payment_plan: custForm.payment_plan
    });

    setShowAddCustomer(false);
  };

  const handleRecordPayment = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCustForPayment) return;
    addPayment({
      customer_id: selectedCustForPayment.id,
      unit_id: selectedCustForPayment.unit_id,
      amount: Number(payForm.amount),
      date: payForm.date,
      payment_method: payForm.payment_method,
      transaction_ref: payForm.transaction_ref,
      notes: payForm.notes,
      receipt_no: payForm.receipt_no
    });
    setShowAddPayment(false);
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <ShoppingBag className="h-5 w-5 text-amber-400" />
            Customer Sales & Payment Collections
          </h2>
          <p className="text-xs text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Record flat bookings, collect installments, and track outstanding balances
          </p>
        </div>
        <button
          onClick={() => setShowAddCustomer(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
        >
          <Plus className="h-4 w-4" /> Add Customer Booking
        </button>
      </div>

      {customers.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <ShoppingBag className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No customer bookings yet</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">Book your first flat, record initial token deposits, and track construction-linked installments.</p>
          </div>
          <button
            onClick={() => setShowAddCustomer(true)}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs"
          >
            + Add First Customer
          </button>
        </div>
      ) : (
        <div className="space-y-4">
          {customers.map(cust => {
            const unit = units.find(u => u.id === cust.unit_id);
            const custPayments = payments.filter(p => p.customer_id === cust.id);
            const totalPaid = custPayments.reduce((s, p) => s + (p.amount || 0), 0);
            const outstanding = Math.max(0, cust.agreement_value - totalPaid);

            return (
              <div key={cust.id} className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-4 shadow-sm text-xs">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-slate-800">
                  <div className="flex items-center gap-3">
                    <div className="h-10 w-10 rounded-2xl bg-amber-500/10 text-amber-400 flex items-center justify-center font-bold text-sm">
                      <User className="h-5 w-5" />
                    </div>
                    <div>
                      <h3 className="font-bold text-white text-base">{cust.name}</h3>
                      <div className="text-[11px] text-slate-400">
                        {cust.phone} • {cust.email} • Booked on {formatDate(cust.booking_date)}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => { setSelectedCustForPayment(cust); setShowAddPayment(true); }}
                      className="px-3.5 py-1.5 rounded-xl bg-emerald-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1"
                    >
                      <DollarSign className="h-4 w-4" /> Record Payment
                    </button>
                    <button
                      onClick={() => deleteCustomer(cust.id)}
                      className="p-1.5 rounded-xl bg-slate-800 text-slate-400 hover:text-rose-400"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                {/* Financial Summary Strip */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-3.5 rounded-2xl bg-slate-950 border border-slate-800 text-xs">
                  <div>
                    <span className="text-slate-500">Allotted Unit:</span>
                    <div className="font-bold text-amber-400 text-sm mt-0.5">{unit?.flat_no || 'Flat Unit'}</div>
                  </div>
                  <div>
                    <span className="text-slate-500">Agreement Value:</span>
                    <div className="font-bold text-white text-sm mt-0.5">{formatINR(cust.agreement_value)}</div>
                  </div>
                  <div>
                    <span className="text-slate-500">Total Collected:</span>
                    <div className="font-bold text-emerald-400 text-sm mt-0.5">{formatINR(totalPaid)}</div>
                  </div>
                  <div>
                    <span className="text-slate-500">Total Outstanding:</span>
                    <div className="font-bold text-rose-400 text-sm mt-0.5">{formatINR(outstanding)}</div>
                  </div>
                </div>

                {/* Recent Payments Breakdown */}
                {custPayments.length > 0 && (
                  <div className="space-y-1.5">
                    <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Payment Transaction History</span>
                    <div className="divide-y divide-slate-800/80 border border-slate-800/60 rounded-xl overflow-hidden text-[11px]">
                      {custPayments.map(pay => (
                        <div key={pay.id} className="p-2.5 bg-slate-950/60 flex items-center justify-between">
                          <div className="flex items-center gap-2">
                            <CreditCard className="h-3.5 w-3.5 text-emerald-400" />
                            <span className="text-slate-300">{pay.payment_method} ({pay.receipt_no || 'Receipt'})</span>
                            <span className="text-slate-500 text-[10px]">{formatDate(pay.date)}</span>
                          </div>
                          <span className="font-mono font-bold text-emerald-400">{formatINR(pay.amount)}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Add Customer Modal */}
      {showAddCustomer && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 overflow-y-auto">
          <div className="w-full max-w-lg rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs my-8">
            <h3 className="text-base font-bold text-white">Add Customer & Book Flat</h3>
            <form onSubmit={handleCreateCustomer} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Customer Full Name *</label>
                  <input required placeholder="e.g. Vikramaditya Sharma" value={custForm.name} onChange={e => setCustForm({...custForm, name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Phone Number *</label>
                  <input required placeholder="+91 98765 00000" value={custForm.phone} onChange={e => setCustForm({...custForm, phone: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Email Address</label>
                  <input type="email" placeholder="customer@gmail.com" value={custForm.email} onChange={e => setCustForm({...custForm, email: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">PAN Card Number</label>
                  <input placeholder="ABCDE1234F" value={custForm.pan} onChange={e => setCustForm({...custForm, pan: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 uppercase font-mono" />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Select Flat to Book</label>
                  <select 
                    value={custForm.unit_id} 
                    onChange={e => {
                      const u = units.find(unit => unit.id === e.target.value);
                      setCustForm({
                        ...custForm, 
                        unit_id: e.target.value,
                        agreement_value: u?.total_price || custForm.agreement_value
                      });
                    }} 
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                  >
                    <option value="">Select an available flat...</option>
                    {units.map(u => (
                      <option key={u.id} value={u.id}>{u.flat_no} ({u.bhk} - {formatINR(u.total_price)})</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Agreement Value (₹)</label>
                  <input type="number" required value={custForm.agreement_value} onChange={e => setCustForm({...custForm, agreement_value: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Booking Date</label>
                  <input type="date" required value={custForm.booking_date} onChange={e => setCustForm({...custForm, booking_date: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Initial Deposit Token (₹)</label>
                  <input type="number" value={custForm.booking_amount} onChange={e => setCustForm({...custForm, booking_amount: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddCustomer(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Confirm Booking</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Record Payment Modal */}
      {showAddPayment && selectedCustForPayment && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white">Record Customer Payment</h3>
            <p className="text-slate-400">Customer: <strong className="text-white">{selectedCustForPayment.name}</strong></p>
            <form onSubmit={handleRecordPayment} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Payment Amount (₹ INR) *</label>
                <input type="number" required value={payForm.amount} onChange={e => setPayForm({...payForm, amount: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono text-sm" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Payment Method</label>
                  <select value={payForm.payment_method} onChange={e => setPayForm({...payForm, payment_method: e.target.value as PaymentMethod})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    <option value="Bank Transfer">Bank Transfer (NEFT/RTGS/IMPS)</option>
                    <option value="UPI">UPI / QR Code</option>
                    <option value="Cheque">Cheque</option>
                    <option value="Cash">Cash</option>
                    <option value="Other">Other</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Payment Date</label>
                  <input type="date" required value={payForm.date} onChange={e => setPayForm({...payForm, date: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Transaction Ref / UTR / Cheque No</label>
                <input placeholder="e.g. UTR-20260824-998811" value={payForm.transaction_ref} onChange={e => setPayForm({...payForm, transaction_ref: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddPayment(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-emerald-500 text-slate-950 font-bold hover:brightness-110">Save Payment</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
''')

print("Created Dashboard, Towers, Inventory, and Sales pages.")
