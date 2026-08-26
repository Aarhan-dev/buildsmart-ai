import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { FolderKanban, Plus, Calendar, DollarSign, Building, Sparkles, ArrowRight, Trash2 } from 'lucide-react';
import { formatINR, formatDate } from '../utils/formatters';

interface ProjectsPageProps {
  onOpenCreateModal: () => void;
  onOpenWizard: () => void;
  onSelectProject: (tab: string) => void;
}

export const ProjectsPage: React.FC<ProjectsPageProps> = ({ onOpenCreateModal, onOpenWizard, onSelectProject }) => {
  const { projects, selectedProject, setSelectedProject, deleteProject, towers, units } = useBuilderData();

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <FolderKanban className="h-5 w-5 text-amber-400" />
            Real Estate & Construction Projects
          </h2>
          <p className="text-xs text-slate-400">
            {projects.length} Registered Project{projects.length === 1 ? '' : 's'} in Corporate Portfolio
          </p>
        </div>
        <button
          onClick={onOpenCreateModal}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
        >
          <Plus className="h-4 w-4" /> Create Project
        </button>
      </div>

      {projects.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <FolderKanban className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No projects yet</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">Create your first construction project to begin tracking towers, floors, flat inventory, and contractors.</p>
          </div>
          <button
            onClick={onOpenCreateModal}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs"
          >
            + Create First Project
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {projects.map(proj => {
            const isSelected = selectedProject?.id === proj.id;
            const projTowers = towers.filter(t => t.project_id === proj.id);
            const projUnits = units.filter(u => u.project_id === proj.id);

            return (
              <div
                key={proj.id}
                className={`rounded-3xl border p-5 space-y-4 transition flex flex-col justify-between ${
                  isSelected ? 'border-amber-500/60 bg-slate-900 ring-1 ring-amber-500/30' : 'border-slate-800 bg-slate-900/80 hover:border-slate-700'
                }`}
              >
                <div className="space-y-3">
                  <div className="flex items-start justify-between">
                    <div>
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500/10 text-amber-400 uppercase font-mono">
                        {proj.project_code}
                      </span>
                      <h3 className="text-base font-bold text-white mt-1">{proj.name}</h3>
                      <p className="text-[11px] text-slate-400">{proj.location} • {proj.project_type}</p>
                    </div>
                    <button
                      onClick={() => deleteProject(proj.id)}
                      className="p-1 text-slate-500 hover:text-rose-400"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>

                  <div className="grid grid-cols-2 gap-2 p-3 rounded-2xl bg-slate-950 border border-slate-800 text-xs">
                    <div>
                      <span className="text-slate-500">Towers / Wings:</span>
                      <div className="font-bold text-slate-200">{projTowers.length} Towers</div>
                    </div>
                    <div>
                      <span className="text-slate-500">Inventory Units:</span>
                      <div className="font-bold text-slate-200">{projUnits.length} Flats</div>
                    </div>
                    <div>
                      <span className="text-slate-500">Budget:</span>
                      <div className="font-bold text-emerald-400">{formatINR(proj.budget)}</div>
                    </div>
                    <div>
                      <span className="text-slate-500">Target Date:</span>
                      <div className="font-bold text-slate-300">{formatDate(proj.expected_end_date)}</div>
                    </div>
                  </div>
                </div>

                <div className="space-y-2 pt-2 border-t border-slate-800">
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => { setSelectedProject(proj); onSelectProject('dashboard'); }}
                      className="flex-1 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center justify-center gap-1"
                    >
                      <span>Open Dashboard</span>
                      <ArrowRight className="h-3.5 w-3.5" />
                    </button>
                    <button
                      onClick={() => { setSelectedProject(proj); onOpenWizard(); }}
                      className="px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-amber-400 font-bold text-xs"
                      title="Run 9-Step Setup Wizard"
                    >
                      Wizard
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
