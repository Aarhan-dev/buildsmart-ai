import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Incident } from '../types';
import { ShieldAlert, Plus, CheckCircle2, AlertTriangle } from 'lucide-react';
import { formatDate } from '../utils/formatters';

export const SafetyDashboard: React.FC = () => {
  const { selectedProject, incidents, addIncident, updateIncidentStatus } = useBuilderData();
  const [showModal, setShowModal] = useState(false);

  const [form, setForm] = useState({
    type: 'Missing Helmet',
    severity: 'high' as any,
    location: '6th Floor Slab Deck',
    description: '',
    assigned_person: 'Safety Supervisor'
  });

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.description.trim()) return;
    addIncident({
      incident_code: `INC-${Date.now().toString().slice(-4)}`,
      project_id: selectedProject.id,
      type: form.type,
      severity: form.severity,
      timestamp: new Date().toISOString(),
      location: form.location,
      description: form.description.trim(),
      assigned_person: form.assigned_person,
      status: 'new'
    });
    setShowModal(false);
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <ShieldAlert className="h-5 w-5 text-rose-400" />
            Safety Incidents & PPE Violations
          </h2>
          <p className="text-xs text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Log and resolve construction hazard incidents
          </p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="px-4 py-2 rounded-xl bg-rose-500 text-white font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-rose-500/20"
        >
          <Plus className="h-4 w-4" /> Report Safety Incident
        </button>
      </div>

      {incidents.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <ShieldAlert className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No safety incidents recorded</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">Safety incidents will appear here when reported manually or detected by site AI camera models.</p>
          </div>
          <button onClick={() => setShowModal(true)} className="px-4 py-2 rounded-xl bg-rose-500 text-white font-bold text-xs">+ Report Incident</button>
        </div>
      ) : (
        <div className="space-y-3 text-xs">
          {incidents.map(inc => (
            <div key={inc.id} className="p-4 rounded-2xl border border-slate-800 bg-slate-900 flex items-center justify-between">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="font-bold text-white text-sm">{inc.type}</span>
                  <span className="px-2 py-0.5 rounded bg-rose-500/20 text-rose-400 font-bold uppercase text-[10px]">{inc.severity}</span>
                </div>
                <p className="text-slate-300">{inc.description}</p>
                <div className="text-[10px] text-slate-500">{inc.location} • {formatDate(inc.timestamp)}</div>
              </div>
              <div>
                <select
                  value={inc.status}
                  onChange={(e) => updateIncidentStatus(inc.id, e.target.value as any)}
                  className="px-3 py-1.5 rounded-xl bg-slate-950 border border-slate-700 text-slate-200 text-xs font-bold"
                >
                  <option value="new">🔴 Open / New</option>
                  <option value="acknowledged">🟡 Acknowledged</option>
                  <option value="resolved">🟢 Resolved</option>
                </select>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Add Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white">Report Safety Incident</h3>
            <form onSubmit={handleCreate} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Violation Type</label>
                <select value={form.type} onChange={e => setForm({...form, type: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                  <option value="Missing Helmet">Missing Helmet / Hard Hat</option>
                  <option value="Missing Vest">Missing High-Vis Vest</option>
                  <option value="Restricted Zone">Restricted Hazard Zone Intrusion</option>
                  <option value="Fall Hazard">Slab Edge Fall Hazard</option>
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Severity</label>
                  <select value={form.severity} onChange={e => setForm({...form, severity: e.target.value as any})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                    <option value="critical">Critical</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Location</label>
                  <input required value={form.location} onChange={e => setForm({...form, location: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Description *</label>
                <textarea rows={2} required placeholder="e.g. Worker spotted tying rebar without safety helmet on floor 4" value={form.description} onChange={e => setForm({...form, description: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-rose-500 text-white font-bold hover:brightness-110">Log Incident</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
