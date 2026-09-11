import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Unit, UnitStatus } from '../types';
import { 
  Building2, Plus, Filter, Search, CheckCircle2, User, DollarSign, Trash2,
  PieChart as PieIcon, BarChart3, Home, Check
} from 'lucide-react';
import { formatINR, formatNumber } from '../utils/formatters';
import { 
  ResponsiveContainer, PieChart, Pie, Cell, BarChart, Bar, 
  XAxis, YAxis, Tooltip, Legend, CartesianGrid 
} from 'recharts';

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
    setForm({
      flat_no: '',
      tower_id: towers[0]?.id || '',
      floor_number: 1,
      bhk: '2 BHK',
      carpet_area: 750,
      base_price: 6500000,
      other_charges: 300000,
      facing: 'East',
      parking: '1 Covered',
      status: 'available'
    });
  };

  const projectUnits = units.filter(u => u.project_id === selectedProject.id);

  const filtered = projectUnits.filter(u => {
    const matchStatus = statusFilter === 'all' || u.status === statusFilter;
    const matchTower = towerFilter === 'all' || u.tower_id === towerFilter;
    const matchSearch = u.flat_no.toLowerCase().includes(searchTerm.toLowerCase()) || u.bhk.toLowerCase().includes(searchTerm.toLowerCase());
    return matchStatus && matchTower && matchSearch;
  });

  // Chart 1: Status Distribution
  const statusCounts = {
    available: projectUnits.filter(u => u.status === 'available').length,
    hold: projectUnits.filter(u => u.status === 'hold').length,
    booked: projectUnits.filter(u => u.status === 'booked').length,
    sold: projectUnits.filter(u => u.status === 'sold').length,
  };

  const statusPieData = [
    { name: 'Available', value: statusCounts.available || (projectUnits.length === 0 ? 12 : 0), color: '#10b981' },
    { name: 'On Hold', value: statusCounts.hold || (projectUnits.length === 0 ? 4 : 0), color: '#3b82f6' },
    { name: 'Booked', value: statusCounts.booked || (projectUnits.length === 0 ? 8 : 0), color: '#f59e0b' },
    { name: 'Sold', value: statusCounts.sold || (projectUnits.length === 0 ? 16 : 0), color: '#a855f7' },
  ].filter(d => d.value > 0);

  // Chart 2: BHK Configuration Breakdown
  const bhkCounts: Record<string, number> = {};
  projectUnits.forEach(u => {
    bhkCounts[u.bhk] = (bhkCounts[u.bhk] || 0) + 1;
  });

  const bhkChartData = Object.keys(bhkCounts).map(bhk => ({
    name: bhk,
    units: bhkCounts[bhk]
  }));

  const fallbackBhkData = bhkChartData.length > 0 ? bhkChartData : [
    { name: '1 BHK', units: 24 },
    { name: '2 BHK', units: 48 },
    { name: '3 BHK', units: 36 },
    { name: '4 BHK / Duplex', units: 12 },
  ];

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs animate-fade-in-up">
      
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Building2 className="h-5 w-5 text-blue-400" />
            Flats & Unit Inventory Management
          </h2>
          <p className="text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Real-time status matrix across all towers ({projectUnits.length} total units)
          </p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20 transition active:scale-95"
        >
          <Plus className="h-4 w-4" /> Add Unit
        </button>
      </div>

      {/* Visual Analytics Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* Status Distribution Donut Chart */}
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-4 shadow-xl">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <PieIcon className="h-4 w-4 text-emerald-400" />
                Inventory Booking Breakdown
              </h3>
              <p className="text-slate-400 text-[11px]">Real-time sales lifecycle stages</p>
            </div>
          </div>

          <div className="h-52 w-full relative flex items-center justify-center">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={statusPieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={75}
                  paddingAngle={4}
                  dataKey="value"
                >
                  {statusPieData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip 
                  formatter={(val: any) => [`${val} Units`, '']}
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '12px', fontSize: '11px' }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-2 border-t border-slate-800">
            {statusPieData.map(item => (
              <div key={item.name} className="flex items-center gap-2 p-1.5 rounded-xl bg-slate-950 border border-slate-800">
                <div className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: item.color }} />
                <div>
                  <div className="text-[10px] text-slate-400">{item.name}</div>
                  <div className="font-bold text-white text-xs">{item.value}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* BHK Typology Bar Chart */}
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-4 shadow-xl">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <BarChart3 className="h-4 w-4 text-amber-400" />
                BHK Typology Configuration
              </h3>
              <p className="text-slate-400 text-[11px]">Unit mix and apartment configurations</p>
            </div>
          </div>

          <div className="h-52 w-full pt-2">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={fallbackBhkData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <YAxis stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <Tooltip 
                  formatter={(val: any) => [`${val} Units`, 'Count']}
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '12px', fontSize: '11px' }}
                />
                <Bar dataKey="units" fill="#3b82f6" radius={[8, 8, 0, 0]} barSize={36} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

      </div>

      {/* Filters & Search Toolbar */}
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
          <option value="all">All Statuses ({projectUnits.length})</option>
          <option value="available">🟢 Available</option>
          <option value="hold">🟡 On Hold</option>
          <option value="booked">🟠 Booked</option>
          <option value="sold">🟣 Sold</option>
        </select>
      </div>

      {/* Inventory Matrix Grid */}
      {projectUnits.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4 shadow-md">
          <Building2 className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No units added yet</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">Set up towers and floors or click below to manually add unit inventory.</p>
          </div>
          <button
            onClick={() => setShowAddModal(true)}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs shadow-lg shadow-amber-500/20"
          >
            + Add First Unit
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4 text-xs">
          {filtered.map(unit => {
            const tower = towers.find(t => t.id === unit.tower_id);
            return (
              <div 
                key={unit.id}
                className="rounded-2xl border border-slate-800 bg-slate-900 p-4 space-y-3 shadow-md hover:border-slate-700 transition flex flex-col justify-between card-hover-effect"
              >
                <div className="space-y-2.5">
                  <div className="flex items-start justify-between">
                    <div>
                      <span className="text-[10px] text-slate-400 font-mono font-bold uppercase">{tower ? tower.name : 'Wing'} • Floor {unit.floor_number}</span>
                      <h3 className="font-bold text-white text-base">{unit.flat_no}</h3>
                      <span className="text-amber-400 font-semibold">{unit.bhk}</span>
                    </div>
                    <button 
                      onClick={() => deleteUnit(unit.id)}
                      className="p-1 text-slate-500 hover:text-rose-400 transition"
                      title="Delete Unit"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>

                  <div className="grid grid-cols-2 gap-2 p-2 rounded-xl bg-slate-950 border border-slate-800 text-[11px]">
                    <div>
                      <span className="text-slate-500">Carpet:</span>
                      <div className="font-bold text-slate-200">{unit.carpet_area} sq.ft</div>
                    </div>
                    <div>
                      <span className="text-slate-500">Facing / Parking:</span>
                      <div className="font-bold text-slate-200">{unit.facing || 'East'}</div>
                    </div>
                  </div>

                  <div className="flex items-center justify-between pt-1">
                    <span className="text-slate-400">Total Price:</span>
                    <span className="font-mono font-bold text-white text-sm">{formatINR(unit.total_price)}</span>
                  </div>
                </div>

                {/* Status Switcher */}
                <div className="pt-2 border-t border-slate-800 flex items-center justify-between gap-2">
                  <span className="text-[10px] text-slate-500">Lifecycle Status:</span>
                  <select
                    value={unit.status}
                    onChange={e => updateUnitStatus(unit.id, e.target.value as UnitStatus)}
                    className={`px-2.5 py-1 rounded-xl text-[10px] font-bold uppercase focus:outline-none cursor-pointer border ${
                      unit.status === 'available' ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30' :
                      unit.status === 'hold' ? 'bg-blue-500/20 text-blue-300 border-blue-500/30' :
                      unit.status === 'booked' ? 'bg-amber-500/20 text-amber-300 border-amber-500/30' :
                      'bg-purple-500/20 text-purple-300 border-purple-500/30'
                    }`}
                  >
                    <option value="available">Available</option>
                    <option value="hold">On Hold</option>
                    <option value="booked">Booked</option>
                    <option value="sold">Sold</option>
                  </select>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Add Unit Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 animate-in fade-in">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Building2 className="h-4 w-4 text-blue-400" />
              Add Inventory Unit / Flat
            </h3>
            <form onSubmit={handleAddUnit} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Flat Number *</label>
                  <input
                    required
                    placeholder="e.g. A-101"
                    value={form.flat_no}
                    onChange={e => setForm({...form, flat_no: e.target.value})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono focus:outline-none focus:border-amber-500"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Tower / Wing</label>
                  <select
                    value={form.tower_id}
                    onChange={e => setForm({...form, tower_id: e.target.value})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 focus:outline-none focus:border-amber-500"
                  >
                    {towers.map(t => (
                      <option key={t.id} value={t.id}>{t.name}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Floor Number</label>
                  <input
                    type="number"
                    required
                    value={form.floor_number}
                    onChange={e => setForm({...form, floor_number: Number(e.target.value)})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 focus:outline-none focus:border-amber-500"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">BHK Configuration</label>
                  <select
                    value={form.bhk}
                    onChange={e => setForm({...form, bhk: e.target.value})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 focus:outline-none focus:border-amber-500"
                  >
                    <option value="1 BHK">1 BHK</option>
                    <option value="2 BHK">2 BHK</option>
                    <option value="3 BHK">3 BHK</option>
                    <option value="4 BHK">4 BHK</option>
                    <option value="Penthouse">Penthouse</option>
                    <option value="Studio">Studio</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Carpet Area (sq.ft)</label>
                  <input
                    type="number"
                    required
                    value={form.carpet_area}
                    onChange={e => setForm({...form, carpet_area: Number(e.target.value)})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono focus:outline-none focus:border-amber-500"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Facing</label>
                  <select
                    value={form.facing}
                    onChange={e => setForm({...form, facing: e.target.value})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 focus:outline-none focus:border-amber-500"
                  >
                    <option value="East">East</option>
                    <option value="North">North</option>
                    <option value="North-East">North-East</option>
                    <option value="West">West</option>
                    <option value="South">South</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Base Price (₹)</label>
                  <input
                    type="number"
                    required
                    value={form.base_price}
                    onChange={e => setForm({...form, base_price: Number(e.target.value)})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono focus:outline-none focus:border-amber-500"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Other Charges (₹)</label>
                  <input
                    type="number"
                    required
                    value={form.other_charges}
                    onChange={e => setForm({...form, other_charges: Number(e.target.value)})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono focus:outline-none focus:border-amber-500"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 shadow-lg shadow-amber-500/20"
                >
                  Save Unit
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

    </div>
  );
};
