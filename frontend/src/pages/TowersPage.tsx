import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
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
