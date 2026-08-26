import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { DailyReport } from '../types';
import { Calendar, Plus, FileText, CheckCircle2 } from 'lucide-react';
import { formatDate } from '../utils/formatters';

export const DailyReports: React.FC = () => {
  const { selectedProject, dailyReports, addDailyReport } = useBuilderData();
  const [showModal, setShowModal] = useState(false);

  const [form, setForm] = useState({
    date: new Date().toISOString().split('T')[0],
    weather: 'Clear / Sunny 32°C',
    workers_count: 25,
    work_completed: '',
    materials_used: '',
    equipment_used: '',
    problems: '',
    safety_incidents: 'No safety violations observed.',
    notes: ''
  });

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.work_completed.trim()) return;
    addDailyReport({
      project_id: selectedProject.id,
      date: form.date,
      weather: form.weather,
      workers_count: Number(form.workers_count),
      work_completed: form.work_completed.trim(),
      materials_used: form.materials_used,
      equipment_used: form.equipment_used,
      problems: form.problems,
      safety_incidents: form.safety_incidents,
      notes: form.notes
    });
    setShowModal(false);
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Calendar className="h-5 w-5 text-purple-400" />
            Daily Site Reports & Engineering Logs
          </h2>
          <p className="text-xs text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Record daily progress, weather, manpower, and material usage
          </p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
        >
          <Plus className="h-4 w-4" /> Create Daily Report
        </button>
      </div>

      {dailyReports.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <Calendar className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No daily reports filed yet</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">Submit your first site engineering report with weather, active labour headcount, and activities completed.</p>
          </div>
          <button onClick={() => setShowModal(true)} className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs">+ Create Daily Report</button>
        </div>
      ) : (
        <div className="space-y-4 text-xs">
          {dailyReports.map(rep => (
            <div key={rep.id} className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-3">
              <div className="flex items-center justify-between border-b border-slate-800 pb-2">
                <div className="flex items-center gap-2">
                  <span className="font-bold text-white text-sm">Site Log – {formatDate(rep.date)}</span>
                  <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono text-[10px]">{rep.weather}</span>
                </div>
                <span className="text-emerald-400 font-bold">{rep.workers_count} Workers on Site</span>
              </div>
              <div className="space-y-2">
                <div>
                  <span className="text-slate-500 font-semibold">Work Completed:</span>
                  <p className="text-slate-200 mt-0.5">{rep.work_completed}</p>
                </div>
                {rep.materials_used && (
                  <div>
                    <span className="text-slate-500 font-semibold">Materials Used:</span>
                    <p className="text-slate-400 mt-0.5">{rep.materials_used}</p>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Add Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 overflow-y-auto">
          <div className="w-full max-w-lg rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs my-8">
            <h3 className="text-base font-bold text-white">Submit Daily Site Engineering Log</h3>
            <form onSubmit={handleCreate} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Date</label>
                  <input type="date" required value={form.date} onChange={e => setForm({...form, date: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Active Workers</label>
                  <input type="number" required value={form.workers_count} onChange={e => setForm({...form, workers_count: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Weather Conditions</label>
                <input value={form.weather} onChange={e => setForm({...form, weather: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Work Activities Completed *</label>
                <textarea rows={3} required placeholder="e.g. Completed concrete pour for 4th floor columns. Shuttering started for beam bottom..." value={form.work_completed} onChange={e => setForm({...form, work_completed: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Submit Site Log</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
