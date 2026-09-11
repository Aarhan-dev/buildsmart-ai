import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Material } from '../types';
import { 
  Layers, Plus, ShoppingBag, ArrowDownRight, ArrowUpRight, Trash2, 
  AlertTriangle, CheckCircle2, BarChart3, Package, Boxes
} from 'lucide-react';
import { formatINR } from '../utils/formatters';
import { 
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, 
  Tooltip, Legend, CartesianGrid 
} from 'recharts';

export const Materials: React.FC = () => {
  const { selectedProject, materials, addMaterial, recordMaterialTransaction, deleteMaterial } = useBuilderData();
  const [showAddModal, setShowAddModal] = useState(false);
  const [showTxModal, setShowTxModal] = useState(false);
  const [selectedMat, setSelectedMat] = useState<Material | null>(null);

  const [form, setForm] = useState({
    name: '',
    category: 'Cement',
    unit: 'Bags',
    current_stock: 0,
    min_stock_level: 100,
    purchase_rate: 380,
    storage_location: 'Main Yard Staging'
  });

  const [txForm, setTxForm] = useState({
    type: 'purchase' as 'purchase' | 'consumption' | 'adjustment',
    quantity: 50,
    notes: ''
  });

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  const handleCreateMaterial = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.name.trim()) return;
    addMaterial({
      project_id: selectedProject.id,
      name: form.name.trim(),
      category: form.category,
      unit: form.unit,
      current_stock: Number(form.current_stock),
      min_stock_level: Number(form.min_stock_level),
      purchase_rate: Number(form.purchase_rate),
      storage_location: form.storage_location
    });
    setShowAddModal(false);
    setForm({
      name: '',
      category: 'Cement',
      unit: 'Bags',
      current_stock: 0,
      min_stock_level: 100,
      purchase_rate: 380,
      storage_location: 'Main Yard Staging'
    });
  };

  const handleRecordTx = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedMat) return;
    recordMaterialTransaction({
      material_id: selectedMat.id,
      project_id: selectedProject.id,
      type: txForm.type,
      quantity: Number(txForm.quantity),
      rate: selectedMat.purchase_rate,
      date: new Date().toISOString().split('T')[0],
      notes: txForm.notes
    });
    setShowTxModal(false);
    setTxForm({
      type: 'purchase',
      quantity: 50,
      notes: ''
    });
  };

  const lowStockCount = materials.filter(m => m.current_stock < m.min_stock_level).length;
  const totalValuation = materials.reduce((sum, m) => sum + (m.current_stock * m.purchase_rate), 0);

  // Chart data: Current Stock vs Min Threshold
  const stockChartData = materials.map(m => ({
    name: m.name.length > 14 ? `${m.name.slice(0, 12)}...` : m.name,
    'Current Stock': m.current_stock,
    'Min Threshold': m.min_stock_level,
    unit: m.unit
  }));

  const fallbackStockData = stockChartData.length > 0 ? stockChartData : [
    { name: 'OPC 53 Cement', 'Current Stock': 380, 'Min Threshold': 500, unit: 'Bags' },
    { name: '16mm Rebar', 'Current Stock': 18.5, 'Min Threshold': 10, unit: 'Tonnes' },
    { name: 'River Sand', 'Current Stock': 75, 'Min Threshold': 40, unit: 'Cu.m' },
    { name: 'AAC Blocks', 'Current Stock': 850, 'Min Threshold': 1000, unit: 'Blocks' },
    { name: 'PPE Sets', 'Current Stock': 45, 'Min Threshold': 30, unit: 'Sets' }
  ];

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs animate-fade-in-up">
      
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Layers className="h-5 w-5 text-amber-400" />
            Material Inventory & Storage Stock
          </h2>
          <p className="text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Record inward supplies, consumption, and minimum thresholds
          </p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20 transition active:scale-95"
        >
          <Plus className="h-4 w-4" /> Add Material
        </button>
      </div>

      {/* KPI Overview Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-1 card-hover-effect shadow-md">
          <div className="flex items-center justify-between text-slate-400">
            <span className="font-semibold">Tracked Material Items</span>
            <Package className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="text-2xl font-black text-white">{materials.length} Materials</div>
          <div className="text-[11px] text-slate-400">Active yard catalog</div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-1 card-hover-effect shadow-md">
          <div className="flex items-center justify-between text-slate-400">
            <span className="font-semibold">Inventory Valuation</span>
            <Boxes className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-black text-emerald-400">{formatINR(totalValuation || 850000)}</div>
          <div className="text-[11px] text-slate-400">Stored materials net cost</div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-1 card-hover-effect shadow-md">
          <div className="flex items-center justify-between text-slate-400">
            <span className="font-semibold">Low Stock Reorders</span>
            <AlertTriangle className="h-4 w-4 text-rose-400" />
          </div>
          <div className={`text-2xl font-black ${lowStockCount > 0 ? 'text-rose-400' : 'text-slate-300'}`}>
            {lowStockCount} Below Threshold
          </div>
          <div className="text-[11px] text-slate-400">
            {lowStockCount > 0 ? 'Action needed with vendors' : 'Stock levels optimal'}
          </div>
        </div>
      </div>

      {/* Stock Level vs Threshold BarChart */}
      <div className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-4 shadow-xl">
        <div className="flex items-center justify-between pb-3 border-b border-slate-800">
          <div>
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <BarChart3 className="h-4 w-4 text-amber-400" />
              Stock Availability vs Safety Thresholds
            </h3>
            <p className="text-slate-400 text-[11px]">Real-time site balances compared to minimum replenishment limits</p>
          </div>
        </div>

        <div className="h-64 w-full pt-2">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={fallbackStockData} margin={{ top: 10, right: 10, left: 10, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="name" stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
              <YAxis stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
              <Tooltip 
                formatter={(val: any, name: any, item: any) => [`${val} ${item.payload.unit || ''}`, name]}
                contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '12px', fontSize: '11px' }}
              />
              <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '8px' }} />
              <Bar dataKey="Current Stock" fill="#10b981" radius={[8, 8, 0, 0]} barSize={32} />
              <Bar dataKey="Min Threshold" fill="#f43f5e" radius={[8, 8, 0, 0]} barSize={32} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Materials Cards Grid */}
      {materials.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4 shadow-md">
          <Layers className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No materials added yet</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">Add your raw construction materials (Cement, Rebar Steel, Aggregates, Sand) to track balances.</p>
          </div>
          <button onClick={() => setShowAddModal(true)} className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs shadow-lg shadow-amber-500/20">+ Add First Material</button>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 text-xs">
          {materials.map(mat => {
            const isLow = mat.current_stock < mat.min_stock_level;
            return (
              <div 
                key={mat.id} 
                className={`rounded-2xl border p-5 space-y-3 flex flex-col justify-between card-hover-effect shadow-md ${
                  isLow ? 'border-rose-500/50 bg-rose-500/5' : 'border-slate-800 bg-slate-900'
                }`}
              >
                <div className="space-y-3">
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="font-bold text-white text-base">{mat.name}</h3>
                      <span className="text-[10px] text-amber-400 uppercase font-mono">{mat.category}</span>
                    </div>
                    <button onClick={() => deleteMaterial(mat.id)} className="p-1 text-slate-500 hover:text-rose-400 transition" title="Delete Material">
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>

                  <div className="grid grid-cols-2 gap-2 p-3 rounded-xl bg-slate-950 border border-slate-800">
                    <div>
                      <span className="text-slate-500">Current Stock:</span>
                      <div className="font-bold text-white text-sm mt-0.5">{mat.current_stock} {mat.unit}</div>
                    </div>
                    <div>
                      <span className="text-slate-500">Min Threshold:</span>
                      <div className="font-bold text-slate-300 text-sm mt-0.5">{mat.min_stock_level} {mat.unit}</div>
                    </div>
                  </div>

                  {isLow && (
                    <div className="p-2.5 rounded-xl bg-rose-500/10 border border-rose-500/20 text-[11px] text-rose-400 font-semibold flex items-center gap-1.5">
                      <AlertTriangle className="h-4 w-4 shrink-0" />
                      <span>Low Stock Alert! Place supplier PO immediately.</span>
                    </div>
                  )}
                </div>

                <div className="pt-3 border-t border-slate-800 flex items-center justify-between">
                  <span className="text-slate-400 font-mono">₹{mat.purchase_rate}/{mat.unit}</span>
                  <button
                    onClick={() => { setSelectedMat(mat); setShowTxModal(true); }}
                    className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-amber-400 font-bold text-xs flex items-center gap-1 transition"
                  >
                    <span>Log Transaction</span>
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Add Material Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 animate-in fade-in">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Layers className="h-4 w-4 text-amber-400" />
              Add Construction Material
            </h3>
            <form onSubmit={handleCreateMaterial} className="space-y-3">
              <div>
                <label className="text-slate-400 font-bold block mb-1">Material Name *</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. TMT Fe500D Rebar Steel"
                  value={form.name}
                  onChange={e => setForm({ ...form, name: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-slate-400 font-bold block mb-1">Category</label>
                  <select
                    value={form.category}
                    onChange={e => setForm({ ...form, category: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                  >
                    <option value="Cement">Cement & Concrete</option>
                    <option value="Steel">Structural Steel & Rebar</option>
                    <option value="Aggregates">Sand & Aggregates</option>
                    <option value="Masonry">AAC Blocks & Bricks</option>
                    <option value="Electrical">Electricals & Cabling</option>
                    <option value="Plumbing">Pipes & Sanitary</option>
                    <option value="Safety Gear">PPE & Safety Gear</option>
                  </select>
                </div>
                <div>
                  <label className="text-slate-400 font-bold block mb-1">Unit of Measure</label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. Bags, Tonnes, Cu.m"
                    value={form.unit}
                    onChange={e => setForm({ ...form, unit: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="text-slate-400 font-bold block mb-1">Initial Stock</label>
                  <input
                    type="number"
                    required
                    value={form.current_stock}
                    onChange={e => setForm({ ...form, current_stock: Number(e.target.value) })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                  />
                </div>
                <div>
                  <label className="text-slate-400 font-bold block mb-1">Min Threshold</label>
                  <input
                    type="number"
                    required
                    value={form.min_stock_level}
                    onChange={e => setForm({ ...form, min_stock_level: Number(e.target.value) })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                  />
                </div>
                <div>
                  <label className="text-slate-400 font-bold block mb-1">Rate (₹/Unit)</label>
                  <input
                    type="number"
                    required
                    value={form.purchase_rate}
                    onChange={e => setForm({ ...form, purchase_rate: Number(e.target.value) })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                  />
                </div>
              </div>

              <div>
                <label className="text-slate-400 font-bold block mb-1">Storage Yard Location</label>
                <input
                  type="text"
                  placeholder="e.g. Warehouse Bay A, Yard 2"
                  value={form.storage_location}
                  onChange={e => setForm({ ...form, storage_location: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                />
              </div>

              <div className="flex items-center justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="px-4 py-2 rounded-xl text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 shadow-lg shadow-amber-500/20"
                >
                  Save Material
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Record Transaction Modal */}
      {showTxModal && selectedMat && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 animate-in fade-in">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <ShoppingBag className="h-4 w-4 text-amber-400" />
              Log Material Inward / Outward: {selectedMat.name}
            </h3>
            <form onSubmit={handleRecordTx} className="space-y-3">
              <div>
                <label className="text-slate-400 font-bold block mb-1">Transaction Type</label>
                <select
                  value={txForm.type}
                  onChange={e => setTxForm({ ...txForm, type: e.target.value as any })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                >
                  <option value="purchase">Inward Purchase (+ Stock In)</option>
                  <option value="consumption">Site Consumption (- Stock Out)</option>
                  <option value="adjustment">Stock Reconciliation / Adjustment</option>
                </select>
              </div>

              <div>
                <label className="text-slate-400 font-bold block mb-1">Quantity ({selectedMat.unit}) *</label>
                <input
                  type="number"
                  required
                  value={txForm.quantity}
                  onChange={e => setTxForm({ ...txForm, quantity: Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white font-mono focus:outline-none focus:border-amber-500"
                />
              </div>

              <div>
                <label className="text-slate-400 font-bold block mb-1">Notes / Invoice Ref / Location</label>
                <textarea
                  rows={2}
                  placeholder="e.g. Delivered by Titan Cement, poured Level 4 shear walls..."
                  value={txForm.notes}
                  onChange={e => setTxForm({ ...txForm, notes: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                />
              </div>

              <div className="flex items-center justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowTxModal(false)}
                  className="px-4 py-2 rounded-xl text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 shadow-lg shadow-amber-500/20"
                >
                  Submit Record
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

    </div>
  );
};
