import React, { useState, useMemo } from 'react';
import { 
  Building2, Layers, DollarSign, Calculator, CheckCircle2, 
  AlertTriangle, Plus, Trash2, Copy, Sparkles, ArrowRight, X
} from 'lucide-react';
import { formatINR } from '../../utils/formatters';

interface OneGoTowerModalProps {
  projectId: string;
  isOpen: boolean;
  onClose: () => void;
  onCreateTowerWithStructure: (payload: {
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
      units: {
        flatNo: string;
        bhk: string;
        unitType: string;
        carpetArea: number;
        superBuiltUpArea: number;
        ratePerSqft: number;
        pricingBasis: 'carpet' | 'super_built_up' | 'custom';
        basePrice: number;
        otherCharges: number;
        totalPrice: number;
        facing: string;
        parking: string;
      }[];
    }[];
  }) => void;
}

interface UnitProfile {
  id: string;
  bhk: string;
  unitType: string;
  carpetArea: number;
  superBuiltUpArea: number;
  ratePerSqft: number;
  pricingBasis: 'carpet' | 'super_built_up';
  otherCharges: number;
  facing: string;
  parking: string;
}

interface TierRule {
  id: string;
  name: string;
  fromFloor: number;
  toFloor: number;
  floorType: string;
  unitProfiles: UnitProfile[];
}

