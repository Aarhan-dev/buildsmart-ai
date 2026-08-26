import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Material } from '../types';
import { Layers, Plus, ShoppingBag, ArrowDownRight, ArrowUpRight, Trash2 } from 'lucide-react';
import { formatINR } from '../utils/formatters';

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
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Layers className="h-5 w-5 text-amber-400" />
            Material Inventory & Storage Stock
          </h2>
          <p className="text-xs text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Record inward supplies, consumption, and minimum thresholds
          </p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
        >
          <Plus className="h-4 w-4" /> Add Material
        </button>
      </div>

      {materials.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <Layers className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No materials added yet</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">Add your raw construction materials (Cement, Rebar Steel, Aggregates, Sand) to track balances.</p>
          </div>
          <button onClick={() => setShowAddModal(true)} className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs">+ Add First Material</button>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 text-xs">
          {materials.map(mat => {
            const isLow = mat.current_stock < mat.min_stock_level;
            return (
              <div key={mat.id} className={`rounded-2xl border p-4 space-y-3 flex flex-col justify-between ${isLow ? 'border-rose-500/50 bg-rose-500/5' : 'border-slate-800 bg-slate-900'}`}>
                <div className="space-y-2">
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="font-bold text-white text-base">{mat.name}</h3>
                      <span className="text-[10px] text-amber-400 uppercase font-mono">{mat.category}</span>
                    </div>
                    <button onClick={() => deleteMaterial(mat.id)} className="p-1 text-slate-500 hover:text-rose-400"><Trash2 className="h-4 w-4" /></button>
                  </div>

                  <div className="grid grid-cols-2 gap-2 p-2.5 rounded-xl bg-slate-950 border border-slate-800">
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
                    <div className="p-2 rounded-lg bg-rose-500/10 border border-rose-500/20 text-[10px] text-rose-400 font-semibold">
                      ⚠️ Low Stock Alert: Below minimum safety buffer!
                    </div>
                  )}
                </div>

                <div className="pt-2 border-t border-slate-800 flex items-center justify-between">
                  <span className="text-slate-400 font-mono text-[11px]">Rate: {formatINR(mat.purchase_rate)}/{mat.unit}</span>
                  <button
                    onClick={() => { setSelectedMat(mat); setShowTxModal(true); }}
                    className="px-3 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-amber-400 font-bold text-[11px]"
                  >
                    Log Usage / Supply
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Add Material Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white">Add Raw Material</h3>
            <form onSubmit={handleCreateMaterial} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Material Name *</label>
                <input required placeholder="e.g. OPC 53 Grade Cement" value={form.name} onChange={e => setForm({...form, name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Category</label>
                  <select value={form.category} onChange={e => setForm({...form, category: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    <option value="Cement">Cement</option>
                    <option value="Steel">Rebar Steel / TMT</option>
                    <option value="Aggregates">Aggregates / Sand</option>
                    <option value="Bricks">Bricks / AAC Blocks</option>
                    <option value="Electrical">Electrical</option>
                    <option value="Plumbing">Plumbing</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Unit of Measure</label>
                  <input required placeholder="Bags / Tonnes / Cu.m" value={form.unit} onChange={e => setForm({...form, unit: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Initial Stock</label>
                  <input type="number" required value={form.current_stock} onChange={e => setForm({...form, current_stock: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Min Threshold</label>
                  <input type="number" required value={form.min_stock_level} onChange={e => setForm({...form, min_stock_level: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Save Material</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Log Transaction Modal */}
      {showTxModal && selectedMat && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white">Log Material Movement</h3>
            <p className="text-slate-400">Material: <strong className="text-white">{selectedMat.name}</strong></p>
            <form onSubmit={handleRecordTx} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Action Type</label>
                <select value={txForm.type} onChange={e => setTxForm({...txForm, type: e.target.value as any})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                  <option value="consumption">🔻 Site Consumption (Subtract from stock)</option>
                  <option value="purchase">🔺 Inward Supply Received (Add to stock)</option>
                  <option value="adjustment">🔄 Stock Adjustment (Set exact stock)</option>
                </select>
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Quantity ({selectedMat.unit})</label>
                <input type="number" required value={txForm.quantity} onChange={e => setTxForm({...txForm, quantity: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 text-sm font-bold" />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowTxModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Update Stock</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
