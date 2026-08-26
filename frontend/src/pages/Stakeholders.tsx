import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Contractor, Vendor } from '../types';
import { Users, Plus, HardHat, Building, Trash2 } from 'lucide-react';
import { formatINR } from '../utils/formatters';

export const Stakeholders: React.FC = () => {
  const { selectedProject, contractors, addContractor, deleteContractor, vendors, addVendor, deleteVendor } = useBuilderData();
  const [activeTab, setActiveTab] = useState<'contractors' | 'vendors'>('contractors');
  const [showAddContractor, setShowAddContractor] = useState(false);
  const [showAddVendor, setShowAddVendor] = useState(false);

  const [cntForm, setCntForm] = useState({
    name: '',
    company: '',
    phone: '',
    email: '',
    gstin: '',
    category: 'Civil & RCC Structural',
    contract_value: 5000000
  });

  const [vndForm, setVndForm] = useState({
    name: '',
    company: '',
    phone: '',
    email: '',
    gstin: '',
    category: 'Ready-Mix Concrete & Cement'
  });

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  const handleAddContractor = (e: React.FormEvent) => {
    e.preventDefault();
    if (!cntForm.name.trim()) return;
    addContractor({
      name: cntForm.name.trim(),
      company: cntForm.company.trim() || cntForm.name.trim(),
      phone: cntForm.phone,
      email: cntForm.email,
      gstin: cntForm.gstin,
      category: cntForm.category,
      contract_value: Number(cntForm.contract_value),
      assigned_project_id: selectedProject.id,
      amount_paid: 0
    });
    setShowAddContractor(false);
  };

  const handleAddVendor = (e: React.FormEvent) => {
    e.preventDefault();
    if (!vndForm.name.trim()) return;
    addVendor({
      name: vndForm.name.trim(),
      company: vndForm.company.trim() || vndForm.name.trim(),
      phone: vndForm.phone,
      email: vndForm.email,
      gstin: vndForm.gstin,
      category: vndForm.category
    });
    setShowAddVendor(false);
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Users className="h-5 w-5 text-amber-400" />
            Contractors & Material Vendors
          </h2>
          <p className="text-xs text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Trade contract agreements and supplier accounts
          </p>
        </div>

        <div className="flex items-center gap-2">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-1 flex">
            <button 
              onClick={() => setActiveTab('contractors')}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold transition ${activeTab === 'contractors' ? 'bg-amber-500 text-slate-950' : 'text-slate-400'}`}
            >
              Contractors ({contractors.length})
            </button>
            <button 
              onClick={() => setActiveTab('vendors')}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold transition ${activeTab === 'vendors' ? 'bg-amber-500 text-slate-950' : 'text-slate-400'}`}
            >
              Vendors ({vendors.length})
            </button>
          </div>

          <button
            onClick={() => activeTab === 'contractors' ? setShowAddContractor(true) : setShowAddVendor(true)}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
          >
            <Plus className="h-4 w-4" /> {activeTab === 'contractors' ? 'Add Contractor' : 'Add Vendor'}
          </button>
        </div>
      </div>

      {activeTab === 'contractors' ? (
        contractors.length === 0 ? (
          <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
            <HardHat className="h-12 w-12 mx-auto text-slate-600" />
            <div className="space-y-1">
              <h3 className="text-base font-bold text-white">No contractors registered yet</h3>
              <p className="text-xs text-slate-400 max-w-sm mx-auto">Add civil, plumbing, electrical, and MEP structural contracting partners.</p>
            </div>
            <button onClick={() => setShowAddContractor(true)} className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs">+ Add Contractor</button>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 text-xs">
            {contractors.map(c => (
              <div key={c.id} className="rounded-2xl border border-slate-800 bg-slate-900 p-4 space-y-3 flex flex-col justify-between">
                <div className="space-y-2">
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="font-bold text-white text-base">{c.name}</h3>
                      <span className="text-amber-400 font-semibold text-[11px]">{c.category}</span>
                    </div>
                    <button onClick={() => deleteContractor(c.id)} className="p-1 text-slate-500 hover:text-rose-400"><Trash2 className="h-4 w-4" /></button>
                  </div>
                  <div className="p-2.5 rounded-xl bg-slate-950 border border-slate-800 text-[11px] space-y-1">
                    <div className="flex justify-between text-slate-400">
                      <span>Contract Value:</span>
                      <strong className="text-emerald-400 font-mono">{formatINR(c.contract_value)}</strong>
                    </div>
                    <div className="flex justify-between text-slate-400">
                      <span>Phone:</span>
                      <span className="text-slate-200">{c.phone || '-'}</span>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )
      ) : (
        /* Vendors */
        vendors.length === 0 ? (
          <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
            <Building className="h-12 w-12 mx-auto text-slate-600" />
            <div className="space-y-1">
              <h3 className="text-base font-bold text-white">No vendors registered yet</h3>
              <p className="text-xs text-slate-400 max-w-sm mx-auto">Add raw material suppliers, equipment rental agencies, and transport providers.</p>
            </div>
            <button onClick={() => setShowAddVendor(true)} className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs">+ Add Vendor</button>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 text-xs">
            {vendors.map(v => (
              <div key={v.id} className="rounded-2xl border border-slate-800 bg-slate-900 p-4 space-y-3 flex flex-col justify-between">
                <div className="space-y-2">
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="font-bold text-white text-base">{v.name}</h3>
                      <span className="text-emerald-400 font-semibold text-[11px]">{v.category}</span>
                    </div>
                    <button onClick={() => deleteVendor(v.id)} className="p-1 text-slate-500 hover:text-rose-400"><Trash2 className="h-4 w-4" /></button>
                  </div>
                  <div className="p-2.5 rounded-xl bg-slate-950 border border-slate-800 text-[11px] space-y-1">
                    <div className="flex justify-between text-slate-400">
                      <span>Phone:</span>
                      <span className="text-slate-200">{v.phone || '-'}</span>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )
      )}

      {/* Add Contractor Modal */}
      {showAddContractor && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white">Add Trade Contractor</h3>
            <form onSubmit={handleAddContractor} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Contractor Firm Name *</label>
                <input required placeholder="e.g. Apex Civil Infra" value={cntForm.name} onChange={e => setCntForm({...cntForm, name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Trade Category</label>
                  <input required value={cntForm.category} onChange={e => setCntForm({...cntForm, category: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Contract Value (₹)</label>
                  <input type="number" required value={cntForm.contract_value} onChange={e => setCntForm({...cntForm, contract_value: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddContractor(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Save Contractor</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Add Vendor Modal */}
      {showAddVendor && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white">Add Raw Material Vendor</h3>
            <form onSubmit={handleAddVendor} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Vendor Name *</label>
                <input required placeholder="e.g. UltraTech Cement Agency" value={vndForm.name} onChange={e => setVndForm({...vndForm, name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Category</label>
                <input required value={vndForm.category} onChange={e => setVndForm({...vndForm, category: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddVendor(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Save Vendor</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
