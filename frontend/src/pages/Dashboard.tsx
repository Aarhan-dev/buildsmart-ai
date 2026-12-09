import React from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { 
  Building2, Building, Layers, Users, DollarSign, ShieldAlert, 
  Plus, CheckCircle2, TrendingUp, Sparkles, FolderKanban, ShoppingBag, 
  ArrowUpRight, AlertTriangle, HardHat, Calendar, Activity, PieChart as PieIcon, 
  BarChart3, ShieldCheck, History, Video, ArrowRight
} from 'lucide-react';
import { formatINR, formatNumber } from '../utils/formatters';
import { 
  ResponsiveContainer, AreaChart, Area, BarChart, Bar, 
  PieChart, Pie, Cell, XAxis, YAxis, Tooltip, Legend, CartesianGrid 
} from 'recharts';
import { DashboardSkeleton } from '../components/common/Skeleton';

interface DashboardProps {
  onNavigate: (tab: string) => void;
  onOpenCreateProject: () => void;
  onOpenAssistant: () => void;
}

export const Dashboard: React.FC<DashboardProps> = ({ onNavigate, onOpenCreateProject, onOpenAssistant }) => {
  const { 
    company, projects, selectedProject, metrics, towers, units, 
    customers, expenses, cameras, incidents, activityLogs, workspaceLoading 
  } = useBuilderData();

  // Only block on the skeleton when there is nothing cached to show; otherwise render the
  // cached workspace immediately while the cloud copy refreshes in the background.
  if (workspaceLoading && projects.length === 0) {
    return (
      <div className="p-6 max-w-7xl mx-auto space-y-6">
        <DashboardSkeleton />
      </div>
    );
  }

  if (projects.length === 0) {
    return (
      <div className="p-8 max-w-4xl mx-auto min-h-[70vh] flex flex-col items-center justify-center text-center space-y-6 animate-fade-in-up">
        <div className="flex h-16 w-16 items-center justify-center rounded-3xl bg-amber-500/10 border border-amber-500/30 text-amber-400 shadow-xl shadow-amber-500/10 animate-float-slow">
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
          <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800 space-y-1 card-hover-effect">
            <span className="font-bold text-slate-200">1. Project & Towers</span>
            <p className="text-slate-400 text-[11px]">Define RERA project codes, towers, and storeys.</p>
          </div>
          <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800 space-y-1 card-hover-effect">
            <span className="font-bold text-slate-200">2. Flat Inventory</span>
            <p className="text-slate-400 text-[11px]">Bulk generate 1/2/3 BHK units with carpet areas and base pricing.</p>
          </div>
          <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800 space-y-1 card-hover-effect">
            <span className="font-bold text-slate-200">3. Sales & Collections</span>
            <p className="text-slate-400 text-[11px]">Book customer agreements, record UPI/Cheque payments and track dues.</p>
          </div>
        </div>
      </div>
    );
  }

  // --- Real Inventory Status Breakdown ---
  const inventoryData = [
    { name: 'Available', value: metrics.availableUnits, color: '#10b981' },
    { name: 'Hold', value: metrics.holdUnits, color: '#3b82f6' },
    { name: 'Booked', value: metrics.bookedUnits, color: '#f59e0b' },
    { name: 'Sold', value: metrics.soldUnits, color: '#a855f7' },
  ].filter(d => d.value > 0);

  // --- Real Cashflow Trend Data from Central Metrics Engine ---
  const cashflowData = metrics.cashflowTrend || [];

  // --- Real Tower Progress Data from Central Metrics Engine ---
  const towerProgressData = metrics.towerProgressList || [];

  // Real Camera & Safety metrics
  const activeCamerasCount = cameras.filter(c => c.status === 'online').length;
  const recentLogs = activityLogs.slice(0, 5);

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs animate-fade-in-up">
      {/* Top Banner with Glassmorphism */}
      <div className="rounded-3xl border border-amber-500/30 bg-gradient-to-r from-amber-500/15 via-slate-900 to-slate-950 p-6 shadow-2xl flex flex-col md:flex-row items-start md:items-center justify-between gap-4 glass-panel-glow">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <span className="px-2.5 py-0.5 rounded-md bg-amber-500 text-slate-950 text-[10px] font-black uppercase tracking-wider shadow-sm">
              {company?.name || 'Builder Platform'}
            </span>
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              {selectedProject ? `${selectedProject.name} (${selectedProject.project_code || 'RERA'})` : 'Consolidated Portfolio Overview'}
            </h2>
          </div>
          <p className="text-xs text-slate-300 max-w-2xl">
            {selectedProject ? selectedProject.location : 'Consolidated corporate portfolio metrics across all ongoing real-estate projects'}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={onOpenCreateProject}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 font-semibold text-xs transition border border-slate-700 active:scale-95"
          >
            <Plus className="h-4 w-4 text-amber-400" />
            <span>New Project</span>
          </button>
          <button
            onClick={onOpenAssistant}
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs shadow-lg shadow-amber-500/20 hover:brightness-110 transition active:scale-95"
          >
            <Sparkles className="h-4 w-4" />
            <span>AI Assistant</span>
          </button>
        </div>
      </div>

      {/* Row 1: Executive KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
        {/* Total Units / Inventory */}
        <div 
          onClick={() => onNavigate('inventory')}
          className="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 hover:border-blue-500/50 transition cursor-pointer space-y-3 card-hover-effect shadow-md"
        >
          <div className="flex items-center justify-between text-slate-400">
            <span className="font-semibold text-slate-300">Unit / Flat Inventory</span>
            <div className="p-2 rounded-xl bg-blue-500/10 text-blue-400 border border-blue-500/20">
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
          <div className="h-2 w-full bg-slate-800 rounded-full overflow-hidden flex shadow-inner">
            <div className="bg-emerald-500 h-full transition-all duration-500" style={{ width: `${metrics.totalUnits ? (metrics.availableUnits/metrics.totalUnits)*100 : 0}%` }} />
            <div className="bg-amber-500 h-full transition-all duration-500" style={{ width: `${metrics.totalUnits ? (metrics.bookedUnits/metrics.totalUnits)*100 : 0}%` }} />
            <div className="bg-purple-500 h-full transition-all duration-500" style={{ width: `${metrics.totalUnits ? (metrics.soldUnits/metrics.totalUnits)*100 : 0}%` }} />
          </div>
        </div>

        {/* Sales Value & Agreements */}
        <div 
          onClick={() => onNavigate('sales')}
          className="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 hover:border-amber-500/50 transition cursor-pointer space-y-3 card-hover-effect shadow-md"
        >
          <div className="flex items-center justify-between text-slate-400">
            <span className="font-semibold text-slate-300">Agreement Sales Value</span>
            <div className="p-2 rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/20">
              <ShoppingBag className="h-4 w-4" />
            </div>
          </div>
          <div>
            <span className="text-2xl font-black text-amber-400">{formatINR(metrics.agreementValue)}</span>
            <div className="text-[11px] text-slate-400 mt-1">
              {customers.length} Booked Customer Agreements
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
          className="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 hover:border-emerald-500/50 transition cursor-pointer space-y-3 card-hover-effect shadow-md"
        >
          <div className="flex items-center justify-between text-slate-400">
            <span className="font-semibold text-slate-300">Construction Budget</span>
            <div className="p-2 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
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
            <span className="text-slate-300 font-mono font-bold">{metrics.totalBudget ? Math.round((metrics.totalSpent / metrics.totalBudget) * 100) : 0}% Burn</span>
          </div>
        </div>

        {/* Workforce & Site Presence */}
        <div 
          onClick={() => onNavigate('workforce')}
          className="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 hover:border-purple-500/50 transition cursor-pointer space-y-3 card-hover-effect shadow-md"
        >
          <div className="flex items-center justify-between text-slate-400">
            <span className="font-semibold text-slate-300">Workforce on Site</span>
            <div className="p-2 rounded-xl bg-purple-500/10 text-purple-400 border border-purple-500/20">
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
            <span className="text-emerald-400 font-bold flex items-center gap-1">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-ping"></span> Live Roster
            </span>
          </div>
        </div>
      </div>

      {/* Row 2: Interactive Visual Analytics Hub */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Left 2 Cols: Cash Flow & Sales Burn Trajectory AreaChart */}
        <div className="lg:col-span-2 rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-4 shadow-xl">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-slate-800">
            <div>
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-emerald-400" />
                Financial Trajectory: Sales, Collections & Capital Burn
              </h3>
              <p className="text-slate-400 text-[11px]">Real transaction timeline from booked agreements, collections, and civil expenses</p>
            </div>
            <button 
              onClick={() => onNavigate('finance')} 
              className="text-amber-400 hover:text-amber-300 font-bold text-[11px] flex items-center gap-1 transition self-start sm:self-auto"
            >
              <span>Detailed Ledger</span>
              <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="h-64 w-full pt-2">
            {cashflowData.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center space-y-2 text-slate-500">
                <DollarSign className="h-8 w-8 text-slate-600" />
                <div className="text-xs font-semibold text-slate-400">No Transaction Data Yet</div>
                <p className="text-[10px] text-slate-500 max-w-xs">Record customer payments and site expenses to populate real monthly cashflow curves.</p>
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={cashflowData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                  <defs>
                    <linearGradient id="colorAgreements" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#f59e0b" stopOpacity={0.4}/>
                      <stop offset="95%" stopColor="#f59e0b" stopOpacity={0.0}/>
                    </linearGradient>
                    <linearGradient id="colorCollections" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#10b981" stopOpacity={0.4}/>
                      <stop offset="95%" stopColor="#10b981" stopOpacity={0.0}/>
                    </linearGradient>
                    <linearGradient id="colorExpenses" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#ec4899" stopOpacity={0.4}/>
                      <stop offset="95%" stopColor="#ec4899" stopOpacity={0.0}/>
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="month" stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <YAxis 
                    stroke="#64748b" 
                    tick={{ fill: '#94a3b8', fontSize: 11 }}
                    tickFormatter={(val) => `₹${(val / 100000).toFixed(0)}L`}
                  />
                  <Tooltip 
                    formatter={(val: any) => [`₹ ${Number(val).toLocaleString('en-IN')}`, '']}
                    contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '12px', fontSize: '11px' }}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '8px' }} />
                  <Area type="monotone" name="Agreements Booked" dataKey="agreements" stroke="#f59e0b" strokeWidth={2} fillOpacity={1} fill="url(#colorAgreements)" />
                  <Area type="monotone" name="Cash Collected" dataKey="collections" stroke="#10b981" strokeWidth={2} fillOpacity={1} fill="url(#colorCollections)" />
                  <Area type="monotone" name="Expenses Incurred" dataKey="expenses" stroke="#ec4899" strokeWidth={2} fillOpacity={1} fill="url(#colorExpenses)" />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        {/* Right 1 Col: Flat Inventory Status Donut Chart */}
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-4 shadow-xl flex flex-col justify-between">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <PieIcon className="h-4 w-4 text-blue-400" />
                Inventory Matrix
              </h3>
              <p className="text-slate-400 text-[11px]">Real-time unit availability breakdown</p>
            </div>
            <button 
              onClick={() => onNavigate('inventory')}
              className="text-amber-400 hover:text-amber-300 font-bold text-[11px] flex items-center gap-1 transition"
            >
              <span>View</span>
              <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
          </div>

          {inventoryData.length === 0 ? (
            <div className="h-48 w-full flex flex-col items-center justify-center text-center space-y-2 text-slate-500">
              <PieIcon className="h-8 w-8 text-slate-600" />
              <div className="text-xs font-semibold text-slate-400">No Flat Units Configured</div>
              <p className="text-[10px] text-slate-500 max-w-[160px]">Create towers and bulk generate units to see live availability.</p>
            </div>
          ) : (
            <>
              <div className="h-48 w-full relative flex items-center justify-center">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={inventoryData}
                      cx="50%"
                      cy="50%"
                      innerRadius={50}
                      outerRadius={75}
                      paddingAngle={4}
                      dataKey="value"
                    >
                      {inventoryData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip 
                      formatter={(val: any) => [`${val} Units`, '']}
                      contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '12px', fontSize: '11px' }}
                    />
                  </PieChart>
                </ResponsiveContainer>
                <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
                  <span className="text-xl font-black text-white">{metrics.totalUnits}</span>
                  <span className="text-[10px] text-slate-400 font-semibold">Total Flats</span>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2 pt-2 border-t border-slate-800">
                {inventoryData.map(item => (
                  <div key={item.name} className="flex items-center gap-2 p-1.5 rounded-xl bg-slate-950/60 border border-slate-800/80">
                    <div className="h-2.5 w-2.5 rounded-full shrink-0" style={{ backgroundColor: item.color }} />
                    <div className="truncate">
                      <div className="text-[10px] text-slate-400 truncate">{item.name}</div>
                      <div className="font-bold text-white text-xs">{item.value}</div>
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>

      </div>

      {/* Row 3: Tower Construction Progress & Live Site Activity Stream */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* Tower Construction Milestones BarChart */}
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-4 shadow-xl">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <Building className="h-4 w-4 text-amber-400" />
                Tower Construction Execution
              </h3>
              <p className="text-slate-400 text-[11px]">Real structural progress calculated from floor and task milestones</p>
            </div>
            <button 
              onClick={() => onNavigate('towers')}
              className="text-amber-400 hover:text-amber-300 font-bold text-[11px] flex items-center gap-1 transition"
            >
              <span>Manage Towers</span>
              <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="h-56 w-full pt-2">
            {towerProgressData.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center space-y-2 text-slate-500">
                <Building className="h-8 w-8 text-slate-600" />
                <div className="text-xs font-semibold text-slate-400">No Towers Configured Yet</div>
                <p className="text-[10px] text-slate-500 max-w-xs">Add your first tower in the Towers tab to track floor slabs and structural progress.</p>
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={towerProgressData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="name" stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <YAxis stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} domain={[0, 100]} unit="%" />
                  <Tooltip 
                    formatter={(val: any) => [`${val}% Completed`, 'Progress']}
                    contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '12px', fontSize: '11px' }}
                  />
                  <Bar dataKey="progress" fill="#f59e0b" radius={[8, 8, 0, 0]} barSize={36} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        {/* Real Live Audit & Activity Stream */}
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-4 shadow-xl flex flex-col justify-between">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <History className="h-4 w-4 text-amber-400" />
                Recent Audit Trail Stream
              </h3>
              <p className="text-slate-400 text-[11px]">Live verified activity & ledger updates</p>
            </div>
            <button 
              onClick={() => onNavigate('audit')}
              className="text-amber-400 hover:text-amber-300 font-bold text-[11px] flex items-center gap-1 transition"
            >
              <span>Full Audit Trail</span>
              <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="space-y-2.5 flex-1 overflow-y-auto max-h-56">
            {recentLogs.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center space-y-2 text-slate-500 py-6">
                <History className="h-8 w-8 text-slate-600" />
                <div className="text-xs font-semibold text-slate-400">No Recorded Events</div>
                <p className="text-[10px] text-slate-500">Operational actions will be logged here in real time.</p>
              </div>
            ) : (
              recentLogs.map((log) => (
                <div 
                  key={log.id} 
                  onClick={() => onNavigate('audit')}
                  className="p-2.5 rounded-xl bg-slate-950/60 border border-slate-800/80 hover:border-slate-700 flex items-center justify-between gap-3 cursor-pointer transition"
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <div className="w-6 h-6 rounded-full bg-amber-500/20 text-amber-300 font-bold flex items-center justify-center text-[10px] shrink-0 border border-amber-500/30">
                      {(log.user_name || 'U')[0].toUpperCase()}
                    </div>
                    <div className="min-w-0">
                      <div className="font-semibold text-white truncate text-xs">{log.action}</div>
                      <div className="text-slate-400 text-[11px] truncate">{log.details || log.new_value}</div>
                    </div>
                  </div>
                  <div className="text-[10px] font-mono text-slate-500 whitespace-nowrap">
                    {new Date(log.date).toLocaleDateString('en-IN', { month: 'short', day: 'numeric' })}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

      </div>

      {/* Row 4: Site Safety & Camera Status Card */}
      <div className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-4 shadow-xl">
        <div className="flex items-center justify-between pb-3 border-b border-slate-800">
          <div>
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-emerald-400" />
              Site Safety & Monitoring Status
            </h3>
            <p className="text-slate-400 text-[11px]">Real camera connectivity and site safety incidents</p>
          </div>
          <button 
            onClick={() => onNavigate('safety')}
            className="text-amber-400 hover:text-amber-300 font-bold text-[11px] flex items-center gap-1 transition"
          >
            <span>Safety Dashboard</span>
            <ArrowUpRight className="h-3.5 w-3.5" />
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="p-4 rounded-2xl bg-slate-950/60 border border-slate-800 flex items-center gap-3">
            <div className="p-3 rounded-xl bg-blue-500/10 text-blue-400 border border-blue-500/20">
              <Video className="w-5 h-5" />
            </div>
            <div>
              <div className="text-lg font-bold text-white font-mono">{activeCamerasCount} / {cameras.length}</div>
              <div className="text-[11px] text-slate-400">Active AI Cameras</div>
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-slate-950/60 border border-slate-800 flex items-center gap-3">
            <div className="p-3 rounded-xl bg-rose-500/10 text-rose-400 border border-rose-500/20">
              <ShieldAlert className="w-5 h-5" />
            </div>
            <div>
              <div className="text-lg font-bold text-rose-400 font-mono">{metrics.openIncidentsCount}</div>
              <div className="text-[11px] text-slate-400">Open Incidents Pending</div>
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-slate-950/60 border border-slate-800 flex items-center gap-3">
            <div className="p-3 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              <CheckCircle2 className="w-5 h-5" />
            </div>
            <div>
              <div className="text-lg font-bold text-emerald-400 font-mono">
                {incidents.filter(i => i.status === 'resolved').length}
              </div>
              <div className="text-[11px] text-slate-400">Resolved Safety Issues</div>
            </div>
          </div>
        </div>
      </div>

      {/* Row 5: Quick Operational Shortcuts */}
      <div className="rounded-3xl border border-slate-800 bg-slate-900/90 p-5 space-y-4">
        <div className="flex items-center justify-between pb-3 border-b border-slate-800">
          <div>
            <h3 className="text-sm font-bold text-white">Active Construction Modules & Navigation</h3>
            <p className="text-slate-400 text-[11px]">Direct shortcuts to site engineering and financial workflows</p>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          {[
            { id: 'towers', label: 'Towers & Wings', icon: Building, color: 'text-blue-400 bg-blue-500/10 border-blue-500/20' },
            { id: 'inventory', label: 'Flat Inventory', icon: Building2, color: 'text-amber-400 bg-amber-500/10 border-amber-500/20' },
            { id: 'sales', label: 'Sales & CRM', icon: ShoppingBag, color: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20' },
            { id: 'finance', label: 'Budget & Finance', icon: DollarSign, color: 'text-purple-400 bg-purple-500/10 border-purple-500/20' },
            { id: 'materials', label: 'Raw Materials', icon: Layers, color: 'text-cyan-400 bg-cyan-500/10 border-cyan-500/20' },
            { id: 'audit', label: 'Audit Ledger', icon: History, color: 'text-rose-400 bg-rose-500/10 border-rose-500/20' },
          ].map(module => {
            const Icon = module.icon;
            return (
              <button
                key={module.id}
                onClick={() => onNavigate(module.id)}
                className="p-3.5 rounded-2xl bg-slate-950 border border-slate-800 hover:border-amber-500/40 text-left space-y-2 card-hover-effect group transition"
              >
                <div className={`p-2 rounded-xl w-fit border ${module.color} group-hover:scale-105 transition`}>
                  <Icon className="h-4 w-4" />
                </div>
                <div className="font-bold text-slate-200 text-xs group-hover:text-amber-400 transition">{module.label}</div>
              </button>
            );
          })}
        </div>
      </div>

    </div>
  );
};