export const OneGoTowerModal: React.FC<OneGoTowerModalProps> = ({
  projectId,
  isOpen,
  onClose,
  onCreateTowerWithStructure
}) => {
  // Step navigation (1: Tower Details -> 2: Tier Strategy & Templates -> 3: Review & Generate)
  const [currentStep, setCurrentStep] = useState<1 | 2 | 3>(1);

  // Tower Basic Info
  const [towerName, setTowerName] = useState('Tower A - Royal Wing');
  const [towerType, setTowerType] = useState('Residential High-Rise');
  const [basementCount, setBasementCount] = useState(2);
  const [podiumCount, setPodiumCount] = useState(1);
  const [hasGroundFloor, setHasGroundFloor] = useState(true);
  const [typicalFloorCount, setTypicalFloorCount] = useState(18);
  const [parkingCapacity, setParkingCapacity] = useState(90);
  const [startDate, setStartDate] = useState(new Date().toISOString().split('T')[0]);
  const [endDate, setEndDate] = useState('');
  const [description, setDescription] = useState('');

  // Default Unit Profiles
  const defaultStandardUnits: UnitProfile[] = [
    { id: '1', bhk: '2 BHK', unitType: 'Residential', carpetArea: 680, superBuiltUpArea: 980, ratePerSqft: 8500, pricingBasis: 'super_built_up', otherCharges: 350000, facing: 'East', parking: '1 Covered' },
    { id: '2', bhk: '2 BHK', unitType: 'Residential', carpetArea: 680, superBuiltUpArea: 980, ratePerSqft: 8500, pricingBasis: 'super_built_up', otherCharges: 350000, facing: 'North', parking: '1 Covered' },
    { id: '3', bhk: '3 BHK', unitType: 'Residential', carpetArea: 1050, superBuiltUpArea: 1520, ratePerSqft: 8800, pricingBasis: 'super_built_up', otherCharges: 450000, facing: 'East', parking: '2 Covered' },
    { id: '4', bhk: '3 BHK', unitType: 'Residential', carpetArea: 1050, superBuiltUpArea: 1520, ratePerSqft: 8800, pricingBasis: 'super_built_up', otherCharges: 450000, facing: 'North', parking: '2 Covered' },
  ];

  const defaultPenthouseUnits: UnitProfile[] = [
    { id: 'p1', bhk: '5 BHK Penthouse', unitType: 'Penthouse', carpetArea: 2400, superBuiltUpArea: 3500, ratePerSqft: 11500, pricingBasis: 'super_built_up', otherCharges: 1000000, facing: 'North-East', parking: '3 Covered' },
    { id: 'p2', bhk: '5 BHK Penthouse', unitType: 'Penthouse', carpetArea: 2400, superBuiltUpArea: 3500, ratePerSqft: 11500, pricingBasis: 'super_built_up', otherCharges: 1000000, facing: 'East', parking: '3 Covered' },
  ];

  // Tier Strategy Rules
  const [tierRules, setTierRules] = useState<TierRule[]>([
    {
      id: 'tier_1',
      name: 'Typical Floors (1 to 16)',
      fromFloor: 1,
      toFloor: 16,
      floorType: 'Residential',
      unitProfiles: defaultStandardUnits
    },
    {
      id: 'tier_2',
      name: 'Sky Penthouse Floors (17 to 18)',
      fromFloor: 17,
      toFloor: 18,
      floorType: 'Penthouse',
      unitProfiles: defaultPenthouseUnits
    }
  ]);

  // Generate All Floor objects based on rules & configuration
  const generatedStructure = useMemo(() => {
    const prefix = towerName.replace(/[^A-Za-z0-9]/g, '').substring(0, 3).toUpperCase() || 'T';
    const floorsList: {
      floorNumber: number;
      floorName: string;
      floorType: string;
      units: {
        flatNo: string;
        bhk: string;
        unitType: string;
        carpetArea: number;
        superBuiltUpArea: number;
        ratePerSqft: number;
        pricingBasis: 'carpet' | 'super_built_up' | 'custom';
        basePrice: number;
        otherCharges: number;
        totalPrice: number;
        facing: string;
        parking: string;
      }[];
    }[] = [];

    // 1. Basements
    for (let b = basementCount; b >= 1; b--) {
      floorsList.push({
        floorNumber: -b,
        floorName: `Basement ${b} (Parking & Utilities)`,
        floorType: 'Parking',
        units: []
      });
    }

    // 2. Ground Floor
    if (hasGroundFloor) {
      floorsList.push({
        floorNumber: 0,
        floorName: 'Ground Floor (Lobby & Amenities)',
        floorType: 'Amenity',
        units: []
      });
    }

    // 3. Podiums
    for (let p = 1; p <= podiumCount; p++) {
      floorsList.push({
        floorNumber: p * 100, // identifier for podium
        floorName: `Podium Level ${p}`,
        floorType: 'Podium',
        units: []
      });
    }

    // 4. Typical & Upper Floors (1 to typicalFloorCount)
    for (let f = 1; f <= typicalFloorCount; f++) {
      // Find matching tier
      const matchingTier = tierRules.find(t => f >= t.fromFloor && f <= t.toFloor);
      const unitsOnThisFloor: any[] = [];

      if (matchingTier && matchingTier.unitProfiles.length > 0) {
        matchingTier.unitProfiles.forEach((profile, idx) => {
          const flatNo = `${prefix}-${f}${String(idx + 1).padStart(2, '0')}`;
          const activeArea = profile.pricingBasis === 'carpet' ? profile.carpetArea : profile.superBuiltUpArea;
          const basePrice = Math.round(activeArea * profile.ratePerSqft);
          const totalPrice = basePrice + profile.otherCharges;

          unitsOnThisFloor.push({
            flatNo,
            bhk: profile.bhk,
            unitType: profile.unitType,
            carpetArea: profile.carpetArea,
            superBuiltUpArea: profile.superBuiltUpArea,
            ratePerSqft: profile.ratePerSqft,
            pricingBasis: profile.pricingBasis,
            basePrice,
            otherCharges: profile.otherCharges,
            totalPrice,
            facing: profile.facing,
            parking: profile.parking
          });
        });
      }

      floorsList.push({
        floorNumber: f,
        floorName: `Floor ${f}`,
        floorType: matchingTier?.floorType || 'Residential',
        units: unitsOnThisFloor
      });
    }

    return floorsList;
  }, [towerName, basementCount, podiumCount, hasGroundFloor, typicalFloorCount, tierRules]);

  // Live Summary Calculations
  const liveSummary = useMemo(() => {
    let totalUnits = 0;
    let totalCarpet = 0;
    let totalSuperBuiltUp = 0;
    let totalInventoryValue = 0;
    const bhkDistribution: Record<string, number> = {};
    let configuredFloors = 0;
    let unconfiguredFloors = 0;

    generatedStructure.forEach(fl => {
      if (fl.units.length > 0) {
        configuredFloors++;
        fl.units.forEach(u => {
          totalUnits++;
          totalCarpet += u.carpetArea;
          totalSuperBuiltUp += u.superBuiltUpArea;
          totalInventoryValue += u.totalPrice;
          bhkDistribution[u.bhk] = (bhkDistribution[u.bhk] || 0) + 1;
        });
      } else if (fl.floorNumber > 0) {
        unconfiguredFloors++;
      }
    });

    return {
      totalFloors: generatedStructure.length,
      habitableFloors: typicalFloorCount,
      totalUnits,
      totalCarpet,
      totalSuperBuiltUp,
      totalInventoryValue,
      bhkDistribution,
      configuredFloors,
      unconfiguredFloors
    };
  }, [generatedStructure, typicalFloorCount]);

  if (!isOpen) return null;

  const handleFinalSubmit = () => {
    if (!towerName.trim()) {
      alert('Please provide a tower name');
      return;
    }
    if (liveSummary.totalUnits === 0) {
      if (!confirm('No units were configured on habitable floors. Do you want to create the empty tower structure anyway?')) {
        return;
      }
    }

    onCreateTowerWithStructure({
      towerName: towerName.trim(),
      towerType,
      basementFloors: basementCount,
      podiumFloors: podiumCount,
      groundFloor: hasGroundFloor,
      typicalFloors: typicalFloorCount,
      parkingCapacity,
      startDate,
      endDate,
      description,
      floorsData: generatedStructure
    });

    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/85 backdrop-blur-md p-4 text-xs font-sans">
      <div className="w-full max-w-5xl rounded-3xl border border-slate-800 bg-slate-900 shadow-2xl p-6 flex flex-col max-h-[92vh] overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-800 pb-4 shrink-0">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/20">
              <Building2 className="h-6 w-6" />
            </div>
            <div>
              <h2 className="text-lg font-black text-white tracking-tight flex items-center gap-2">
                <span>One-Go Tower Builder & Unit Architect</span>
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300 font-mono font-bold">ERP</span>
              </h2>
              <p className="text-slate-400">Configure tower structural levels, floor unit templates, rates, and inventory in one flow</p>
            </div>
          </div>
          <button onClick={onClose} className="p-2 text-slate-500 hover:text-white rounded-xl hover:bg-slate-800">
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Step Indicator */}
        <div className="flex items-center justify-between py-3 border-b border-slate-800/80 shrink-0">
          <div className="flex items-center gap-2">
            {[
              { step: 1, label: '1. Tower Structure & Levels' },
              { step: 2, label: '2. Floor Tier Strategies & Rates' },
              { step: 3, label: '3. Live Verification & Create' }
            ].map(item => (
              <button
                key={item.step}
                onClick={() => setCurrentStep(item.step as any)}
                className={`px-3 py-1.5 rounded-xl font-bold transition flex items-center gap-1.5 ${
                  currentStep === item.step
                    ? 'bg-amber-500 text-slate-950 shadow-md'
                    : 'bg-slate-950 text-slate-400 hover:text-white border border-slate-800'
                }`}
              >
                <span>{item.label}</span>
              </button>
            ))}
          </div>

          <div className="hidden lg:flex items-center gap-3 text-[11px] font-mono">
            <span className="text-slate-400">Inventory: <strong className="text-white">{liveSummary.totalUnits} Flats</strong></span>
            <span className="text-slate-400">Value: <strong className="text-emerald-400">{formatINR(liveSummary.totalInventoryValue)}</strong></span>
          </div>
        </div>

        {/* Scrollable Content Area */}
        <div className="flex-1 overflow-y-auto py-4 space-y-6">
          {/* STEP 1: Tower Details & Levels */}
          {currentStep === 1 && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Tower / Wing Name *</label>
                  <input
                    required
                    placeholder="e.g. Tower A - Imperial Wing"
                    value={towerName}
                    onChange={e => setTowerName(e.target.value)}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-slate-100 font-bold"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Development Category</label>
                  <select
                    value={towerType}
                    onChange={e => setTowerType(e.target.value)}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-slate-100"
                  >
                    <option value="Residential High-Rise">Residential High-Rise</option>
                    <option value="Ultra-Luxury Residences">Ultra-Luxury Residences</option>
                    <option value="Commercial Complex">Commercial Complex</option>
                    <option value="Mixed Use (Retail + Flats)">Mixed Use (Retail + Flats)</option>
                    <option value="Villa Suites">Villa Suites</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Total Parking Bay Allotment</label>
                  <input
                    type="number"
                    min="0"
                    value={parkingCapacity}
                    onChange={e => setParkingCapacity(Number(e.target.value))}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-slate-100 font-mono"
                  />
                </div>
              </div>

              {/* Structural Levels Matrix */}
              <div className="p-5 rounded-3xl bg-slate-950 border border-slate-800 space-y-3">
                <div className="font-bold text-white flex items-center justify-between">
                  <span>Structural Height & Floor Stacking</span>
                  <span className="text-[10px] text-amber-400 font-mono">
                    Total: {basementCount + (hasGroundFloor ? 1 : 0) + podiumCount + typicalFloorCount} Storey Levels
                  </span>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div className="p-3 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
                    <label className="text-slate-400 font-semibold block text-[11px]">Basement Levels</label>
                    <input
                      type="number"
                      min="0"
                      max="6"
                      value={basementCount}
                      onChange={e => setBasementCount(Number(e.target.value))}
                      className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono text-center font-bold"
                    />
                    <span className="text-[10px] text-slate-500 block text-center">B1, B2... (Parking)</span>
                  </div>

                  <div className="p-3 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
                    <label className="text-slate-400 font-semibold block text-[11px]">Ground Floor</label>
                    <select
                      value={hasGroundFloor ? 'yes' : 'no'}
                      onChange={e => setHasGroundFloor(e.target.value === 'yes')}
                      className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 text-center font-bold"
                    >
                      <option value="yes">Yes (Level 0)</option>
                      <option value="no">No Ground</option>
                    </select>
                    <span className="text-[10px] text-slate-500 block text-center">Lobby / Entrance</span>
                  </div>

                  <div className="p-3 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
                    <label className="text-slate-400 font-semibold block text-[11px]">Podium Storeys</label>
                    <input
                      type="number"
                      min="0"
                      max="10"
                      value={podiumCount}
                      onChange={e => setPodiumCount(Number(e.target.value))}
                      className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono text-center font-bold"
                    />
                    <span className="text-[10px] text-slate-500 block text-center">P1, P2... (Amenities)</span>
                  </div>

                  <div className="p-3 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
                    <label className="text-amber-400 font-semibold block text-[11px]">Habitable Floors</label>
                    <input
                      type="number"
                      min="1"
                      max="100"
                      value={typicalFloorCount}
                      onChange={e => setTypicalFloorCount(Number(e.target.value))}
                      className="w-full rounded-xl border border-amber-500/50 bg-slate-950 px-3 py-2 text-amber-400 font-mono text-center font-black text-sm"
                    />
                    <span className="text-[10px] text-slate-400 block text-center">Floors 1 to {typicalFloorCount}</span>
                  </div>
                </div>
              </div>

              {/* Dates & Timeline */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Tower Construction Start Date</label>
                  <input
                    type="date"
                    value={startDate}
                    onChange={e => setStartDate(e.target.value)}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Target Completion Date</label>
                  <input
                    type="date"
                    value={endDate}
                    onChange={e => setEndDate(e.target.value)}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                  />
                </div>
              </div>
            </div>
          )}

          {/* STEP 2: Tier Strategies & Unit Profiles */}
          {currentStep === 2 && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-sm font-bold text-white">Floor Tier Strategies & Bespoke Unit Configurations</h3>
                  <p className="text-slate-400">Configure different unit layouts, carpet areas, and rates for different floor bands</p>
                </div>

                <button
                  type="button"
                  onClick={() => {
                    const newTier: TierRule = {
                      id: `tier_${Date.now()}`,
                      name: `Upper Tier (${tierRules.length + 1})`,
                      fromFloor: 1,
                      toFloor: typicalFloorCount,
                      floorType: 'Residential',
                      unitProfiles: [
                        { id: `${Date.now()}_1`, bhk: '3 BHK', unitType: 'Residential', carpetArea: 1050, superBuiltUpArea: 1520, ratePerSqft: 9000, pricingBasis: 'super_built_up', otherCharges: 450000, facing: 'East', parking: '2 Covered' }
                      ]
                    };
                    setTierRules([...tierRules, newTier]);
                  }}
                  className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-amber-400 font-bold"
                >
                  + Add Custom Floor Tier
                </button>
              </div>

              {/* Tiers List */}
              <div className="space-y-4">
                {tierRules.map((tier, tierIdx) => (
                  <div key={tier.id} className="p-5 rounded-3xl bg-slate-950 border border-slate-800 space-y-4">
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800/80 pb-3">
                      <div className="flex items-center gap-3">
                        <span className="px-2.5 py-1 rounded-xl bg-amber-500 text-slate-950 font-bold font-mono text-[11px]">
                          Tier {tierIdx + 1}
                        </span>
                        <input
                          value={tier.name}
                          onChange={e => {
                            const copy = [...tierRules];
                            copy[tierIdx].name = e.target.value;
                            setTierRules(copy);
                          }}
                          className="bg-transparent font-bold text-white text-sm border-b border-dashed border-slate-700 focus:border-amber-400 focus:outline-none"
                        />
                      </div>

                      <div className="flex items-center gap-2">
                        <span className="text-slate-400">Floors:</span>
                        <input
                          type="number"
                          min="1"
                          max={typicalFloorCount}
                          value={tier.fromFloor}
                          onChange={e => {
                            const copy = [...tierRules];
                            copy[tierIdx].fromFloor = Number(e.target.value);
                            setTierRules(copy);
                          }}
                          className="w-16 rounded-lg bg-slate-900 border border-slate-700 px-2 py-1 text-center font-mono text-slate-100 font-bold"
                        />
                        <span className="text-slate-400">to</span>
                        <input
                          type="number"
                          min="1"
                          max={typicalFloorCount}
                          value={tier.toFloor}
                          onChange={e => {
                            const copy = [...tierRules];
                            copy[tierIdx].toFloor = Number(e.target.value);
                            setTierRules(copy);
                          }}
                          className="w-16 rounded-lg bg-slate-900 border border-slate-700 px-2 py-1 text-center font-mono text-slate-100 font-bold"
                        />

                        {tierRules.length > 1 && (
                          <button
                            type="button"
                            onClick={() => setTierRules(tierRules.filter((_, i) => i !== tierIdx))}
                            className="p-1.5 text-slate-500 hover:text-rose-400 ml-2"
                            title="Remove tier"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        )}
                      </div>
                    </div>

                    {/* Unit Profiles inside this tier */}
                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-[11px] text-slate-400">
                        <span>Units per Storey in this Tier ({tier.unitProfiles.length} flats per floor)</span>
                        <button
                          type="button"
                          onClick={() => {
                            const copy = [...tierRules];
                            copy[tierIdx].unitProfiles.push({
                              id: `u_${Date.now()}`,
                              bhk: '2 BHK',
                              unitType: 'Residential',
                              carpetArea: 700,
                              superBuiltUpArea: 1000,
                              ratePerSqft: 8500,
                              pricingBasis: 'super_built_up',
                              otherCharges: 350000,
                              facing: 'East',
                              parking: '1 Covered'
                            });
                            setTierRules(copy);
                          }}
                          className="text-amber-400 font-bold hover:underline"
                        >
                          + Add Unit to this Tier
                        </button>
                      </div>

                      <div className="grid grid-cols-1 gap-2.5">
                        {tier.unitProfiles.map((unit, unitIdx) => {
                          const activeArea = unit.pricingBasis === 'carpet' ? unit.carpetArea : unit.superBuiltUpArea;
                          const calculatedBase = Math.round(activeArea * unit.ratePerSqft);
                          const calculatedTotal = calculatedBase + unit.otherCharges;

                          return (
                            <div key={unit.id} className="p-3 rounded-2xl bg-slate-900 border border-slate-800 grid grid-cols-1 sm:grid-cols-12 gap-2 items-center">
                              <div className="sm:col-span-2">
                                <span className="text-[10px] text-slate-500 block">BHK / Type</span>
                                <input
                                  value={unit.bhk}
                                  onChange={e => {
                                    const copy = [...tierRules];
                                    copy[tierIdx].unitProfiles[unitIdx].bhk = e.target.value;
                                    setTierRules(copy);
                                  }}
                                  className="w-full rounded-lg bg-slate-950 border border-slate-700 px-2 py-1 text-slate-100 font-bold text-xs"
                                />
                              </div>

                              <div className="sm:col-span-2">
                                <span className="text-[10px] text-slate-500 block">Carpet Area (sq.ft)</span>
                                <input
                                  type="number"
                                  min="50"
                                  value={unit.carpetArea}
                                  onChange={e => {
                                    const copy = [...tierRules];
                                    const val = Number(e.target.value);
                                    copy[tierIdx].unitProfiles[unitIdx].carpetArea = val;
                                    copy[tierIdx].unitProfiles[unitIdx].superBuiltUpArea = Math.round(val * 1.45);
                                    setTierRules(copy);
                                  }}
                                  className="w-full rounded-lg bg-slate-950 border border-slate-700 px-2 py-1 text-slate-100 font-mono text-xs"
                                />
                              </div>

                              <div className="sm:col-span-2">
                                <span className="text-[10px] text-slate-500 block">Super Built-Up</span>
                                <input
                                  type="number"
                                  min="50"
                                  value={unit.superBuiltUpArea}
                                  onChange={e => {
                                    const copy = [...tierRules];
                                    copy[tierIdx].unitProfiles[unitIdx].superBuiltUpArea = Number(e.target.value);
                                    setTierRules(copy);
                                  }}
                                  className="w-full rounded-lg bg-slate-950 border border-slate-700 px-2 py-1 text-slate-100 font-mono text-xs"
                                />
                              </div>

                              <div className="sm:col-span-2">
                                <span className="text-[10px] text-slate-500 block">Rate / sq.ft (₹)</span>
                                <input
                                  type="number"
                                  min="100"
                                  value={unit.ratePerSqft}
                                  onChange={e => {
                                    const copy = [...tierRules];
                                    copy[tierIdx].unitProfiles[unitIdx].ratePerSqft = Number(e.target.value);
                                    setTierRules(copy);
                                  }}
                                  className="w-full rounded-lg bg-slate-950 border border-slate-700 px-2 py-1 text-amber-400 font-mono font-bold text-xs"
                                />
                              </div>

                              <div className="sm:col-span-3">
                                <span className="text-[10px] text-slate-500 block">Auto Calculated Total</span>
                                <div className="font-mono font-bold text-emerald-400 text-xs">
                                  {formatINR(calculatedTotal)}
                                </div>
                                <div className="text-[9px] text-slate-500 font-mono">
                                  Base: {formatINR(calculatedBase)}
                                </div>
                              </div>

                              <div className="sm:col-span-1 text-right">
                                {tier.unitProfiles.length > 1 && (
                                  <button
                                    type="button"
                                    onClick={() => {
                                      const copy = [...tierRules];
                                      copy[tierIdx].unitProfiles = copy[tierIdx].unitProfiles.filter((_, i) => i !== unitIdx);
                                      setTierRules(copy);
                                    }}
                                    className="p-1 text-slate-500 hover:text-rose-400"
                                  >
                                    <X className="h-4 w-4" />
                                  </button>
                                )}
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* STEP 3: Live Verification & Review */}
          {currentStep === 3 && (
            <div className="space-y-4">
              {/* Executive Summary Metrics */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-1">
                  <span className="text-slate-400">Total Habitable Units</span>
                  <div className="text-2xl font-black text-white">{liveSummary.totalUnits} Flats</div>
                  <div className="text-[10px] text-slate-500">{liveSummary.configuredFloors} floors configured</div>
                </div>

                <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-1">
                  <span className="text-slate-400">Total Inventory GDV</span>
                  <div className="text-2xl font-black text-emerald-400">{formatINR(liveSummary.totalInventoryValue)}</div>
                  <div className="text-[10px] text-slate-500">Gross Development Value</div>
                </div>

                <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-1">
                  <span className="text-slate-400">Total Super Built-Up</span>
                  <div className="text-2xl font-black text-amber-400">{liveSummary.totalSuperBuiltUp.toLocaleString('en-IN')}</div>
                  <div className="text-[10px] text-slate-500">sq.ft saleable area</div>
                </div>

                <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-1">
                  <span className="text-slate-400">Parking Capacity</span>
                  <div className="text-2xl font-black text-blue-400">{parkingCapacity} Bays</div>
                  <div className="text-[10px] text-slate-500">{basementCount} Basements</div>
                </div>
              </div>

              {/* BHK Distribution Breakdown */}
              <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-2">
                <span className="font-bold text-white">Unit Type Distribution</span>
                <div className="flex flex-wrap gap-2">
                  {Object.entries(liveSummary.bhkDistribution).map(([bhkKey, count]) => (
                    <span key={bhkKey} className="px-3 py-1 rounded-xl bg-slate-900 border border-slate-800 text-slate-200 font-semibold flex items-center gap-2">
                      <span>{bhkKey}:</span>
                      <strong className="text-amber-400">{count} units</strong>
                    </span>
                  ))}
                </div>
              </div>

              {/* Storey Breakdown Preview Table */}
              <div className="rounded-2xl border border-slate-800 bg-slate-950 overflow-hidden">
                <div className="p-3 border-b border-slate-800 font-bold text-white flex justify-between items-center">
                  <span>Storey-by-Storey Configuration Audit</span>
                  <span className="text-[11px] text-slate-400">{generatedStructure.length} Total Levels</span>
                </div>
                <div className="max-h-60 overflow-y-auto divide-y divide-slate-800 text-[11px]">
                  {generatedStructure.map(fl => (
                    <div key={fl.floorNumber} className="p-3 flex items-center justify-between hover:bg-slate-900/50">
                      <div className="flex items-center gap-3">
                        <span className="font-mono font-bold text-amber-400 w-28">{fl.floorName}</span>
                        <span className="px-2 py-0.5 rounded bg-slate-900 border border-slate-800 text-slate-400 uppercase text-[10px]">
                          {fl.floorType}
                        </span>
                      </div>
                      <div className="flex items-center gap-4">
                        {fl.units.length > 0 ? (
                          <div className="text-right">
                            <span className="font-bold text-white">{fl.units.length} Units</span>
                            <span className="text-slate-400 ml-2">({fl.units.map(u => u.bhk).join(', ')})</span>
                          </div>
                        ) : (
                          <span className="text-slate-500 italic">Non-habitable / Amenity</span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Footer Navigation */}
        <div className="border-t border-slate-800 pt-4 flex items-center justify-between shrink-0">
          <div>
            {currentStep > 1 && (
              <button
                type="button"
                onClick={() => setCurrentStep((currentStep - 1) as any)}
                className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 hover:bg-slate-700 font-bold"
              >
                ← Back
              </button>
            )}
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 hover:bg-slate-700"
            >
              Cancel
            </button>

            {currentStep < 3 ? (
              <button
                type="button"
                onClick={() => setCurrentStep((currentStep + 1) as any)}
                className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 flex items-center gap-1.5"
              >
                <span>Continue</span>
                <ArrowRight className="h-4 w-4" />
              </button>
            ) : (
              <button
                type="button"
                onClick={handleFinalSubmit}
                className="px-6 py-2 rounded-xl bg-emerald-500 text-slate-950 font-black hover:brightness-110 shadow-lg shadow-emerald-500/20 flex items-center gap-1.5"
              >
                <CheckCircle2 className="h-4 w-4" />
                <span>Create Tower & All Units in One Go</span>
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
