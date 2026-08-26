import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Worker } from '../types';
import { Users, Plus, CheckCircle2, XCircle, Phone, HardHat, Trash2 } from 'lucide-react';
import { formatDate } from '../utils/formatters';

export const Workforce: React.FC = () => {
  const { selectedProject, workers, addWorker, toggleWorkerPresence, deleteWorker } = useBuilderData();
  const [showAddModal, setShowAddModal] = useState(false);

  const [form, setForm] = useState({
    name: '',
    worker_code: '',
    role: 'Mason',
    phone: '',
    joining_date: new Date().toISOString().split('T')[0]
  });

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  const handleCreateWorker = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.name.trim()) return;
    addWorker({
      project_id: selectedProject.id,
      worker_code: form.worker_code.trim() || `WRK-${Date.now().toString().slice(-4)}`,
      name: form.name.trim(),
      role: form.role,
      phone: form.phone,
      joining_date: form.joining_date,
      status: 'active',
      is_currently_on_site: true,
      safety_violations_count: 0
    });
    setShowAddModal(false);
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Users className="h-5 w-5 text-purple-400" />
            Workforce & Labour Roster
          </h2>
          <p className="text-xs text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Real-time attendance, trades, and on-site headcounts
          </p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
        >
          <Plus className="h-4 w-4" /> Add Worker
        </button>
      </div>

      {workers.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <Users className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No workers added yet</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">Add your site workforce to start tracking daily attendance and safety compliance.</p>
          </div>
          <button onClick={() => setShowAddModal(true)} className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs">+ Add First Worker</button>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4 text-xs">
          {workers.map(w => (
            <div key={w.id} className="rounded-2xl border border-slate-800 bg-slate-900 p-4 space-y-3 flex flex-col justify-between">
              <div className="space-y-2">
                <div className="flex items-start justify-between">
                  <div>
                    <span className="text-[10px] font-mono text-slate-400">{w.worker_code}</span>
                    <h3 className="font-bold text-white text-sm">{w.name}</h3>
                    <span className="text-amber-400 font-semibold text-[11px]">{w.role}</span>
                  </div>
                  <button onClick={() => deleteWorker(w.id)} className="p-1 text-slate-500 hover:text-rose-400"><Trash2 className="h-4 w-4" /></button>
                </div>

                <div className="p-2.5 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between text-[11px]">
                  <span className="text-slate-400">Site Status:</span>
                  <button
                    onClick={() => toggleWorkerPresence(w.id)}
                    className={`px-2 py-0.5 rounded-lg text-[10px] font-bold uppercase transition flex items-center gap-1 ${
                      w.is_currently_on_site ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30' : 'bg-slate-800 text-slate-400'
                    }`}
                  >
                    {w.is_currently_on_site ? <CheckCircle2 className="h-3 w-3" /> : <XCircle className="h-3 w-3" />}
                    <span>{w.is_currently_on_site ? 'Present on Site' : 'Off Duty'}</span>
                  </button>
                </div>
              </div>

              <div className="pt-2 border-t border-slate-800 text-[10px] text-slate-500 flex items-center justify-between">
                <span>Joined {formatDate(w.joining_date)}</span>
                <span>{w.phone || '-'}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Add Worker Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white">Add Site Worker</h3>
            <form onSubmit={handleCreateWorker} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Full Name *</label>
                <input required placeholder="e.g. Ramesh Chandra" value={form.name} onChange={e => setForm({...form, name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Trade / Role</label>
                  <select value={form.role} onChange={e => setForm({...form, role: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    <option value="Mason">Mason</option>
                    <option value="Steel Fixer">Steel Fixer</option>
                    <option value="Welder">Welder</option>
                    <option value="Electrician">Electrician</option>
                    <option value="Plumber">Plumber</option>
                    <option value="Carpenter">Carpenter / Shuttering</option>
                    <option value="Painter">Painter</option>
                    <option value="Helper">Helper / Labour</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Phone Number</label>
                  <input placeholder="+91 98765 00000" value={form.phone} onChange={e => setForm({...form, phone: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Save Worker</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
