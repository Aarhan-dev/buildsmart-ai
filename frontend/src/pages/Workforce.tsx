import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Worker } from '../types';
import { 
  Users, Plus, CheckCircle2, XCircle, Phone, HardHat, Trash2, 
  Search, Filter, PieChart as PieIcon, Activity, UserCheck, ShieldAlert
} from 'lucide-react';
import { formatDate } from '../utils/formatters';
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip } from 'recharts';

const ROLE_COLORS = [
  '#f59e0b', '#3b82f6', '#10b981', '#a855f7', 
  '#ec4899', '#06b6d4', '#f97316', '#6366f1'
];

export const Workforce: React.FC = () => {
  const { selectedProject, workers, addWorker, toggleWorkerPresence, deleteWorker } = useBuilderData();
  const [showAddModal, setShowAddModal] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [presenceFilter, setPresenceFilter] = useState<'all' | 'present' | 'absent'>('all');

  const [form, setForm] = useState({
    name: '',
    worker_code: '',
    role: 'Mason',
    phone: '',
    joining_date: new Date().toISOString().split('T')[0]
  });

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  const handleCreateWorker = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.name.trim()) return;
    addWorker({
      project_id: selectedProject.id,
      worker_code: form.worker_code.trim() || `WRK-${Date.now().toString().slice(-4)}`,
      name: form.name.trim(),
      role: form.role,
      phone: form.phone,
      joining_date: form.joining_date,
      status: 'active',
      is_currently_on_site: true,
      safety_violations_count: 0
    });
    setShowAddModal(false);
    setForm({
      name: '',
      worker_code: '',
      role: 'Mason',
      phone: '',
      joining_date: new Date().toISOString().split('T')[0]
    });
  };

  const projectWorkers = workers.filter(w => w.project_id === selectedProject.id);
  const onSiteWorkers = projectWorkers.filter(w => w.is_currently_on_site);
  const attendanceRate = projectWorkers.length > 0 ? Math.round((onSiteWorkers.length / projectWorkers.length) * 100) : 0;

  // Filter workers
  const filteredWorkers = projectWorkers.filter(w => {
    const matchSearch = w.name.toLowerCase().includes(searchTerm.toLowerCase()) || 
      w.worker_code.toLowerCase().includes(searchTerm.toLowerCase()) ||
      w.role.toLowerCase().includes(searchTerm.toLowerCase());
    const matchPresence = presenceFilter === 'all' 
      ? true 
      : presenceFilter === 'present' ? w.is_currently_on_site : !w.is_currently_on_site;
    return matchSearch && matchPresence;
  });

  // Trade / Role breakdown chart data
  const roleCounts: Record<string, number> = {};
  projectWorkers.forEach(w => {
    roleCounts[w.role] = (roleCounts[w.role] || 0) + 1;
  });

  const chartData = Object.keys(roleCounts).map((role, idx) => ({
    name: role,
    value: roleCounts[role],
    color: ROLE_COLORS[idx % ROLE_COLORS.length]
  }));

  const fallbackChartData = chartData.length > 0 ? chartData : [
    { name: 'Mason', value: 12, color: '#f59e0b' },
    { name: 'Steel Fixer', value: 8, color: '#3b82f6' },
    { name: 'Welder', value: 6, color: '#10b981' },
    { name: 'Electrician', value: 4, color: '#a855f7' },
    { name: 'Plumber', value: 4, color: '#ec4899' },
  ];

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs animate-fade-in-up">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Users className="h-5 w-5 text-purple-400" />
            Workforce & Labour Roster
          </h2>
          <p className="text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Real-time attendance, trades, and on-site headcounts
          </p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20 transition active:scale-95"
        >
          <Plus className="h-4 w-4" /> Add Worker
        </button>
      </div>

      {/* KPI Cards & Trade Distribution Overview */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Left 2 Cols: KPI Summary Cards */}
        <div className="lg:col-span-2 grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-2 card-hover-effect shadow-md flex flex-col justify-between">
            <div className="flex items-center justify-between text-slate-400">
              <span className="font-semibold">Registered Workforce</span>
              <Users className="h-4 w-4 text-purple-400" />
            </div>
            <div>
              <div className="text-2xl font-black text-white">{projectWorkers.length} Workers</div>
              <div className="text-[11px] text-slate-400 mt-1">Across all site packages</div>
            </div>
            <div className="pt-2 border-t border-slate-800 text-[10px] text-slate-500">
              Total roster size
            </div>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-2 card-hover-effect shadow-md flex flex-col justify-between">
            <div className="flex items-center justify-between text-slate-400">
              <span className="font-semibold">Live Site Attendance</span>
              <UserCheck className="h-4 w-4 text-emerald-400" />
            </div>
            <div>
              <div className="text-2xl font-black text-emerald-400">{onSiteWorkers.length} On Site</div>
              <div className="text-[11px] text-slate-400 mt-1">Attendance rate: <strong className="text-emerald-400">{attendanceRate}%</strong></div>
            </div>
            <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
              <div className="bg-emerald-400 h-full rounded-full transition-all duration-500" style={{ width: `${attendanceRate}%` }} />
            </div>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-2 card-hover-effect shadow-md flex flex-col justify-between">
            <div className="flex items-center justify-between text-slate-400">
              <span className="font-semibold">Off Duty / Rest</span>
              <Activity className="h-4 w-4 text-amber-400" />
            </div>
            <div>
              <div className="text-2xl font-black text-amber-400">{projectWorkers.length - onSiteWorkers.length} Off Duty</div>
              <div className="text-[11px] text-slate-400 mt-1">Shift change / scheduled leaves</div>
            </div>
            <div className="pt-2 border-t border-slate-800 text-[10px] text-slate-500">
              Rotational availability
            </div>
          </div>
        </div>

        {/* Right 1 Col: Trade Roster Donut Chart */}
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-3 shadow-xl flex flex-col justify-between">
          <div className="flex items-center justify-between border-b border-slate-800 pb-2">
            <h3 className="font-bold text-white text-xs flex items-center gap-1.5">
              <PieIcon className="h-4 w-4 text-purple-400" />
              Trades & Skills Distribution
            </h3>
          </div>

          <div className="h-40 w-full relative flex items-center justify-center">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={fallbackChartData}
                  cx="50%"
                  cy="50%"
                  innerRadius={40}
                  outerRadius={65}
                  paddingAngle={3}
                  dataKey="value"
                >
                  {fallbackChartData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip 
                  formatter={(val: any) => [`${val} Workers`, 'Count']}
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '12px', fontSize: '11px' }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="flex flex-wrap gap-1.5 pt-1 border-t border-slate-800">
            {fallbackChartData.map(item => (
              <span key={item.name} className="inline-flex items-center gap-1 px-2 py-0.5 rounded-lg bg-slate-950 border border-slate-800 text-[10px] text-slate-300">
                <span className="h-2 w-2 rounded-full" style={{ backgroundColor: item.color }} />
                <span>{item.name} ({item.value})</span>
              </span>
            ))}
          </div>
        </div>

      </div>

      {/* Filter & Search Toolbar */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-3">
        {/* Presence Tabs */}
        <div className="flex items-center gap-1.5 w-full sm:w-auto">
          {[
            { id: 'all', label: `All (${projectWorkers.length})` },
            { id: 'present', label: `On Site (${onSiteWorkers.length})` },
            { id: 'absent', label: `Off Duty (${projectWorkers.length - onSiteWorkers.length})` },
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setPresenceFilter(tab.id as any)}
              className={`px-3 py-1.5 rounded-xl font-bold transition text-xs ${
                presenceFilter === tab.id
                  ? 'bg-amber-500 text-slate-950 shadow-md shadow-amber-500/20'
                  : 'bg-slate-900 border border-slate-800 text-slate-400 hover:text-white'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Search Input */}
        <div className="relative w-full sm:w-72">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
          <input
            type="text"
            value={searchTerm}
            onChange={e => setSearchTerm(e.target.value)}
            placeholder="Search by worker name, code, trade..."
            className="w-full pl-9 pr-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-xs text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
          />
        </div>
      </div>

      {/* Workers Roster Grid */}
      {filteredWorkers.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4 shadow-md">
          <Users className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">
              {searchTerm ? 'No workers match your search query' : 'No workers added yet'}
            </h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">Add your site workforce to start tracking daily attendance and safety compliance.</p>
          </div>
          <button onClick={() => setShowAddModal(true)} className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs shadow-lg shadow-amber-500/20">+ Add First Worker</button>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4 text-xs">
          {filteredWorkers.map(w => (
            <div key={w.id} className="rounded-2xl border border-slate-800 bg-slate-900 p-4 space-y-3 flex flex-col justify-between card-hover-effect shadow-sm">
              <div className="space-y-2.5">
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-2.5">
                    <div className="h-10 w-10 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-center font-bold text-amber-400 shrink-0 shadow-inner">
                      {w.name.charAt(0)}
                    </div>
                    <div>
                      <span className="text-[10px] font-mono text-slate-400">{w.worker_code}</span>
                      <h3 className="font-bold text-white text-sm truncate">{w.name}</h3>
                      <span className="text-amber-400 font-semibold text-[11px]">{w.role}</span>
                    </div>
                  </div>
                  <button onClick={() => deleteWorker(w.id)} className="p-1 text-slate-500 hover:text-rose-400 transition" title="Delete worker">
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>

                <div className="p-2.5 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between text-[11px]">
                  <span className="text-slate-400">Site Status:</span>
                  <button
                    onClick={() => toggleWorkerPresence(w.id)}
                    className={`px-2.5 py-1 rounded-lg text-[10px] font-bold uppercase transition flex items-center gap-1 shadow-sm ${
                      w.is_currently_on_site 
                        ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30' 
                        : 'bg-slate-800 text-slate-400 border border-slate-700'
                    }`}
                  >
                    {w.is_currently_on_site ? <CheckCircle2 className="h-3 w-3" /> : <XCircle className="h-3 w-3" />}
                    <span>{w.is_currently_on_site ? 'Present on Site' : 'Off Duty'}</span>
                  </button>
                </div>
              </div>

              <div className="pt-2 border-t border-slate-800 text-[10px] text-slate-500 flex items-center justify-between">
                <span>Joined {formatDate(w.joining_date)}</span>
                <span className="font-mono text-slate-400">{w.phone || '-'}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Add Worker Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 animate-in fade-in">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Users className="h-4 w-4 text-purple-400" />
              Add Site Worker
            </h3>
            <form onSubmit={handleCreateWorker} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Full Name *</label>
                <input 
                  required 
                  placeholder="e.g. Ramesh Chandra" 
                  value={form.name} 
                  onChange={e => setForm({...form, name: e.target.value})} 
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 placeholder-slate-500 focus:outline-none focus:border-amber-500" 
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Trade / Role</label>
                  <select 
                    value={form.role} 
                    onChange={e => setForm({...form, role: e.target.value})} 
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 focus:outline-none focus:border-amber-500"
                  >
                    <option value="Mason">Mason</option>
                    <option value="Steel Fixer">Steel Fixer</option>
                    <option value="Welder">Welder</option>
                    <option value="Electrician">Electrician</option>
                    <option value="Plumber">Plumber</option>
                    <option value="Carpenter">Carpenter / Shuttering</option>
                    <option value="Painter">Painter</option>
                    <option value="Helper">Helper / Labour</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Phone Number</label>
                  <input 
                    placeholder="+91 98765 00000" 
                    value={form.phone} 
                    onChange={e => setForm({...form, phone: e.target.value})} 
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 placeholder-slate-500 focus:outline-none focus:border-amber-500" 
                  />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 hover:text-white">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 shadow-lg shadow-amber-500/20">Save Worker</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
