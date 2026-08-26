import os
from pathlib import Path

def write(filepath, content):
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"Wrote {filepath}")

# 1. EditUnitModal.tsx
write("frontend/src/components/towers/EditUnitModal.tsx", '''
import React, { useState, useEffect } from 'react';
import { Unit, UnitStatus } from '../../types';
import { Edit2, DollarSign, Calculator, AlertCircle, Check, X } from 'lucide-react';
import { formatINR } from '../../utils/formatters';

interface EditUnitModalProps {
  unit: Unit;
  isOpen: boolean;
  onClose: () => void;
  onSave: (id: string, updates: Partial<Unit>) => void;
}

export const EditUnitModal: React.FC<EditUnitModalProps> = ({
  unit,
  isOpen,
  onClose,
  onSave
}) => {
  const [flatNo, setFlatNo] = useState(unit.flat_no);
  const [bhk, setBhk] = useState(unit.bhk);
  const [unitType, setUnitType] = useState(unit.unit_type || 'Residential');
  const [carpetArea, setCarpetArea] = useState(unit.carpet_area);
  const [superBuiltUpArea, setSuperBuiltUpArea] = useState(unit.super_built_up_area || Math.round(unit.carpet_area * 1.45));
  const [ratePerSqft, setRatePerSqft] = useState(unit.rate_per_sqft || Math.round(unit.base_price / (unit.super_built_up_area || unit.carpet_area || 1)));
  const [pricingBasis, setPricingBasis] = useState<'carpet' | 'super_built_up' | 'custom'>(unit.pricing_area_basis || 'super_built_up');
  const [basePrice, setBasePrice] = useState(unit.base_price);
  const [isManualOverride, setIsManualOverride] = useState(unit.is_manual_price || false);
  const [otherCharges, setOtherCharges] = useState(unit.other_charges || 0);
  const [facing, setFacing] = useState(unit.facing || 'East');
  const [parking, setParking] = useState(unit.parking || '1 Covered');
  const [status, setStatus] = useState<UnitStatus>(unit.status);
  const [customNotes, setCustomNotes] = useState(unit.custom_notes || '');

  // Auto-calculate base price when area, rate, or basis changes unless manually overridden
  useEffect(() => {
    if (!isManualOverride) {
      const activeArea = pricingBasis === 'carpet' ? carpetArea : superBuiltUpArea;
      const calculated = Math.round(activeArea * ratePerSqft);
      setBasePrice(calculated);
    }
  }, [carpetArea, superBuiltUpArea, ratePerSqft, pricingBasis, isManualOverride]);

  if (!isOpen) return null;

  const totalPrice = Number(basePrice) + Number(otherCharges);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!flatNo.trim()) {
      alert('Unit number cannot be blank');
      return;
    }
    if (carpetArea <= 0) {
      alert('Carpet area must be greater than 0');
      return;
    }

    onSave(unit.id, {
      flat_no: flatNo.trim(),
      bhk,
      unit_type: unitType,
      carpet_area: Number(carpetArea),
      built_up_area: Math.round(Number(carpetArea) * 1.25),
      super_built_up_area: Number(superBuiltUpArea),
      rate_per_sqft: Number(ratePerSqft),
      pricing_area_basis: pricingBasis,
      is_manual_price: isManualOverride,
      base_price: Number(basePrice),
      other_charges: Number(otherCharges),
      total_price: totalPrice,
      facing,
      parking,
      status,
      custom_notes: customNotes.trim()
    });

    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 text-xs font-sans">
      <div className="w-full max-w-xl rounded-3xl border border-slate-800 bg-slate-900 shadow-2xl p-6 space-y-4 max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between border-b border-slate-800 pb-3">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-amber-500/20 text-amber-400 font-bold">
              <Edit2 className="h-4 w-4" />
            </div>
            <div>
              <h3 className="text-base font-bold text-white">Edit Unit {unit.flat_no}</h3>
              <p className="text-[11px] text-slate-400">Floor {unit.floor_number} • Configure specs, area metrics, rate & pricing</p>
            </div>
          </div>
          <button onClick={onClose} className="p-1 text-slate-500 hover:text-white rounded-lg hover:bg-slate-800">
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Identity & Type */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Unit Number *</label>
              <input
                required
                value={flatNo}
                onChange={e => setFlatNo(e.target.value)}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono"
              />
            </div>
            <div>
              <label className="block text-slate-300 font-semibold mb-1">BHK / Configuration *</label>
              <input
                required
                placeholder="2 BHK, Penthouse, Duplex..."
                value={bhk}
                onChange={e => setBhk(e.target.value)}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-semibold"
              />
            </div>
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Unit Category</label>
              <select
                value={unitType}
                onChange={e => setUnitType(e.target.value)}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
              >
                <option value="Residential">Residential Flat</option>
                <option value="Penthouse">Luxury Penthouse</option>
                <option value="Duplex">Duplex Residence</option>
                <option value="Commercial">Commercial / Office</option>
                <option value="Shop">Retail Shop</option>
                <option value="Villa">Villa Suite</option>
              </select>
            </div>
          </div>

          {/* Area Metrics */}
          <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-3">
            <div className="font-bold text-white flex items-center justify-between">
              <span>Area Measurements & Pricing Formula</span>
              <span className="text-[10px] text-amber-400 font-mono">
                Formula: {pricingBasis === 'carpet' ? 'Carpet Area' : 'Super Built-Up'} × Rate/sq.ft
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="block text-slate-400 mb-1">Carpet Area (sq.ft) *</label>
                <input
                  type="number"
                  required
                  min="50"
                  value={carpetArea}
                  onChange={e => setCarpetArea(Number(e.target.value))}
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-slate-100 font-mono"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Super Built-Up Area (sq.ft)</label>
                <input
                  type="number"
                  required
                  min="50"
                  value={superBuiltUpArea}
                  onChange={e => setSuperBuiltUpArea(Number(e.target.value))}
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-slate-100 font-mono"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Rate per Sq.Ft (₹)</label>
                <input
                  type="number"
                  required
                  min="100"
                  value={ratePerSqft}
                  onChange={e => setRatePerSqft(Number(e.target.value))}
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-slate-100 font-mono text-amber-400 font-bold"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
              <div>
                <label className="block text-slate-400 mb-1">Pricing Area Basis</label>
                <select
                  value={pricingBasis}
                  onChange={e => setPricingBasis(e.target.value as any)}
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-slate-100"
                >
                  <option value="super_built_up">Super Built-Up Area ({superBuiltUpArea} sq.ft)</option>
                  <option value="carpet">RERA Carpet Area ({carpetArea} sq.ft)</option>
                </select>
              </div>

              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="text-slate-400">Base Price (₹)</label>
                  <label className="flex items-center gap-1.5 text-[10px] text-slate-400 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={isManualOverride}
                      onChange={e => setIsManualOverride(e.target.checked)}
                      className="rounded border-slate-700"
                    />
                    <span>Manual Override</span>
                  </label>
                </div>
                <input
                  type="number"
                  value={basePrice}
                  disabled={!isManualOverride}
                  onChange={e => setBasePrice(Number(e.target.value))}
                  className={`w-full rounded-xl border px-3 py-2 font-mono font-bold ${
                    isManualOverride
                      ? 'border-amber-500 bg-slate-900 text-amber-300'
                      : 'border-slate-800 bg-slate-950 text-slate-300 opacity-90'
                  }`}
                />
              </div>
            </div>
          </div>

          {/* Pricing Addons & Details */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Other Charges (PLC/Parking/GST)</label>
              <input
                type="number"
                min="0"
                value={otherCharges}
                onChange={e => setOtherCharges(Number(e.target.value))}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono"
              />
            </div>
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Facing Orientation</label>
              <select
                value={facing}
                onChange={e => setFacing(e.target.value)}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
              >
                <option value="East">East (Vaastu Compliant)</option>
                <option value="North">North Facing</option>
                <option value="North-East">North-East (Ishanya)</option>
                <option value="West">West Facing</option>
                <option value="South">South Facing</option>
                <option value="Clubhouse Facing">Clubhouse Facing</option>
                <option value="Garden Facing">Garden / Pool Facing</option>
              </select>
            </div>
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Parking Allocation</label>
              <select
                value={parking}
                onChange={e => setParking(e.target.value)}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
              >
                <option value="1 Covered">1 Covered Stilt/Basement</option>
                <option value="2 Covered">2 Covered Stilt/Basement</option>
                <option value="3 Covered">3 Covered Bays (Penthouse)</option>
                <option value="1 Open">1 Open Parking</option>
                <option value="None">None</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Inventory Status</label>
              <select
                value={status}
                onChange={e => setStatus(e.target.value as UnitStatus)}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-bold"
              >
                <option value="available">🟢 Available for Booking</option>
                <option value="hold">🟡 On Hold (Token Pending)</option>
                <option value="booked">🔵 Booked (Agreement Done)</option>
                <option value="sold">🟣 Fully Sold / Registered</option>
                <option value="cancelled">🔴 Cancelled</option>
              </select>
            </div>
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Notes / Key Features</label>
              <input
                placeholder="e.g. Wrap-around balcony, Private terrace"
                value={customNotes}
                onChange={e => setCustomNotes(e.target.value)}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
              />
            </div>
          </div>

          {/* Total Price Callout */}
          <div className="p-3.5 rounded-2xl bg-amber-500/10 border border-amber-500/20 flex items-center justify-between">
            <span className="font-bold text-slate-200">Total Unit Value:</span>
            <div className="text-right">
              <span className="text-base font-black text-amber-400 font-mono">{formatINR(totalPrice)}</span>
              <div className="text-[10px] text-slate-400">
                Base: {formatINR(basePrice)} + Charges: {formatINR(otherCharges)}
              </div>
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-2 border-t border-slate-800">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 hover:bg-slate-700"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110"
            >
              Save Unit Changes
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
''')

# 2. OneGoTowerModal.tsx - Comprehensive One-Go Tower Creation Flow with Live Summary & Floor Assignment
write("frontend/src/components/towers/OneGoTowerModal.tsx", '''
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
''')

# 3. Update TowersPage.tsx with OneGoTowerModal and EditUnitModal integration
write("frontend/src/pages/TowersPage.tsx", '''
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
''')

print("Step: Successfully built OneGoTowerModal, EditUnitModal, and TowersPage!")
