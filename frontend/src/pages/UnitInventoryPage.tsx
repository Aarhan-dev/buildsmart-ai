import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Unit, UnitStatus } from '../types';
import { Building2, Plus, Filter, Search, CheckCircle2, User, DollarSign, Trash2 } from 'lucide-react';
import { formatINR, formatNumber } from '../utils/formatters';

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
