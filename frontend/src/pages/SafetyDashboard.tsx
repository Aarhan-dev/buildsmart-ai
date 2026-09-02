import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Incident } from '../types';
import { 
  ShieldAlert, Plus, CheckCircle2, AlertTriangle, ShieldCheck, 
  Video, Eye, Filter, Calendar, MapPin, UserCheck, AlertOctagon
} from 'lucide-react';
import { formatDate } from '../utils/formatters';

export const SafetyDashboard: React.FC = () => {
  const { selectedProject, incidents, cameras, addIncident, updateIncidentStatus } = useBuilderData();
  const [showModal, setShowModal] = useState(false);
  const [statusFilter, setStatusFilter] = useState<'all' | 'new' | 'acknowledged' | 'resolved'>('all');

  const [form, setForm] = useState({
    type: 'Missing Helmet',
    severity: 'high' as any,
    location: 'Tower A - 6th Floor Slab',
    description: '',
    assigned_person: 'Lead Safety Supervisor'
  });

  if (!selectedProject) {
    return (
      <div className="p-12 text-center text-slate-400 space-y-3 max-w-md mx-auto">
        <ShieldAlert className="h-12 w-12 mx-auto text-slate-600" />
        <h3 className="font-bold text-white text-base">No Project Selected</h3>
        <p className="text-xs">Please select or create an active project to inspect safety logs and incident metrics.</p>
      </div>
    );
  }

  const projectIncidents = incidents.filter(i => i.project_id === selectedProject.id);
  const filteredIncidents = statusFilter === 'all' 
    ? projectIncidents 
    : projectIncidents.filter(i => i.status === statusFilter);

  const openIncidents = projectIncidents.filter(i => i.status !== 'resolved');
  const criticalCount = projectIncidents.filter(i => i.severity === 'critical').length;
  const highCount = projectIncidents.filter(i => i.severity === 'high').length;
  const resolvedCount = projectIncidents.filter(i => i.status === 'resolved').length;

  const safetyScore = Math.max(50, 100 - (openIncidents.length * 4) - (criticalCount * 8));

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
    setForm({
      type: 'Missing Helmet',
      severity: 'high',
      location: 'Tower A - 6th Floor Slab',
      description: '',
      assigned_person: 'Lead Safety Supervisor'
    });
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs">
      
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <ShieldAlert className="h-5 w-5 text-rose-400" />
            Safety Incidents & AI PPE Compliance
          </h2>
          <p className="text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Real-time AI detection incidents, hazard zone tracking, and safety resolution ledger
          </p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="px-4 py-2 rounded-xl bg-rose-500 text-white font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-rose-500/20 transition"
        >
          <Plus className="h-4 w-4" /> Report Safety Incident
        </button>
      </div>

      {/* Safety Score & Metrics Bar */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
          <div className="text-[11px] text-slate-400 font-bold uppercase tracking-wider">Site Safety Score</div>
          <div className={`text-2xl font-black ${safetyScore >= 85 ? 'text-emerald-400' : safetyScore >= 70 ? 'text-amber-400' : 'text-rose-400'}`}>
            {safetyScore}/100
          </div>
          <div className="text-[10px] text-slate-500">
            {openIncidents.length === 0 ? 'Optimal site safety' : `${openIncidents.length} active violations`}
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
          <div className="text-[11px] text-slate-400 font-bold uppercase tracking-wider">Open Violations</div>
          <div className="text-2xl font-black text-rose-400 font-mono">
            {openIncidents.length}
          </div>
          <div className="text-[10px] text-rose-400/80">
            {criticalCount} Critical • {highCount} High Priority
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
          <div className="text-[11px] text-slate-400 font-bold uppercase tracking-wider">Resolved Incidents</div>
          <div className="text-2xl font-black text-emerald-400 font-mono">
            {resolvedCount}
          </div>
          <div className="text-[10px] text-slate-500">
            {projectIncidents.length} total logged
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
          <div className="text-[11px] text-slate-400 font-bold uppercase tracking-wider">Active AI Cameras</div>
          <div className="text-2xl font-black text-amber-400 font-mono">
            {cameras.filter(c => c.project_id === selectedProject.id).length}
          </div>
          <div className="text-[10px] text-slate-500">Automated PPE vision active</div>
        </div>
      </div>

      {/* Filter Tabs */}
      <div className="flex items-center gap-2">
        {[
          { id: 'all', label: `All Incidents (${projectIncidents.length})` },
          { id: 'new', label: `Open / New (${projectIncidents.filter(i => i.status === 'new').length})` },
          { id: 'acknowledged', label: `In Review (${projectIncidents.filter(i => i.status === 'acknowledged').length})` },
          { id: 'resolved', label: `Resolved (${resolvedCount})` },
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setStatusFilter(tab.id as any)}
            className={`px-3 py-1.5 rounded-xl font-bold transition text-xs ${
              statusFilter === tab.id
                ? 'bg-amber-500 text-slate-950 shadow-md shadow-amber-500/20'
                : 'bg-slate-900 border border-slate-800 text-slate-400 hover:text-white'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Incident List */}
      {filteredIncidents.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <ShieldCheck className="h-12 w-12 mx-auto text-emerald-400" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No incidents in this view</h3>
            <p className="text-slate-400 max-w-sm mx-auto text-xs">All site safety protocols are currently verified or resolved.</p>
          </div>
        </div>
      ) : (
        <div className="space-y-3">
          {filteredIncidents.map(inc => (
            <div 
              key={inc.id} 
              className={`p-4 rounded-2xl border bg-slate-900 flex flex-col sm:flex-row sm:items-center justify-between gap-4 transition ${
                inc.status === 'resolved' ? 'border-slate-800/80 opacity-75' : inc.severity === 'critical' ? 'border-rose-500/40 bg-rose-950/10' : 'border-slate-800'
              }`}
            >
              <div className="space-y-1.5 min-w-0">
                <div className="flex items-center gap-2">
                  <span className="font-bold text-white text-sm">{inc.type}</span>
                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                    inc.severity === 'critical' ? 'bg-rose-500 text-white' :
                    inc.severity === 'high' ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30' :
                    'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                  }`}>
                    {inc.severity}
                  </span>
                  <span className="text-[10px] font-mono text-slate-500">{inc.incident_code}</span>
                </div>
                
                <p className="text-slate-300 text-xs">{inc.description}</p>
                
                <div className="text-[11px] text-slate-400 flex items-center gap-3">
                  <span className="flex items-center gap-1"><MapPin className="h-3 w-3 text-slate-500" /> {inc.location}</span>
                  <span>•</span>
                  <span className="flex items-center gap-1"><Calendar className="h-3 w-3 text-slate-500" /> {formatDate(inc.timestamp)}</span>
                  <span>•</span>
                  <span>Assigned: <strong className="text-slate-200">{inc.assigned_person || 'Safety Officer'}</strong></span>
                </div>
              </div>

              <div className="shrink-0 flex items-center gap-2">
                <select
                  value={inc.status}
                  onChange={(e) => updateIncidentStatus(inc.id, e.target.value as any)}
                  className={`px-3 py-1.5 rounded-xl border text-xs font-bold focus:outline-none ${
                    inc.status === 'resolved' 
                      ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400' 
                      : inc.status === 'acknowledged'
                      ? 'bg-amber-500/10 border-amber-500/30 text-amber-400'
                      : 'bg-rose-500/10 border-rose-500/30 text-rose-400'
                  }`}
                >
                  <option value="new">🔴 Open Violation</option>
                  <option value="acknowledged">🟡 In Review</option>
                  <option value="resolved">🟢 Resolved & Cleared</option>
                </select>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Manual Report Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 animate-in fade-in">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 text-rose-400" />
                Report Safety Incident
              </h3>
              <button onClick={() => setShowModal(false)} className="text-slate-500 hover:text-white">✕</button>
            </div>

            <form onSubmit={handleCreate} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-bold mb-1">Violation Type</label>
                  <select
                    value={form.type}
                    onChange={e => setForm({ ...form, type: e.target.value })}
                    className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-white focus:outline-none"
                  >
                    <option value="Missing Helmet">Missing Safety Helmet</option>
                    <option value="Missing High-Vis Vest">Missing High-Vis Vest</option>
                    <option value="Missing Safety Gloves">Missing Safety Gloves</option>
                    <option value="Missing Steel-Toe Boots">Missing Steel-Toe Boots</option>
                    <option value="Restricted Zone Breach">Restricted Hazard Zone Breach</option>
                    <option value="Slab Edge Fall Hazard">Slab Edge Fall Hazard</option>
                    <option value="Scaffolding Instability">Scaffolding Instability</option>
                  </select>
                </div>

                <div>
                  <label className="block text-slate-300 font-bold mb-1">Severity</label>
                  <select
                    value={form.severity}
                    onChange={e => setForm({ ...form, severity: e.target.value as any })}
                    className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-white focus:outline-none"
                  >
                    <option value="critical">Critical</option>
                    <option value="high">High</option>
                    <option value="medium">Medium</option>
                    <option value="low">Low</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-slate-300 font-bold mb-1">Specific Location</label>
                <input
                  value={form.location}
                  onChange={e => setForm({ ...form, location: e.target.value })}
                  placeholder="e.g. Tower B - 8th Floor Slab Edge"
                  className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-white focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-slate-300 font-bold mb-1">Incident Description *</label>
                <textarea
                  required
                  rows={3}
                  value={form.description}
                  onChange={e => setForm({ ...form, description: e.target.value })}
                  placeholder="Provide details regarding the observed safety violation..."
                  className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-white focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-slate-300 font-bold mb-1">Assigned Safety Officer</label>
                <input
                  value={form.assigned_person}
                  onChange={e => setForm({ ...form, assigned_person: e.target.value })}
                  className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-white focus:outline-none"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 rounded-xl text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2.5 rounded-xl bg-rose-500 text-white font-bold hover:brightness-110 shadow-lg shadow-rose-500/20"
                >
                  Log Incident
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

    </div>
  );
};
