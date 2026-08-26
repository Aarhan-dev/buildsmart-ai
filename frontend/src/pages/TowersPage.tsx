import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { 
  Building, Plus, Trash2, Layers, CheckCircle2, Sliders, ArrowRight, 
  Copy, Edit3, ChevronDown, ChevronRight, Sparkles, Building2
} from 'lucide-react';
import { formatINR } from '../utils/formatters';

export const TowersPage: React.FC = () => {
  const { 
    selectedProject, towers, addTower, deleteTower, updateTower,
    floors, addFloor, updateFloor, deleteFloor,
    units, addUnit, updateUnit, deleteUnit,
    applyFloorTemplateToRange, duplicateFloorConfiguration,
    logActivity
  } = useBuilderData();

  const [showAddTower, setShowAddTower] = useState(false);
  const [selectedTowerId, setSelectedTowerId] = useState<string | null>(null);

  // Tower Creation Form
  const [towerForm, setTowerForm] = useState({
    name: 'Tower A',
    tower_type: 'Residential High-Rise',
    basement_floors: 2,
    podium_floors: 1,
    ground_floor: true,
    typical_floors: 18,
    flats_per_floor: 4
  });

  // Apply Template Modal
  const [showTemplateModal, setShowTemplateModal] = useState(false);
  const [templateForm, setTemplateForm] = useState({
    startFloor: 1,
    endFloor: 15,
    unitTemplates: [
      { bhk: '2 BHK', unitType: 'Residential', carpetArea: 680, basePrice: 6500000, otherCharges: 350000, facing: 'East', parking: '1 Covered' },
      { bhk: '2 BHK', unitType: 'Residential', carpetArea: 680, basePrice: 6500000, otherCharges: 350000, facing: 'North', parking: '1 Covered' },
      { bhk: '3 BHK', unitType: 'Residential', carpetArea: 1050, basePrice: 9500000, otherCharges: 450000, facing: 'East', parking: '2 Covered' },
      { bhk: '3 BHK', unitType: 'Residential', carpetArea: 1050, basePrice: 9500000, otherCharges: 450000, facing: 'North', parking: '2 Covered' },
    ]
  });

  // Add Single Unit to Floor Modal
  const [showAddUnitModal, setShowAddUnitModal] = useState(false);
  const [targetFloorNumber, setTargetFloorNumber] = useState<number>(1);
  const [targetFloorId, setTargetFloorId] = useState<string>('');
  const [singleUnitForm, setSingleUnitForm] = useState({
    flat_no: '',
    bhk: '2 BHK',
    unit_type: 'Residential',
    carpet_area: 750,
    base_price: 7000000,
    other_charges: 400000,
    facing: 'East',
    parking: '1 Covered',
    custom_notes: ''
  });

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  const projTowers = towers.filter(t => t.project_id === selectedProject.id);
  const activeTower = projTowers.find(t => t.id === selectedTowerId) || projTowers[0] || null;

  const handleCreateTower = (e: React.FormEvent) => {
    e.preventDefault();
    const totalFloors = towerForm.basement_floors + (towerForm.ground_floor ? 1 : 0) + towerForm.podium_floors + towerForm.typical_floors;

    const created = addTower({
      project_id: selectedProject.id,
      name: towerForm.name.trim() || 'Tower A',
      floors_count: totalFloors,
      units_count: towerForm.typical_floors * towerForm.flats_per_floor,
      tower_type: towerForm.tower_type,
      basement_floors: towerForm.basement_floors,
      podium_floors: towerForm.podium_floors,
      ground_floor: towerForm.ground_floor,
      current_progress: 0
    });

    // Default: generate standard residential units on typical floors 1 to N
    applyFloorTemplateToRange({
      projectId: selectedProject.id,
      towerId: created.id,
      startFloor: 1,
      endFloor: towerForm.typical_floors,
      unitTemplates: [
        { bhk: '2 BHK', unitType: 'Residential', carpetArea: 700, basePrice: 6500000, otherCharges: 350000, facing: 'East', parking: '1 Covered' },
        { bhk: '2 BHK', unitType: 'Residential', carpetArea: 700, basePrice: 6500000, otherCharges: 350000, facing: 'North', parking: '1 Covered' },
        { bhk: '3 BHK', unitType: 'Residential', carpetArea: 1050, basePrice: 9500000, otherCharges: 450000, facing: 'East', parking: '2 Covered' },
        { bhk: '3 BHK', unitType: 'Residential', carpetArea: 1050, basePrice: 9500000, otherCharges: 450000, facing: 'North', parking: '2 Covered' },
      ]
    });

    logActivity('Tower Added', undefined, created.name, `${totalFloors} storeys configured with flexible floor matrix`, selectedProject.id);
    setSelectedTowerId(created.id);
    setShowAddTower(false);
  };

  const handleApplyTemplate = (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeTower) return;

    applyFloorTemplateToRange({
      projectId: selectedProject.id,
      towerId: activeTower.id,
      startFloor: Number(templateForm.startFloor),
      endFloor: Number(templateForm.endFloor),
      unitTemplates: templateForm.unitTemplates
    });

    setShowTemplateModal(false);
  };

  const handleAddSingleUnit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeTower) return;
    const towerPrefix = activeTower.name.replace(/[^A-Za-z0-9]/g, '').substring(0, 3).toUpperCase();
    const flatNo = singleUnitForm.flat_no.trim() || `${towerPrefix}-${targetFloorNumber}${Date.now().toString().slice(-2)}`;

    addUnit({
      project_id: selectedProject.id,
      tower_id: activeTower.id,
      floor_id: targetFloorId,
      floor_number: targetFloorNumber,
      flat_no: flatNo,
      bhk: singleUnitForm.bhk,
      unit_type: singleUnitForm.unit_type,
      carpet_area: Number(singleUnitForm.carpet_area),
      built_up_area: Math.round(Number(singleUnitForm.carpet_area) * 1.25),
      super_built_up_area: Math.round(Number(singleUnitForm.carpet_area) * 1.45),
      facing: singleUnitForm.facing,
      parking: singleUnitForm.parking,
      base_price: Number(singleUnitForm.base_price),
      other_charges: Number(singleUnitForm.other_charges),
      total_price: Number(singleUnitForm.base_price) + Number(singleUnitForm.other_charges),
      status: 'available',
      custom_notes: singleUnitForm.custom_notes
    });

    setShowAddUnitModal(false);
  };

  const towerFloors = activeTower ? floors.filter(f => f.tower_id === activeTower.id).sort((a, b) => b.floor_number - a.floor_number) : [];

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Building className="h-5 w-5 text-amber-400" />
            Towers, Custom Floors & Flat Matrix
          </h2>
          <p className="text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Configure bespoke floor layouts, replicate templates across storeys, and manage individual units
          </p>
        </div>
        <div className="flex items-center gap-2">
          {activeTower && (
            <button
              onClick={() => setShowTemplateModal(true)}
              className="px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-200 font-bold hover:bg-slate-800 flex items-center gap-1.5"
            >
              <Copy className="h-3.5 w-3.5 text-amber-400" /> Bulk Template Replicator
            </button>
          )}
          <button
            onClick={() => setShowAddTower(true)}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
          >
            <Plus className="h-4 w-4" /> Add Tower / Wing
          </button>
        </div>
      </div>

      {projTowers.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <Building className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No towers created yet</h3>
            <p className="text-slate-400 max-w-sm mx-auto">Add your first tower (e.g. Tower A, Wing 1) to configure floor levels and generate customized units.</p>
          </div>
          <button
            onClick={() => setShowAddTower(true)}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs"
          >
            + Add First Tower
          </button>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Tower Selector Pills */}
          <div className="flex flex-wrap gap-2">
            {projTowers.map(t => {
              const isSelected = activeTower?.id === t.id;
              const tUnits = units.filter(u => u.tower_id === t.id);
              return (
                <button
                  key={t.id}
                  onClick={() => setSelectedTowerId(t.id)}
                  className={`px-4 py-2.5 rounded-2xl font-bold transition flex items-center gap-2 border ${
                    isSelected
                      ? 'bg-amber-500 text-slate-950 border-amber-500 shadow-lg shadow-amber-500/20'
                      : 'bg-slate-900 text-slate-300 border-slate-800 hover:border-slate-700'
                  }`}
                >
                  <Building2 className="h-4 w-4" />
                  <span>{t.name}</span>
                  <span className={`px-2 py-0.5 rounded-lg text-[10px] font-mono ${isSelected ? 'bg-slate-950 text-amber-400' : 'bg-slate-950 text-slate-400'}`}>
                    {tUnits.length} Units
                  </span>
                </button>
              );
            })}
          </div>

          {activeTower && (
            <div className="space-y-4">
              <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 flex items-center justify-between">
                <div>
                  <h3 className="font-bold text-white text-sm">{activeTower.name} Configuration</h3>
                  <div className="text-slate-400 text-[11px]">
                    Type: {activeTower.tower_type} • Basements: {activeTower.basement_floors || 0} • Podiums: {activeTower.podium_floors || 0} • Ground: {activeTower.ground_floor ? 'Yes' : 'No'}
                  </div>
                </div>
                <button
                  onClick={() => deleteTower(activeTower.id)}
                  className="p-2 text-slate-500 hover:text-rose-400 text-xs font-bold flex items-center gap-1"
                >
                  <Trash2 className="h-4 w-4" /> Delete Tower
                </button>
              </div>

              {/* Floor by Floor Layout View */}
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <h4 className="font-bold text-white text-sm">Floor-by-Floor Unit Breakdown</h4>
                  <span className="text-slate-400 text-[11px]">Each floor can have completely unique unit configurations</span>
                </div>

                {towerFloors.map(fl => {
                  const floorUnits = units.filter(u => u.tower_id === activeTower.id && (u.floor_id === fl.id || u.floor_number === fl.floor_number));
                  return (
                    <div key={fl.id} className="p-4 rounded-2xl border border-slate-800 bg-slate-900/80 hover:border-slate-700 transition space-y-2">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          <span className="px-2.5 py-1 rounded-xl bg-slate-950 border border-slate-800 font-mono font-bold text-amber-400 text-xs">
                            {fl.floor_name || `Floor ${fl.floor_number}`}
                          </span>
                          <span className="text-slate-400 text-[11px] font-semibold">
                            {floorUnits.length} Unit{floorUnits.length === 1 ? '' : 's'} on this Storey
                          </span>
                        </div>
                        <button
                          onClick={() => {
                            setTargetFloorNumber(fl.floor_number);
                            setTargetFloorId(fl.id);
                            setShowAddUnitModal(true);
                          }}
                          className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-amber-400 text-[11px] font-bold flex items-center gap-1"
                        >
                          <Plus className="h-3 w-3" /> Add Unit to Floor
                        </button>
                      </div>

                      {/* Units on this floor */}
                      {floorUnits.length === 0 ? (
                        <div className="text-[11px] text-slate-500 py-2">
                          No units configured on this floor. Click "+ Add Unit to Floor" or use the Bulk Template Replicator.
                        </div>
                      ) : (
                        <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-6 gap-2 pt-1">
                          {floorUnits.map(unit => (
                            <div key={unit.id} className="p-2.5 rounded-xl bg-slate-950 border border-slate-800 space-y-1 relative group">
                              <div className="flex items-center justify-between">
                                <span className="font-bold text-white">{unit.flat_no}</span>
                                <button
                                  onClick={() => deleteUnit(unit.id)}
                                  className="text-slate-600 hover:text-rose-400 opacity-0 group-hover:opacity-100 transition text-[10px]"
                                  title="Delete Unit"
                                >
                                  ✕
                                </button>
                              </div>
                              <div className="text-[10px] text-amber-400 font-semibold">{unit.bhk} • {unit.carpet_area} sq.ft</div>
                              <div className="text-[10px] text-emerald-400 font-mono">{formatINR(unit.total_price)}</div>
                              <div className="text-[9px] text-slate-500 uppercase">{unit.status}</div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Add Tower Modal */}
      {showAddTower && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Building2 className="h-5 w-5 text-amber-400" />
              Add Building Tower / Wing
            </h3>
            <form onSubmit={handleCreateTower} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Tower / Wing Name *</label>
                <input required placeholder="e.g. Tower A or Wing 1" value={towerForm.name} onChange={e => setTowerForm({...towerForm, name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Typical Residential Floors</label>
                  <input type="number" min="1" value={towerForm.typical_floors} onChange={e => setTowerForm({...towerForm, typical_floors: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Basement Parking Levels</label>
                  <input type="number" min="0" value={towerForm.basement_floors} onChange={e => setTowerForm({...towerForm, basement_floors: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Podium Storeys</label>
                  <input type="number" min="0" value={towerForm.podium_floors} onChange={e => setTowerForm({...towerForm, podium_floors: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Ground Floor</label>
                  <select value={towerForm.ground_floor ? 'yes' : 'no'} onChange={e => setTowerForm({...towerForm, ground_floor: e.target.value === 'yes'})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    <option value="yes">Yes (Includes Ground)</option>
                    <option value="no">No Ground Level</option>
                  </select>
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
                <button type="button" onClick={() => setShowAddTower(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold">Generate Tower</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Apply Template Replicator Modal */}
      {showTemplateModal && activeTower && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-lg rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Copy className="h-5 w-5 text-amber-400" />
              Apply Floor Configuration Template
            </h3>
            <p className="text-slate-400 text-[11px]">Define a floor unit template and apply it across a range of storeys (e.g. Floors 3 to 15)</p>

            <form onSubmit={handleApplyTemplate} className="space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">From Floor Number</label>
                  <input type="number" min="1" value={templateForm.startFloor} onChange={e => setTemplateForm({...templateForm, startFloor: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">To Floor Number</label>
                  <input type="number" min="1" value={templateForm.endFloor} onChange={e => setTemplateForm({...templateForm, endFloor: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="font-bold text-white">Units on each Storey in this Range ({templateForm.unitTemplates.length})</span>
                  <button
                    type="button"
                    onClick={() => setTemplateForm({
                      ...templateForm,
                      unitTemplates: [...templateForm.unitTemplates, { bhk: '2 BHK', unitType: 'Residential', carpetArea: 700, basePrice: 6500000, otherCharges: 350000, facing: 'East', parking: '1 Covered' }]
                    })}
                    className="text-amber-400 text-[11px] font-bold hover:underline"
                  >
                    + Add Flat to Template
                  </button>
                </div>

                <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                  {templateForm.unitTemplates.map((tmpl, idx) => (
                    <div key={idx} className="p-3 rounded-xl bg-slate-950 border border-slate-800 grid grid-cols-3 gap-2 items-center">
                      <div>
                        <span className="text-[10px] text-slate-500 block">Unit {idx + 1} BHK/Type</span>
                        <input
                          value={tmpl.bhk}
                          onChange={e => {
                            const copy = [...templateForm.unitTemplates];
                            copy[idx].bhk = e.target.value;
                            setTemplateForm({...templateForm, unitTemplates: copy});
                          }}
                          className="w-full rounded-lg bg-slate-900 border border-slate-700 px-2 py-1 text-slate-100 text-xs"
                        />
                      </div>
                      <div>
                        <span className="text-[10px] text-slate-500 block">Carpet Sq.Ft</span>
                        <input
                          type="number"
                          value={tmpl.carpetArea}
                          onChange={e => {
                            const copy = [...templateForm.unitTemplates];
                            copy[idx].carpetArea = Number(e.target.value);
                            setTemplateForm({...templateForm, unitTemplates: copy});
                          }}
                          className="w-full rounded-lg bg-slate-900 border border-slate-700 px-2 py-1 text-slate-100 text-xs"
                        />
                      </div>
                      <div className="flex items-center gap-1">
                        <div className="flex-1">
                          <span className="text-[10px] text-slate-500 block">Base Price (₹)</span>
                          <input
                            type="number"
                            value={tmpl.basePrice}
                            onChange={e => {
                              const copy = [...templateForm.unitTemplates];
                              copy[idx].basePrice = Number(e.target.value);
                              setTemplateForm({...templateForm, unitTemplates: copy});
                            }}
                            className="w-full rounded-lg bg-slate-900 border border-slate-700 px-2 py-1 text-slate-100 text-xs"
                          />
                        </div>
                        {templateForm.unitTemplates.length > 1 && (
                          <button
                            type="button"
                            onClick={() => {
                              setTemplateForm({
                                ...templateForm,
                                unitTemplates: templateForm.unitTemplates.filter((_, i) => i !== idx)
                              });
                            }}
                            className="text-rose-400 p-1 mt-3"
                          >
                            ✕
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
                <button type="button" onClick={() => setShowTemplateModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold">Apply Template to Range</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Add Single Unit Modal */}
      {showAddUnitModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Plus className="h-5 w-5 text-amber-400" />
              Add Unit to Floor {targetFloorNumber}
            </h3>
            <form onSubmit={handleAddSingleUnit} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Unit Number (Optional, auto-generated if blank)</label>
                <input placeholder="e.g. A-1401 or Penthouse-1" value={singleUnitForm.flat_no} onChange={e => setSingleUnitForm({...singleUnitForm, flat_no: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">BHK / Type (Any text)</label>
                  <input placeholder="2 BHK, Penthouse, Duplex, Shop..." value={singleUnitForm.bhk} onChange={e => setSingleUnitForm({...singleUnitForm, bhk: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Carpet Area (sq.ft)</label>
                  <input type="number" min="50" value={singleUnitForm.carpet_area} onChange={e => setSingleUnitForm({...singleUnitForm, carpet_area: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Base Price (₹)</label>
                  <input type="number" min="0" value={singleUnitForm.base_price} onChange={e => setSingleUnitForm({...singleUnitForm, base_price: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Other Charges (₹)</label>
                  <input type="number" min="0" value={singleUnitForm.other_charges} onChange={e => setSingleUnitForm({...singleUnitForm, other_charges: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
                <button type="button" onClick={() => setShowAddUnitModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold">Add Unit to Storey</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
