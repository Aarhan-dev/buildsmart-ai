import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Building2, Save, Plus, Trash2, ShieldCheck, User } from 'lucide-react';

export const CompanyProfileSettingsPage: React.FC = () => {
  const { company, saveCompanyProfile, budgetCategories, addBudgetCategory, removeBudgetCategory, customProjectFields, customUnitFields, customCustomerFields, addCustomField } = useBuilderData();
  const [form, setForm] = useState(company || {
    name: '',
    company_type: 'Private Limited',
    owner_name: '',
    phone: '',
    email: '',
    office_address: '',
    city: '',
    state: 'Maharashtra',
    gstin: '',
    website: '',
    created_at: new Date().toISOString()
  });

  const [newCat, setNewCat] = useState('');
  const [newCustomField, setNewCustomField] = useState('');
  const [customTarget, setCustomTarget] = useState<'project' | 'unit' | 'customer'>('unit');
  const [savedMsg, setSavedMsg] = useState(false);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    saveCompanyProfile(form);
    setSavedMsg(true);
    setTimeout(() => setSavedMsg(false), 3000);
  };

  const handleAddCat = (e: React.FormEvent) => {
    e.preventDefault();
    if (newCat.trim()) {
      addBudgetCategory(newCat.trim());
      setNewCat('');
    }
  };

  const handleAddCustomField = (e: React.FormEvent) => {
    e.preventDefault();
    if (newCustomField.trim()) {
      addCustomField(customTarget, newCustomField.trim());
      setNewCustomField('');
    }
  };

  return (
    <div className="p-6 space-y-8 max-w-5xl mx-auto text-xs">
      <div className="pb-4 border-b border-slate-800">
        <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
          <Building2 className="h-5 w-5 text-amber-400" />
          Company Profile & Organization Settings
        </h2>
        <p className="text-slate-400">Configure builder corporate details, custom budget categories, and custom fields</p>
      </div>

      {savedMsg && (
        <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 font-bold">
          ✓ Organization settings saved successfully.
        </div>
      )}

      {/* Company Form */}
      <form onSubmit={handleSave} className="rounded-3xl border border-slate-800 bg-slate-900 p-6 space-y-4 shadow-sm">
        <h3 className="text-sm font-bold text-white">Corporate Identity</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-slate-300 font-semibold mb-1">Company / Builder Name</label>
            <input required value={form.name} onChange={e => setForm({...form, name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
          </div>
          <div>
            <label className="block text-slate-300 font-semibold mb-1">Legal Entity Type</label>
            <select value={form.company_type} onChange={e => setForm({...form, company_type: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
              <option value="Private Limited">Private Limited</option>
              <option value="LLP">LLP</option>
              <option value="Partnership">Partnership</option>
              <option value="Proprietorship">Proprietorship</option>
            </select>
          </div>
          <div>
            <label className="block text-slate-300 font-semibold mb-1">Owner / MD Name</label>
            <input required value={form.owner_name} onChange={e => setForm({...form, owner_name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
          </div>
          <div>
            <label className="block text-slate-300 font-semibold mb-1">GSTIN</label>
            <input value={form.gstin || ''} onChange={e => setForm({...form, gstin: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
          </div>
          <div>
            <label className="block text-slate-300 font-semibold mb-1">Phone</label>
            <input value={form.phone} onChange={e => setForm({...form, phone: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
          </div>
          <div>
            <label className="block text-slate-300 font-semibold mb-1">Email</label>
            <input value={form.email} onChange={e => setForm({...form, email: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
          </div>
        </div>

        <div>
          <label className="block text-slate-300 font-semibold mb-1">Office Address</label>
          <input value={form.office_address} onChange={e => setForm({...form, office_address: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
        </div>

        <button
          type="submit"
          className="px-6 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 flex items-center gap-2"
        >
          <Save className="h-4 w-4" /> Save Profile Changes
        </button>
      </form>

      {/* Flexible Budget Categories */}
      <div className="rounded-3xl border border-slate-800 bg-slate-900 p-6 space-y-4">
        <div>
          <h3 className="text-sm font-bold text-white">Custom Financial Budget Categories</h3>
          <p className="text-slate-400">Define custom expenditure classifications for project accounting</p>
        </div>

        <div className="flex flex-wrap gap-2">
          {budgetCategories.map(cat => (
            <span key={cat} className="px-3 py-1.5 rounded-xl bg-slate-950 border border-slate-800 text-slate-200 flex items-center gap-2 font-mono">
              <span>{cat}</span>
              <button onClick={() => removeBudgetCategory(cat)} className="text-slate-500 hover:text-rose-400">×</button>
            </span>
          ))}
        </div>

        <form onSubmit={handleAddCat} className="flex gap-2 max-w-md pt-2">
          <input
            placeholder="e.g. Sanction & Municipal Approvals"
            value={newCat}
            onChange={e => setNewCat(e.target.value)}
            className="flex-1 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
          />
          <button type="submit" className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-amber-400 font-bold">
            + Add Category
          </button>
        </form>
      </div>

      {/* Custom Fields Generator */}
      <div className="rounded-3xl border border-slate-800 bg-slate-900 p-6 space-y-4">
        <div>
          <h3 className="text-sm font-bold text-white">Custom Entity Attributes & Fields</h3>
          <p className="text-slate-400">Attach custom parameters to Projects, Flats, or Customers</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-2">
            <span className="font-bold text-amber-400">Project Fields</span>
            <div className="space-y-1">
              {customProjectFields.map(f => (
                <div key={f} className="text-slate-300">• {f}</div>
              ))}
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-2">
            <span className="font-bold text-blue-400">Unit / Flat Fields</span>
            <div className="space-y-1">
              {customUnitFields.map(f => (
                <div key={f} className="text-slate-300">• {f}</div>
              ))}
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-2">
            <span className="font-bold text-emerald-400">Customer Fields</span>
            <div className="space-y-1">
              {customCustomerFields.map(f => (
                <div key={f} className="text-slate-300">• {f}</div>
              ))}
            </div>
          </div>
        </div>

        <form onSubmit={handleAddCustomField} className="flex gap-2 max-w-md pt-2">
          <select value={customTarget} onChange={e => setCustomTarget(e.target.value as any)} className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
            <option value="unit">Flat / Unit</option>
            <option value="project">Project</option>
            <option value="customer">Customer</option>
          </select>
          <input
            placeholder="Field name (e.g. Vaastu Score)..."
            value={newCustomField}
            onChange={e => setNewCustomField(e.target.value)}
            className="flex-1 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
          />
          <button type="submit" className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-amber-400 font-bold">
            + Add Field
          </button>
        </form>
      </div>
    </div>
  );
};
