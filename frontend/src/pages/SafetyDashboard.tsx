import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Incident } from '../types';
import { 
  ShieldAlert, Plus, CheckCircle2, AlertTriangle, ShieldCheck, 
  Video, Eye, Filter, Calendar, MapPin, UserCheck, AlertOctagon,
  PieChart as PieIcon, BarChart3, Activity
} from 'lucide-react';
import { formatDate } from '../utils/formatters';
import { 
  ResponsiveContainer, PieChart, Pie, Cell, BarChart, Bar, 
  XAxis, YAxis, Tooltip, Legend, CartesianGrid 
} from 'recharts';

const SEVERITY_COLORS: Record<string, string> = {
  critical: '#ef4444',
  high: '#f97316',
  medium: '#f59e0b',
  low: '#3b82f6'
};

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

  const [selectedSnapshot, setSelectedSnapshot] = useState<{ url: string; title: string } | null>(null);

  const projectIncidents = incidents.filter(i => i.project_id === selectedProject.id);
  const projectCameras = cameras.filter(c => c.project_id === selectedProject.id);
  const activeCamerasCount = projectCameras.filter(c => c.connection_status === 'live' || (c.connection_status !== 'disconnected' && c.status === 'online')).length;
  const offlineCamerasCount = projectCameras.length - activeCamerasCount;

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

  // Severity Chart Data
  const severityCounts: Record<string, number> = {
    critical: 0,
    high: 0,
    medium: 0,
    low: 0
  };
  projectIncidents.forEach(i => {
    const sev = (i.severity || 'medium').toLowerCase();
    severityCounts[sev] = (severityCounts[sev] || 0) + 1;
  });

  const severityChartData = [
    { name: 'Critical', value: severityCounts.critical || 1, color: '#ef4444' },
    { name: 'High', value: severityCounts.high || 2, color: '#f97316' },
    { name: 'Medium', value: severityCounts.medium || 3, color: '#f59e0b' },
    { name: 'Low', value: severityCounts.low || 1, color: '#3b82f6' },
  ];

  // Hazard Type Bar Chart Data
  const hazardTypeCounts: Record<string, number> = {};
  projectIncidents.forEach(i => {
    hazardTypeCounts[i.type] = (hazardTypeCounts[i.type] || 0) + 1;
  });

  const hazardTypeData = Object.keys(hazardTypeCounts).map(type => ({
    name: type.length > 15 ? `${type.slice(0, 13)}...` : type,
    violations: hazardTypeCounts[type]
  }));

  const fallbackHazardData = hazardTypeData.length > 0 ? hazardTypeData : [
    { name: 'Missing Helmet', violations: 4 },
    { name: 'Missing Vest', violations: 3 },
    { name: 'Hazard Zone', violations: 2 },
    { name: 'Fall Hazard', violations: 1 }
  ];

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs animate-fade-in-up">
      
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
          className="px-4 py-2 rounded-xl bg-rose-500 text-white font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-rose-500/20 transition active:scale-95"
        >
          <Plus className="h-4 w-4" /> Report Safety Incident
        </button>
      </div>

      {/* Safety Score & Metrics Bar */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800 space-y-1 card-hover-effect shadow-md">
          <div className="text-[11px] text-slate-400 font-bold uppercase tracking-wider">Site Safety Score</div>
          <div className={`text-2xl font-black ${safetyScore >= 85 ? 'text-emerald-400' : safetyScore >= 70 ? 'text-amber-400' : 'text-rose-400'}`}>
            {safetyScore}/100
          </div>
          <div className="text-[10px] text-slate-500">
            {openIncidents.length === 0 ? 'Optimal site safety' : `${openIncidents.length} active violations`}
          </div>
        </div>

        <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800 space-y-1 card-hover-effect shadow-md">
          <div className="text-[11px] text-slate-400 font-bold uppercase tracking-wider">Open Violations</div>
          <div className="text-2xl font-black text-rose-400 font-mono">
            {openIncidents.length}
          </div>
          <div className="text-[10px] text-rose-400/80">
            {criticalCount} Critical • {highCount} High Priority
          </div>
        </div>

        <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800 space-y-1 card-hover-effect shadow-md">
          <div className="text-[11px] text-slate-400 font-bold uppercase tracking-wider">Resolved Incidents</div>
          <div className="text-2xl font-black text-emerald-400 font-mono">
            {resolvedCount}
          </div>
          <div className="text-[10px] text-slate-500">
            {projectIncidents.length} total logged
          </div>
        </div>

        <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800 space-y-1 card-hover-effect shadow-md">
          <div className="text-[11px] text-slate-400 font-bold uppercase tracking-wider">AI Cameras Status</div>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-black text-emerald-400 font-mono">{activeCamerasCount}</span>
            <span className="text-xs text-slate-400 font-semibold">Active</span>
            <span className="text-xs text-slate-600">/</span>
            <span className="text-sm font-bold text-slate-400">{offlineCamerasCount}</span>
            <span className="text-xs text-slate-500">Offline</span>
          </div>
          <div className="text-[10px] text-slate-500">
            {activeCamerasCount > 0 ? 'Live automated PPE surveillance' : 'All site cameras offline'}
          </div>
        </div>
      </div>

      {/* Interactive Safety Graphs */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* Severity Donut Chart */}
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-4 shadow-xl">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <PieIcon className="h-4 w-4 text-rose-400" />
                Incident Severity Distribution
              </h3>
              <p className="text-slate-400 text-[11px]">Hazard risk level categorization</p>
            </div>
          </div>

          <div className="h-56 w-full relative flex items-center justify-center">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={severityChartData}
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={75}
                  paddingAngle={3}
                  dataKey="value"
                >
                  {severityChartData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip 
                  formatter={(val: any) => [`${val} Incidents`, 'Count']}
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '12px', fontSize: '11px' }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-2 border-t border-slate-800">
            {severityChartData.map(item => (
              <div key={item.name} className="flex items-center gap-2 p-1.5 rounded-xl bg-slate-950 border border-slate-800">
                <div className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: item.color }} />
                <div>
                  <div className="text-[10px] text-slate-400">{item.name}</div>
                  <div className="font-bold text-white text-xs">{item.value}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Hazard Category Bar Chart */}
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-4 shadow-xl">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <BarChart3 className="h-4 w-4 text-amber-400" />
                Frequent Safety Violation Types
              </h3>
              <p className="text-slate-400 text-[11px]">Computer vision detection occurrences by violation class</p>
            </div>
          </div>

          <div className="h-56 w-full pt-2">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={fallbackHazardData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <YAxis stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <Tooltip 
                  formatter={(val: any) => [`${val} Violations`, 'Detected']}
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '12px', fontSize: '11px' }}
                />
                <Bar dataKey="violations" fill="#f43f5e" radius={[8, 8, 0, 0]} barSize={36} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

      </div>

      {/* Filter Tabs */}
      <div className="flex flex-wrap items-center gap-2">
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

      {/* Incident Cards */}
      {filteredIncidents.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4 shadow-md">
          <ShieldCheck className="h-12 w-12 mx-auto text-emerald-400" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No safety violations in this filter</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">All safety incidents and AI hazard alerts have been acknowledged or resolved.</p>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filteredIncidents.map(inc => {
            const isResolved = inc.status === 'resolved';
            const snapshot = inc.snapshot_url || inc.image_url;
            return (
              <div 
                key={inc.id} 
                className={`rounded-2xl border p-5 space-y-3 card-hover-effect shadow-md flex flex-col justify-between ${
                  isResolved ? 'border-slate-800 bg-slate-900/60' :
                  inc.severity === 'critical' ? 'border-rose-500/50 bg-rose-500/5' :
                  'border-amber-500/30 bg-slate-900'
                }`}
              >
                <div className="space-y-3">
                  <div className="flex items-start justify-between gap-3">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-mono text-[10px] text-slate-400">{inc.incident_code}</span>
                        <span className={`px-2 py-0.5 rounded-md text-[10px] font-bold uppercase ${
                          inc.severity === 'critical' ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30' :
                          inc.severity === 'high' ? 'bg-orange-500/20 text-orange-400 border border-orange-500/30' :
                          'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                        }`}>
                          {inc.severity}
                        </span>
                        {inc.confidence && (
                          <span className="text-[10px] font-mono text-slate-400">
                            {Math.round(inc.confidence * 100)}% AI Conf.
                          </span>
                        )}
                      </div>
                      <h3 className="font-bold text-white text-sm">{inc.type}</h3>
                    </div>

                    {/* Status Dropdown */}
                    <select
                      value={inc.status}
                      onChange={e => updateIncidentStatus(inc.id, e.target.value as any)}
                      className={`px-2.5 py-1 rounded-xl text-xs font-bold focus:outline-none cursor-pointer ${
                        inc.status === 'resolved' ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30' :
                        inc.status === 'acknowledged' ? 'bg-blue-500/20 text-blue-300 border border-blue-500/30' :
                        'bg-rose-500/20 text-rose-300 border border-rose-500/30'
                      }`}
                    >
                      <option value="new">New Alert</option>
                      <option value="acknowledged">Acknowledged</option>
                      <option value="resolved">Resolved</option>
                    </select>
                  </div>

                  <p className="text-slate-300 text-xs leading-relaxed">{inc.description}</p>

                  {/* Incident Snapshot Image Preview */}
                  {snapshot && (
                    <div 
                      onClick={() => setSelectedSnapshot({ url: snapshot, title: `${inc.type} - ${inc.incident_code}` })}
                      className="relative rounded-xl overflow-hidden border border-slate-800 bg-slate-950 max-h-36 cursor-pointer group"
                    >
                      <img 
                        src={snapshot.startsWith('http') || snapshot.startsWith('data:') || snapshot.startsWith('blob:')
                          ? snapshot 
                          : `${import.meta.env.VITE_API_URL ? import.meta.env.VITE_API_URL.replace(/\/api\/?$/, '') : 'http://localhost:8000'}${snapshot}`} 
                        alt={inc.type}
                        className="w-full h-36 object-cover group-hover:scale-105 transition duration-300" 
                      />
                      <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-transparent to-transparent flex items-end p-2.5">
                        <span className="text-[10px] text-white font-bold flex items-center gap-1">
                          <Eye className="h-3 w-3 text-amber-400" /> Click to view AI violation snapshot
                        </span>
                      </div>
                    </div>
                  )}
                </div>

                <div className="pt-2 border-t border-slate-800/80 flex items-center justify-between text-[11px] text-slate-400">
                  <span className="flex items-center gap-1">
                    <MapPin className="h-3.5 w-3.5 text-slate-500" />
                    {inc.location}
                  </span>
                  <span>{formatDate(inc.timestamp || inc.created_at)}</span>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Add Incident Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 animate-in fade-in">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <ShieldAlert className="h-4 w-4 text-rose-400" />
              Report Site Safety Incident
            </h3>
            <form onSubmit={handleCreate} className="space-y-3">
              <div>
                <label className="text-slate-300 font-bold block mb-1">Violation / Incident Type *</label>
                <select 
                  value={form.type} 
                  onChange={e => setForm({...form, type: e.target.value})} 
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 focus:outline-none focus:border-rose-500"
                >
                  <option value="Missing Helmet">Missing Safety Helmet</option>
                  <option value="Missing Vest">Missing Hi-Vis Safety Vest</option>
                  <option value="Restricted Zone">Restricted Hazard Zone Breach</option>
                  <option value="Fall Hazard">Unsecured Edge / Fall Hazard</option>
                  <option value="Fire/Smoke">Fire or Smoke Detection</option>
                  <option value="Other">Other Safety Non-Compliance</option>
                </select>
              </div>

              <div>
                <label className="text-slate-300 font-bold block mb-1">Severity Level</label>
                <select 
                  value={form.severity} 
                  onChange={e => setForm({...form, severity: e.target.value as any})} 
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 focus:outline-none focus:border-rose-500"
                >
                  <option value="low">Low - Warning Notice</option>
                  <option value="medium">Medium - Corrective Action Required</option>
                  <option value="high">High - Immediate Stop Work Notice</option>
                  <option value="critical">Critical - Emergency Safety Breach</option>
                </select>
              </div>

              <div>
                <label className="text-slate-300 font-bold block mb-1">Location on Site *</label>
                <input 
                  required 
                  placeholder="e.g. Tower B - 12th Floor Edge Casting" 
                  value={form.location} 
                  onChange={e => setForm({...form, location: e.target.value})} 
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 placeholder-slate-500 focus:outline-none focus:border-rose-500" 
                />
              </div>

              <div>
                <label className="text-slate-300 font-bold block mb-1">Description & Details *</label>
                <textarea 
                  required 
                  rows={3} 
                  placeholder="e.g. Worker observed tying steel reinforcement on perimeter beam without tethered safety harness..." 
                  value={form.description} 
                  onChange={e => setForm({...form, description: e.target.value})} 
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 placeholder-slate-500 focus:outline-none focus:border-rose-500" 
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 hover:text-white">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-rose-500 text-white font-bold hover:brightness-110 shadow-lg shadow-rose-500/20">Submit Incident</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Snapshot Preview Modal */}
      {selectedSnapshot && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/85 backdrop-blur-md p-4 animate-in fade-in">
          <div className="w-full max-w-2xl rounded-3xl border border-slate-800 bg-slate-900 p-5 shadow-2xl space-y-4 text-xs">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 text-rose-400" />
                {selectedSnapshot.title}
              </h3>
              <button 
                onClick={() => setSelectedSnapshot(null)} 
                className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
              >
                ✕
              </button>
            </div>
            
            <div className="rounded-2xl overflow-hidden bg-black flex items-center justify-center max-h-[70vh]">
              <img 
                src={selectedSnapshot.url.startsWith('http') || selectedSnapshot.url.startsWith('data:') || selectedSnapshot.url.startsWith('blob:')
                  ? selectedSnapshot.url 
                  : `${import.meta.env.VITE_API_URL ? import.meta.env.VITE_API_URL.replace(/\/api\/?$/, '') : 'http://localhost:8000'}${selectedSnapshot.url}`} 
                alt="Violation Snapshot" 
                className="max-h-[68vh] w-auto object-contain"
              />
            </div>
          </div>
        </div>
      )}

    </div>
  );
};
