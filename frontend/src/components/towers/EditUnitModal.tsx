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
  const [facing, setFacing] = useState(unit.facing || '');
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
                  value={carpetArea || ''}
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
                  value={superBuiltUpArea || ''}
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
                  value={ratePerSqft || ''}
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
                  value={basePrice || ''}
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
                value={otherCharges || ''}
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
