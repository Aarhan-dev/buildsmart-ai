import React from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { formatINR, formatDate } from '../utils/formatters';
import { ArrowLeft, Building2, Calendar, DollarSign, Users, Layers, ShieldAlert, Sparkles, Plus, FileText, CheckCircle2 } from 'lucide-react';

interface ProjectDetailProps {
  projectId: string;
  onBack: () => void;
}

export const ProjectDetail: React.FC<ProjectDetailProps> = ({ projectId, onBack }) => {
  const { projects, towers, units, metrics } = useBuilderData();
  const project = projects.find(p => p.id === projectId);

  if (!project) {
    return <div className="p-8 text-center text-slate-400">Project not found.</div>;
  }

  const projTowers = towers.filter(t => t.project_id === project.id);
  const projUnits = units.filter(u => u.project_id === project.id);

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs">
      <button onClick={onBack} className="flex items-center gap-1.5 text-slate-400 hover:text-white">
        <ArrowLeft className="h-4 w-4" /> Back to Projects
      </button>

      <div className="rounded-3xl border border-slate-800 bg-slate-900 p-6 space-y-4">
        <div className="flex items-start justify-between">
          <div>
            <span className="px-2 py-0.5 rounded bg-amber-500/10 text-amber-400 font-mono text-[10px] font-bold">{project.project_code}</span>
            <h1 className="text-2xl font-black text-white mt-1">{project.name}</h1>
            <p className="text-slate-400">{project.location} • RERA: {project.rera_number || 'N/A'}</p>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 p-4 rounded-2xl bg-slate-950 border border-slate-800">
          <div>
            <span className="text-slate-500">Towers:</span>
            <div className="font-bold text-white text-base">{projTowers.length}</div>
          </div>
          <div>
            <span className="text-slate-500">Total Flats:</span>
            <div className="font-bold text-white text-base">{projUnits.length}</div>
          </div>
          <div>
            <span className="text-slate-500">Capital Budget:</span>
            <div className="font-bold text-emerald-400 text-base">{formatINR(project.budget)}</div>
          </div>
          <div>
            <span className="text-slate-500">Target Date:</span>
            <div className="font-bold text-slate-200 text-base">{formatDate(project.expected_end_date)}</div>
          </div>
        </div>
      </div>
    </div>
  );
};
