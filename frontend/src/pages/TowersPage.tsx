import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Unit, UnitStatus } from '../types';
import { 
  Building, Plus, Trash2, Layers, CheckCircle2, Sliders, ArrowRight, 
  Copy, Edit3, ChevronDown, ChevronRight, Sparkles, Building2, Search,
  DollarSign, Calculator, Eye, Filter
} from 'lucide-react';
import { formatINR } from '../utils/formatters';
import { OneGoTowerModal } from '../components/towers/OneGoTowerModal';
import { EditUnitModal } from '../components/towers/EditUnitModal';

export const TowersPage: React.FC = () => {
  const { 
    selectedProject, towers, addTower, deleteTower, updateTower,
    floors, addFloor, updateFloor, deleteFloor,
    units, addUnit, updateUnit, deleteUnit,
    logActivity
  } = useBuilderData();

  const [showOneGoModal, setShowOneGoModal] = useState(false);
  const [selectedTowerId, setSelectedTowerId] = useState<string | null>(null);
  const [editingUnit, setEditingUnit] = useState<Unit | null>(null);

  // Search & Filter within Tower
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [bhkFilter, setBhkFilter] = useState<string>('all');

  // Add Single Unit Modal
  const [showAddUnitModal, setShowAddUnitModal] = useState(false);
  const [targetFloorNumber, setTargetFloorNumber] = useState<number>(1);
  const [targetFloorId, setTargetFloorId] = useState<string>('');
  const [singleUnitForm, setSingleUnitForm] = useState({
    flat_no: '',
    bhk: '2 BHK',
    unit_type: 'Residential',
    carpet_area: 750,
    super_built_up_area: 1080,
    rate_per_sqft: 8500,
    pricing_area_basis: 'super_built_up' as 'carpet' | 'super_built_up',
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

  // Handle One-Go Tower Creation
  const handleCreateTowerWithStructure = (payload: {
    towerName: string;
    towerType: string;
    basementFloors: number;
    podiumFloors: number;
    groundFloor: boolean;
    typicalFloors: number;
    parkingCapacity: number;
    startDate?: string;
    endDate?: string;
    description?: string;
    floorsData: {
      floorNumber: number;
      floorName: string;
      floorType: string;
      units: any[];
    }[];
  }) => {
    // 1. Create Tower
    const totalUnitsCount = payload.floorsData.reduce((s, f) => s + f.units.length, 0);
    const createdTower = addTower({
      project_id: selectedProject.id,
      name: payload.towerName,
      floors_count: payload.floorsData.length,
      units_count: totalUnitsCount,
      tower_type: payload.towerType,
      basement_floors: payload.basementFloors,
      podium_floors: payload.podiumFloors,
      ground_floor: payload.groundFloor,
      parking_capacity: payload.parkingCapacity,
      start_date: payload.startDate,
      expected_end_date: payload.endDate,
      description: payload.description,
      current_progress: 0
    });

    // 2. Create Floors & Units
    payload.floorsData.forEach(fl => {
      const createdFloor = addFloor({
        tower_id: createdTower.id,
        floor_number: fl.floorNumber,
        floor_name: fl.floorName,
        floor_type: fl.floorType as any,
        units_count: fl.units.length,
        construction_progress: 0
      });

      fl.units.forEach(u => {
        addUnit({
          project_id: selectedProject.id,
          tower_id: createdTower.id,
          floor_id: createdFloor.id,
          flat_no: u.flatNo,
          floor_number: fl.floorNumber,
          bhk: u.bhk,
          unit_type: u.unitType,
          carpet_area: u.carpetArea,
          built_up_area: Math.round(u.carpetArea * 1.25),
          super_built_up_area: u.superBuiltUpArea,
          rate_per_sqft: u.ratePerSqft,
          pricing_area_basis: u.pricingBasis,
          base_price: u.basePrice,
          other_charges: u.otherCharges,
          total_price: u.totalPrice,
          facing: u.facing,
          parking: u.parking,
          status: 'available'
        });
      });
    });

    logActivity(
      'Tower Created (One-Go)',
      undefined,
      createdTower.name,
      `${payload.floorsData.length} levels with ${totalUnitsCount} units configured`,
      selectedProject.id
    );

    setSelectedTowerId(createdTower.id);
  };

  const handleAddSingleUnit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeTower) return;
    const towerPrefix = activeTower.name.replace(/[^A-Za-z0-9]/g, '').substring(0, 3).toUpperCase();
    const flatNo = singleUnitForm.flat_no.trim() || `${towerPrefix}-${targetFloorNumber}${Date.now().toString().slice(-2)}`;

    const activeArea = singleUnitForm.pricing_area_basis === 'carpet' ? singleUnitForm.carpet_area : singleUnitForm.super_built_up_area;
    const basePrice = Math.round(activeArea * singleUnitForm.rate_per_sqft);
    const totalPrice = basePrice + Number(singleUnitForm.other_charges);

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
      super_built_up_area: Number(singleUnitForm.super_built_up_area),
      rate_per_sqft: Number(singleUnitForm.rate_per_sqft),
      pricing_area_basis: singleUnitForm.pricing_area_basis,
      base_price: basePrice,
      other_charges: Number(singleUnitForm.other_charges),
      total_price: totalPrice,
      facing: singleUnitForm.facing,
      parking: singleUnitForm.parking,
      status: 'available',
      custom_notes: singleUnitForm.custom_notes
    });

    setShowAddUnitModal(false);
  };

  // Active Tower Data
  const towerFloors = activeTower ? floors.filter(f => f.tower_id === activeTower.id).sort((a, b) => b.floor_number - a.floor_number) : [];
  const towerUnits = activeTower ? units.filter(u => u.tower_id === activeTower.id) : [];

  // Live Statistics for active tower
  const totalTowerValue = towerUnits.reduce((s, u) => s + (u.total_price || 0), 0);
  const totalCarpet = towerUnits.reduce((s, u) => s + (u.carpet_area || 0), 0);
  const totalSuperBuiltUp = towerUnits.reduce((s, u) => s + (u.super_built_up_area || Math.round(u.carpet_area * 1.45)), 0);
  const bookedUnitsCount = towerUnits.filter(u => u.status === 'booked' || u.status === 'sold').length;

  // Filtered Floors & Units
  const allBhkTypes = Array.from(new Set(towerUnits.map(u => u.bhk)));

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Building className="h-5 w-5 text-amber-400" />
            Towers, Floor Architecture & Unit Matrix
          </h2>
          <p className="text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • One-Go tower creator, dynamic formula pricing, and floor customization
          </p>
        </div>
        <button
          onClick={() => setShowOneGoModal(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
        >
          <Plus className="h-4 w-4" /> Create Tower (One-Go)
        </button>
      </div>

      {projTowers.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <Building className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No towers created yet</h3>
            <p className="text-slate-400 max-w-sm mx-auto">
              Launch the One-Go Tower Creator to build your entire building structure, basement levels, floor tiers, and priced units in one unified step.
            </p>
          </div>
          <button
            onClick={() => setShowOneGoModal(true)}
            className="px-5 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs shadow-lg shadow-amber-500/20 hover:brightness-110"
          >
            + Launch One-Go Tower Builder
          </button>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Tower Selector Tabs */}
          <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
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

            <button
              onClick={() => setShowOneGoModal(true)}
              className="px-3 py-2 rounded-2xl border border-dashed border-slate-700 text-slate-400 hover:text-amber-400 hover:border-amber-500/50 transition flex items-center gap-1"
            >
              <Plus className="h-3.5 w-3.5" />
              <span>Add Another Wing</span>
            </button>
          </div>

          {activeTower && (
            <div className="space-y-4">
              {/* Active Tower KPI Cards */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
                  <span className="text-slate-400">Total Units</span>
                  <div className="text-2xl font-black text-white">{towerUnits.length} Flats</div>
                  <div className="text-[10px] text-slate-500">{bookedUnitsCount} booked / sold</div>
                </div>

                <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
                  <span className="text-slate-400">Total Inventory GDV</span>
                  <div className="text-2xl font-black text-emerald-400">{formatINR(totalTowerValue)}</div>
                  <div className="text-[10px] text-slate-500">Gross Development Value</div>
                </div>

                <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
                  <span className="text-slate-400">Total Super Built-Up</span>
                  <div className="text-2xl font-black text-amber-400">{totalSuperBuiltUp.toLocaleString('en-IN')} sq.ft</div>
                  <div className="text-[10px] text-slate-500">Carpet: {totalCarpet.toLocaleString('en-IN')} sq.ft</div>
                </div>

                <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
                  <span className="text-slate-400">Parking Allocation</span>
                  <div className="text-2xl font-black text-blue-400">{activeTower.parking_capacity || 0} Bays</div>
                  <div className="text-[10px] text-slate-500">{activeTower.basement_floors || 0} Basements + Stilt</div>
                </div>
              </div>

              {/* Search & Filter Bar */}
              <div className="p-3 rounded-2xl bg-slate-900 border border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="flex items-center gap-2 flex-1 max-w-md">
                  <div className="relative w-full">
                    <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-500" />
                    <input
                      placeholder="Search unit number, BHK, floor..."
                      value={searchQuery}
                      onChange={e => setSearchQuery(e.target.value)}
                      className="w-full pl-9 pr-3 py-1.5 rounded-xl bg-slate-950 border border-slate-700 text-slate-200 text-xs focus:border-amber-500 focus:outline-none"
                    />
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <select
                    value={statusFilter}
                    onChange={e => setStatusFilter(e.target.value)}
                    className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-200 text-xs"
                  >
                    <option value="all">All Statuses</option>
                    <option value="available">Available</option>
                    <option value="hold">On Hold</option>
                    <option value="booked">Booked</option>
                    <option value="sold">Sold</option>
                  </select>

                  <select
                    value={bhkFilter}
                    onChange={e => setBhkFilter(e.target.value)}
                    className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-200 text-xs"
                  >
                    <option value="all">All BHK Types</option>
                    {allBhkTypes.map(b => (
                      <option key={b} value={b}>{b}</option>
                    ))}
                  </select>

                  <button
                    onClick={() => deleteTower(activeTower.id)}
                    className="p-1.5 text-slate-500 hover:text-rose-400 rounded-xl hover:bg-slate-800 transition"
                    title="Delete Tower"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>

              {/* Floor-by-Floor Unit Architecture Grid */}
              <div className="space-y-3">
                {towerFloors.map(fl => {
                  let floorUnits = units.filter(u => u.tower_id === activeTower.id && (u.floor_id === fl.id || u.floor_number === fl.floor_number));

                  // Apply search & filters
                  if (searchQuery.trim()) {
                    const q = searchQuery.toLowerCase();
                    floorUnits = floorUnits.filter(u => u.flat_no.toLowerCase().includes(q) || u.bhk.toLowerCase().includes(q));
                  }
                  if (statusFilter !== 'all') {
                    floorUnits = floorUnits.filter(u => u.status === statusFilter);
                  }
                  if (bhkFilter !== 'all') {
                    floorUnits = floorUnits.filter(u => u.bhk === bhkFilter);
                  }

                  return (
                    <div key={fl.id} className="p-4 rounded-2xl border border-slate-800 bg-slate-900/80 space-y-3">
                      <div className="flex items-center justify-between border-b border-slate-800/60 pb-2.5">
                        <div className="flex items-center gap-3">
                          <span className="px-3 py-1 rounded-xl bg-slate-950 border border-slate-800 font-mono font-bold text-amber-400 text-xs">
                            {fl.floor_name || `Floor ${fl.floor_number}`}
                          </span>
                          <span className="px-2 py-0.5 rounded-lg bg-slate-900 border border-slate-800 text-[10px] text-slate-400 uppercase">
                            {fl.floor_type}
                          </span>
                          <span className="text-slate-400 text-[11px]">
                            {floorUnits.length} Unit{floorUnits.length === 1 ? '' : 's'}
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

                      {/* Units Cards Matrix */}
                      {floorUnits.length === 0 ? (
                        <div className="text-[11px] text-slate-500 py-1">
                          No units match current filter on this storey.
                        </div>
                      ) : (
                        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
                          {floorUnits.map(unit => (
                            <div
                              key={unit.id}
                              className="p-3.5 rounded-xl bg-slate-950 border border-slate-800 hover:border-slate-700 transition space-y-2 flex flex-col justify-between"
                            >
                              <div className="space-y-1.5">
                                <div className="flex items-start justify-between">
                                  <div>
                                    <span className="font-black text-white text-sm">{unit.flat_no}</span>
                                    <span className="block text-[10px] text-amber-400 font-bold uppercase">{unit.bhk}</span>
                                  </div>
                                  <span className={`px-2 py-0.5 rounded-lg text-[9px] font-bold uppercase ${
                                    unit.status === 'available' ? 'bg-emerald-500/20 text-emerald-300' :
                                    unit.status === 'booked' ? 'bg-blue-500/20 text-blue-300' :
                                    unit.status === 'sold' ? 'bg-purple-500/20 text-purple-300' :
                                    'bg-amber-500/20 text-amber-300'
                                  }`}>
                                    {unit.status}
                                  </span>
                                </div>

                                <div className="text-[10px] text-slate-400 space-y-0.5 font-mono">
                                  <div>Carpet: <strong className="text-slate-200">{unit.carpet_area} sq.ft</strong> • SBUA: {unit.super_built_up_area || Math.round(unit.carpet_area * 1.45)} sq.ft</div>
                                  {unit.rate_per_sqft && (
                                    <div className="text-slate-500">Rate: ₹{unit.rate_per_sqft.toLocaleString('en-IN')}/sq.ft</div>
                                  )}
                                </div>

                                <div className="pt-1">
                                  <div className="font-mono font-bold text-emerald-400 text-sm">
                                    {formatINR(unit.total_price)}
                                  </div>
                                  {unit.is_manual_price && (
                                    <span className="text-[9px] text-amber-400 font-mono">★ Manually Overridden</span>
                                  )}
                                </div>
                              </div>

                              <div className="pt-2 border-t border-slate-900 flex items-center justify-between text-[10px]">
                                <span className="text-slate-500">{unit.facing || 'East'}</span>
                                <div className="flex items-center gap-1">
                                  <button
                                    onClick={() => setEditingUnit(unit)}
                                    className="p-1 text-slate-400 hover:text-amber-400 rounded hover:bg-slate-900"
                                    title="Edit Unit"
                                  >
                                    <Edit3 className="h-3.5 w-3.5" />
                                  </button>
                                  <button
                                    onClick={() => deleteUnit(unit.id)}
                                    className="p-1 text-slate-500 hover:text-rose-400 rounded hover:bg-slate-900"
                                    title="Delete Unit"
                                  >
                                    <Trash2 className="h-3.5 w-3.5" />
                                  </button>
                                </div>
                              </div>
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

      {/* One-Go Tower Creation Modal */}
      <OneGoTowerModal
        projectId={selectedProject.id}
        isOpen={showOneGoModal}
        onClose={() => setShowOneGoModal(false)}
        onCreateTowerWithStructure={handleCreateTowerWithStructure}
      />

      {/* Edit Unit Modal */}
      {editingUnit && (
        <EditUnitModal
          unit={editingUnit}
          isOpen={true}
          onClose={() => setEditingUnit(null)}
          onSave={(id, updates) => {
            updateUnit(id, updates);
            setEditingUnit(null);
          }}
        />
      )}

      {/* Add Single Unit Modal */}
      {showAddUnitModal && activeTower && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 text-xs">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <Plus className="h-5 w-5 text-amber-400" />
                Add Unit to Floor {targetFloorNumber}
              </h3>
              <button onClick={() => setShowAddUnitModal(false)} className="text-slate-500 hover:text-white">✕</button>
            </div>

            <form onSubmit={handleAddSingleUnit} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Unit Number (Auto-assigned if blank)</label>
                <input
                  placeholder="e.g. A-1401 or Penthouse-1"
                  value={singleUnitForm.flat_no}
                  onChange={e => setSingleUnitForm({...singleUnitForm, flat_no: e.target.value})}
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">BHK / Type (Any text)</label>
                  <input
                    placeholder="2 BHK, Penthouse, Duplex..."
                    value={singleUnitForm.bhk}
                    onChange={e => setSingleUnitForm({...singleUnitForm, bhk: e.target.value})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-semibold"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Carpet Area (sq.ft)</label>
                  <input
                    type="number"
                    min="50"
                    value={singleUnitForm.carpet_area}
                    onChange={e => {
                      const val = Number(e.target.value);
                      setSingleUnitForm({
                        ...singleUnitForm,
                        carpet_area: val,
                        super_built_up_area: Math.round(val * 1.45)
                      });
                    }}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Super Built-Up Area</label>
                  <input
                    type="number"
                    min="50"
                    value={singleUnitForm.super_built_up_area}
                    onChange={e => setSingleUnitForm({...singleUnitForm, super_built_up_area: Number(e.target.value)})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Rate per Sq.Ft (₹)</label>
                  <input
                    type="number"
                    min="100"
                    value={singleUnitForm.rate_per_sqft}
                    onChange={e => setSingleUnitForm({...singleUnitForm, rate_per_sqft: Number(e.target.value)})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono text-amber-400 font-bold"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Facing</label>
                  <select
                    value={singleUnitForm.facing}
                    onChange={e => setSingleUnitForm({...singleUnitForm, facing: e.target.value})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                  >
                    <option value="East">East</option>
                    <option value="North">North</option>
                    <option value="North-East">North-East</option>
                    <option value="West">West</option>
                    <option value="South">South</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Parking Allocation</label>
                  <select
                    value={singleUnitForm.parking}
                    onChange={e => setSingleUnitForm({...singleUnitForm, parking: e.target.value})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                  >
                    <option value="1 Covered">1 Covered</option>
                    <option value="2 Covered">2 Covered</option>
                    <option value="1 Open">1 Open</option>
                    <option value="None">None</option>
                  </select>
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
                <button
                  type="button"
                  onClick={() => setShowAddUnitModal(false)}
                  className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110"
                >
                  Add Unit to Storey
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
