import os
from pathlib import Path

def write(filepath, content):
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"Wrote {filepath}")

# 1. src/pages/Projects.tsx
write("frontend/src/pages/Projects.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { FolderKanban, Plus, Calendar, DollarSign, Building, Sparkles, ArrowRight, Trash2 } from 'lucide-react';
import { formatINR, formatDate } from '../../utils/formatters';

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
''')

# 2. src/pages/Tasks.tsx
write("frontend/src/pages/Tasks.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Task, Milestone } from '../../types';
import { HardHat, Plus, CheckCircle2, Calendar, Clock, AlertCircle, Trash2 } from 'lucide-react';
import { formatDate } from '../../utils/formatters';

export const Tasks: React.FC = () => {
  const { selectedProject, towers, contractors, tasks, addTask, updateTask, deleteTask, milestones, addMilestone, updateMilestone, deleteMilestone } = useBuilderData();
  const [activeTab, setActiveTab] = useState<'tasks' | 'milestones'>('tasks');
  const [showAddTask, setShowAddTask] = useState(false);
  const [showAddMilestone, setShowAddMilestone] = useState(false);

  const [taskForm, setTaskForm] = useState({
    name: '',
    tower_id: towers[0]?.id || '',
    assigned_person: '',
    contractor_id: '',
    start_date: new Date().toISOString().split('T')[0],
    deadline: '2026-10-31',
    priority: 'medium' as any,
    status: 'in_progress' as any,
    progress_pct: 0,
    description: ''
  });

  const [msForm, setMsForm] = useState({
    name: '',
    target_date: '2026-11-30',
    progress_pct: 0,
    status: 'pending' as any
  });

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  const handleCreateTask = (e: React.FormEvent) => {
    e.preventDefault();
    if (!taskForm.name.trim()) return;
    addTask({
      project_id: selectedProject.id,
      tower_id: taskForm.tower_id || undefined,
      name: taskForm.name.trim(),
      assigned_person: taskForm.assigned_person,
      contractor_id: taskForm.contractor_id || undefined,
      start_date: taskForm.start_date,
      deadline: taskForm.deadline,
      priority: taskForm.priority,
      status: taskForm.status,
      progress_pct: Number(taskForm.progress_pct),
      description: taskForm.description
    });
    setShowAddTask(false);
  };

  const handleCreateMilestone = (e: React.FormEvent) => {
    e.preventDefault();
    if (!msForm.name.trim()) return;
    addMilestone({
      project_id: selectedProject.id,
      name: msForm.name.trim(),
      target_date: msForm.target_date,
      progress_pct: Number(msForm.progress_pct),
      status: msForm.status,
      order_index: milestones.length + 1
    });
    setShowAddMilestone(false);
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <HardHat className="h-5 w-5 text-amber-400" />
            Construction Activities & Milestones
          </h2>
          <p className="text-xs text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Schedule execution, work packages, and contractor assignments
          </p>
        </div>

        <div className="flex items-center gap-2">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-1 flex">
            <button 
              onClick={() => setActiveTab('tasks')}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold transition ${activeTab === 'tasks' ? 'bg-amber-500 text-slate-950' : 'text-slate-400'}`}
            >
              Tasks ({tasks.length})
            </button>
            <button 
              onClick={() => setActiveTab('milestones')}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold transition ${activeTab === 'milestones' ? 'bg-amber-500 text-slate-950' : 'text-slate-400'}`}
            >
              Milestones ({milestones.length})
            </button>
          </div>

          <button
            onClick={() => activeTab === 'tasks' ? setShowAddTask(true) : setShowAddMilestone(true)}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
          >
            <Plus className="h-4 w-4" /> {activeTab === 'tasks' ? 'Add Task' : 'Add Milestone'}
          </button>
        </div>
      </div>

      {activeTab === 'tasks' ? (
        tasks.length === 0 ? (
          <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
            <HardHat className="h-12 w-12 mx-auto text-slate-600" />
            <div className="space-y-1">
              <h3 className="text-base font-bold text-white">No tasks created yet</h3>
              <p className="text-xs text-slate-400 max-w-sm mx-auto">Add civil, electrical, masonry, and finishing work packages to track site progress.</p>
            </div>
            <button onClick={() => setShowAddTask(true)} className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs">+ Add First Task</button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 text-xs">
            {tasks.map(task => (
              <div key={task.id} className="rounded-2xl border border-slate-800 bg-slate-900 p-4 space-y-3 flex flex-col justify-between">
                <div className="space-y-2">
                  <div className="flex items-start justify-between">
                    <h3 className="font-bold text-white text-sm">{task.name}</h3>
                    <button onClick={() => deleteTask(task.id)} className="p-1 text-slate-500 hover:text-rose-400"><Trash2 className="h-4 w-4" /></button>
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      value={task.status}
                      onChange={(e) => updateTask(task.id, { status: e.target.value as any })}
                      className="text-[10px] font-bold rounded-lg px-2 py-0.5 bg-slate-950 border border-slate-700 text-amber-400"
                    >
                      <option value="not_started">Not Started</option>
                      <option value="in_progress">In Progress</option>
                      <option value="completed">Completed</option>
                      <option value="delayed">Delayed</option>
                    </select>
                    <span className="text-[10px] text-slate-400 font-mono">Due: {formatDate(task.deadline)}</span>
                  </div>
                  <div>
                    <div className="flex justify-between text-[10px] text-slate-400 mb-1">
                      <span>Progress:</span>
                      <strong className="text-amber-400">{task.progress_pct}%</strong>
                    </div>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      value={task.progress_pct}
                      onChange={(e) => updateTask(task.id, { progress_pct: Number(e.target.value) })}
                      className="w-full accent-amber-500"
                    />
                  </div>
                </div>
                <div className="pt-2 border-t border-slate-800 text-[11px] text-slate-500">
                  Assigned: {task.assigned_person || 'Site Engineer'}
                </div>
              </div>
            ))}
          </div>
        )
      ) : (
        /* Milestones Tab */
        milestones.length === 0 ? (
          <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
            <Calendar className="h-12 w-12 mx-auto text-slate-600" />
            <div className="space-y-1">
              <h3 className="text-base font-bold text-white">No milestones defined yet</h3>
              <p className="text-xs text-slate-400 max-w-sm mx-auto">Create custom engineering stages (e.g. Raft Casting, 5th Floor Slab, Brickwork, Handover).</p>
            </div>
            <button onClick={() => setShowAddMilestone(true)} className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs">+ Add Milestone</button>
          </div>
        ) : (
          <div className="space-y-3 text-xs">
            {milestones.map(ms => (
              <div key={ms.id} className="p-4 rounded-2xl border border-slate-800 bg-slate-900 flex items-center justify-between">
                <div className="space-y-1">
                  <div className="font-bold text-white text-sm">{ms.name}</div>
                  <div className="text-slate-400 text-[11px]">Target Completion: {formatDate(ms.target_date)}</div>
                </div>
                <div className="flex items-center gap-4">
                  <div className="text-right">
                    <span className="font-bold text-amber-400 text-sm">{ms.progress_pct}%</span>
                    <div className="text-[10px] text-slate-500 uppercase">{ms.status}</div>
                  </div>
                  <button onClick={() => deleteMilestone(ms.id)} className="p-1.5 text-slate-500 hover:text-rose-400"><Trash2 className="h-4 w-4" /></button>
                </div>
              </div>
            ))}
          </div>
        )
      )}

      {/* Add Task Modal */}
      {showAddTask && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white">Add Construction Activity</h3>
            <form onSubmit={handleCreateTask} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Task Title *</label>
                <input required placeholder="e.g. Column Shuttering & Rebar Binding" value={taskForm.name} onChange={e => setTaskForm({...taskForm, name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Tower / Wing</label>
                  <select value={taskForm.tower_id} onChange={e => setTaskForm({...taskForm, tower_id: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    <option value="">General Project Wide</option>
                    {towers.map(t => (<option key={t.id} value={t.id}>{t.name}</option>))}
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Assigned Engineer</label>
                  <input placeholder="e.g. David Chen" value={taskForm.assigned_person} onChange={e => setTaskForm({...taskForm, assigned_person: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Start Date</label>
                  <input type="date" required value={taskForm.start_date} onChange={e => setTaskForm({...taskForm, start_date: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Deadline</label>
                  <input type="date" required value={taskForm.deadline} onChange={e => setTaskForm({...taskForm, deadline: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddTask(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Save Task</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Add Milestone Modal */}
      {showAddMilestone && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white">Add Project Milestone</h3>
            <form onSubmit={handleCreateMilestone} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Milestone Stage Name *</label>
                <input required placeholder="e.g. 5th Floor Slab Casting" value={msForm.name} onChange={e => setMsForm({...msForm, name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Target Completion Date</label>
                <input type="date" required value={msForm.target_date} onChange={e => setMsForm({...msForm, target_date: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddMilestone(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Save Milestone</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
''')

# 3. src/pages/Materials.tsx
write("frontend/src/pages/Materials.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Material } from '../../types';
import { Layers, Plus, ShoppingBag, ArrowDownRight, ArrowUpRight, Trash2 } from 'lucide-react';
import { formatINR } from '../../utils/formatters';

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
''')

# 4. src/pages/Workforce.tsx
write("frontend/src/pages/Workforce.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Worker } from '../../types';
import { Users, Plus, CheckCircle2, XCircle, Phone, HardHat, Trash2 } from 'lucide-react';
import { formatDate } from '../../utils/formatters';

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
''')

# 5. src/pages/Finance.tsx
write("frontend/src/pages/Finance.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Expense, ExpenseCategory } from '../../types';
import { DollarSign, Plus, CheckCircle2, TrendingUp, AlertTriangle, Trash2 } from 'lucide-react';
import { formatINR, formatDate } from '../../utils/formatters';

export const Finance: React.FC = () => {
  const { selectedProject, expenses, addExpense, deleteExpense } = useBuilderData();
  const [showAddModal, setShowAddModal] = useState(false);

  const [form, setForm] = useState({
    amount: 150000,
    category: 'Materials' as ExpenseCategory,
    date: new Date().toISOString().split('T')[0],
    description: '',
    payment_status: 'paid' as 'paid' | 'pending' | 'overdue'
  });

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  const handleCreateExpense = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.description.trim() || !form.amount) return;
    addExpense({
      project_id: selectedProject.id,
      amount: Number(form.amount),
      category: form.category,
      date: form.date,
      description: form.description.trim(),
      payment_status: form.payment_status
    });
    setShowAddModal(false);
  };

  const totalSpent = expenses.reduce((s, e) => s + (e.amount || 0), 0);
  const remaining = Math.max(0, selectedProject.budget - totalSpent);

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <DollarSign className="h-5 w-5 text-emerald-400" />
            Project Financials & Expense Ledger
          </h2>
          <p className="text-xs text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Track budget commitments, trade disbursements, and vendor payments
          </p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
        >
          <Plus className="h-4 w-4" /> Add Expense
        </button>
      </div>

      {/* Financial Overview Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-4 space-y-1">
          <span className="text-slate-400">Baseline Budget:</span>
          <div className="text-2xl font-black text-white">{formatINR(selectedProject.budget)}</div>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-4 space-y-1">
          <span className="text-slate-400">Total Spent to Date:</span>
          <div className="text-2xl font-black text-amber-400">{formatINR(totalSpent)}</div>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-4 space-y-1">
          <span className="text-slate-400">Remaining Balance:</span>
          <div className="text-2xl font-black text-emerald-400">{formatINR(remaining)}</div>
        </div>
      </div>

      {expenses.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <DollarSign className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No expenses recorded yet</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">Record material purchases, contractor milestone payments, and transport costs.</p>
          </div>
          <button onClick={() => setShowAddModal(true)} className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs">+ Record First Expense</button>
        </div>
      ) : (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 overflow-hidden text-xs">
          <div className="p-4 border-b border-slate-800 font-bold text-white">Expense Transactions ({expenses.length})</div>
          <div className="divide-y divide-slate-800">
            {expenses.map(exp => (
              <div key={exp.id} className="p-4 flex items-center justify-between hover:bg-slate-800/30 transition">
                <div className="space-y-1">
                  <div className="font-bold text-white text-sm">{exp.description}</div>
                  <div className="text-[11px] text-slate-400">
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-amber-400 font-mono mr-2">{exp.category}</span>
                    {formatDate(exp.date)}
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <span className="font-mono font-bold text-emerald-400 text-sm">{formatINR(exp.amount)}</span>
                  <button onClick={() => deleteExpense(exp.id)} className="p-1.5 text-slate-500 hover:text-rose-400"><Trash2 className="h-4 w-4" /></button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Add Expense Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white">Add Project Expense</h3>
            <form onSubmit={handleCreateExpense} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Description *</label>
                <input required placeholder="e.g. 200 Bags Cement Supply Delivery" value={form.description} onChange={e => setForm({...form, description: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Amount (₹ INR) *</label>
                  <input type="number" required value={form.amount} onChange={e => setForm({...form, amount: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Category</label>
                  <select value={form.category} onChange={e => setForm({...form, category: e.target.value as any})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    <option value="Materials">Materials</option>
                    <option value="Labour">Labour</option>
                    <option value="Contractor">Contractor</option>
                    <option value="Equipment">Equipment</option>
                    <option value="Transportation">Transportation</option>
                    <option value="Administrative">Administrative</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Date</label>
                <input type="date" required value={form.date} onChange={e => setForm({...form, date: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Record Expense</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
''')

# 6. src/pages/DailyReports.tsx
write("frontend/src/pages/DailyReports.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { DailyReport } from '../../types';
import { Calendar, Plus, FileText, CheckCircle2 } from 'lucide-react';
import { formatDate } from '../../utils/formatters';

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
''')

# 7. src/pages/Stakeholders.tsx
write("frontend/src/pages/Stakeholders.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Contractor, Vendor } from '../../types';
import { Users, Plus, HardHat, Building, Trash2 } from 'lucide-react';
import { formatINR } from '../../utils/formatters';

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
''')

# 8. src/pages/CameraHub.tsx
write("frontend/src/pages/CameraHub.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Camera } from '../../types';
import { Video, Plus, ShieldCheck, Eye, Trash2 } from 'lucide-react';

export const CameraHub: React.FC = () => {
  const { selectedProject, cameras, addCamera, deleteCamera } = useBuilderData();
  const [showAddModal, setShowAddModal] = useState(false);

  const [form, setForm] = useState({
    name: '',
    camera_code: '',
    location: 'Main Tower Crane 1',
    camera_type: 'Webcam' as any,
    stream_url: ''
  });

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  const handleAddCam = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.name.trim()) return;
    addCamera({
      project_id: selectedProject.id,
      camera_code: form.camera_code.trim() || `CAM-${Date.now().toString().slice(-4)}`,
      name: form.name.trim(),
      location: form.location,
      camera_type: form.camera_type,
      stream_url: form.stream_url,
      status: 'online'
    });
    setShowAddModal(false);
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Video className="h-5 w-5 text-amber-400" />
            Site Cameras & AI Surveillance Feeds
          </h2>
          <p className="text-xs text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Connect real CCTV, RTSP streams, or test webcams for AI monitoring
          </p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
        >
          <Plus className="h-4 w-4" /> Add Camera Feed
        </button>
      </div>

      {cameras.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <Video className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">AI monitoring is ready.</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">Connect a camera feed or test webcam to begin automated PPE compliance and zone intrusion surveillance.</p>
          </div>
          <button onClick={() => setShowAddModal(true)} className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs">+ Connect Camera</button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-xs">
          {cameras.map(cam => (
            <div key={cam.id} className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-[10px] font-mono text-slate-500">{cam.camera_code}</span>
                  <h3 className="font-bold text-white text-base">{cam.name}</h3>
                  <span className="text-slate-400">{cam.location}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-400 font-bold text-[10px]">LIVE</span>
                  <button onClick={() => deleteCamera(cam.id)} className="p-1 text-slate-500 hover:text-rose-400"><Trash2 className="h-4 w-4" /></button>
                </div>
              </div>

              {/* Stream Frame Canvas / Placeholder */}
              <div className="relative aspect-video bg-slate-950 rounded-2xl overflow-hidden border border-slate-800 flex items-center justify-center text-center p-4">
                <div className="space-y-2">
                  <Eye className="h-8 w-8 text-amber-400 mx-auto animate-pulse" />
                  <div className="text-slate-300 font-bold">AI Video Stream Active</div>
                  <div className="text-[10px] text-slate-500 font-mono">Stream Type: {cam.camera_type}</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Add Camera Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white">Connect Site Camera</h3>
            <form onSubmit={handleAddCam} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Camera Name *</label>
                <input required placeholder="e.g. Tower A Slab Edge CCTV" value={form.name} onChange={e => setForm({...form, name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Camera Feed Source</label>
                  <select value={form.camera_type} onChange={e => setForm({...form, camera_type: e.target.value as any})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    <option value="Webcam">Integrated / USB Webcam</option>
                    <option value="Simulated Feed">Simulated Site Video</option>
                    <option value="RTSP Stream">RTSP CCTV IP Stream</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Location</label>
                  <input value={form.location} onChange={e => setForm({...form, location: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Connect Camera</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
''')

# 9. src/pages/SafetyDashboard.tsx
write("frontend/src/pages/SafetyDashboard.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Incident } from '../../types';
import { ShieldAlert, Plus, CheckCircle2, AlertTriangle } from 'lucide-react';
import { formatDate } from '../../utils/formatters';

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
''')

# 10. src/pages/AIInsightsPage.tsx
write("frontend/src/pages/AIInsightsPage.tsx", '''
import React from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Sparkles, AlertTriangle, TrendingUp, CheckCircle2, DollarSign } from 'lucide-react';
import { formatINR } from '../../utils/formatters';

export const AIInsightsPage: React.FC = () => {
  const { selectedProject, metrics, units, materials, tasks, expenses } = useBuilderData();

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  const lowStockMats = materials.filter(m => m.current_stock < m.min_stock_level);
  const delayedTasks = tasks.filter(t => t.status === 'delayed');
  const soldPct = metrics.totalUnits > 0 ? Math.round(((metrics.bookedUnits + metrics.soldUnits) / metrics.totalUnits) * 100) : 0;

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-amber-400" />
            AI Intelligence & Discrepancy Analysis
          </h2>
          <p className="text-slate-400">
            Real-time automated correlations based on your actual site data for <strong className="text-slate-200">{selectedProject.name}</strong>
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Sales Velocity */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-2">
          <div className="flex items-center gap-2 text-amber-400 font-bold">
            <TrendingUp className="h-4 w-4" /> Sales Absorption Rate
          </div>
          <div className="text-2xl font-black text-white">{soldPct}% Inventory Absorbed</div>
          <p className="text-slate-400 text-[11px]">
            {metrics.bookedUnits + metrics.soldUnits} of {metrics.totalUnits} flats booked. Total agreement value locked: {formatINR(metrics.agreementValue)}.
          </p>
        </div>

        {/* Material Buffer */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-2">
          <div className="flex items-center gap-2 text-rose-400 font-bold">
            <AlertTriangle className="h-4 w-4" /> Material Stock Risk
          </div>
          <div className="text-2xl font-black text-white">{lowStockMats.length} Buffer Alerts</div>
          <p className="text-slate-400 text-[11px]">
            {lowStockMats.length > 0 ? `${lowStockMats.map(m => m.name).join(', ')} below minimum threshold.` : 'All material inventory buffers within healthy margins.'}
          </p>
        </div>

        {/* Schedule Discrepancy */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-2">
          <div className="flex items-center gap-2 text-blue-400 font-bold">
            <CheckCircle2 className="h-4 w-4" /> Work Package Health
          </div>
          <div className="text-2xl font-black text-white">{delayedTasks.length} Delayed Tasks</div>
          <p className="text-slate-400 text-[11px]">
            {delayedTasks.length > 0 ? `${delayedTasks.length} activities require contractor acceleration.` : 'Construction activities proceeding on target schedule.'}
          </p>
        </div>
      </div>
    </div>
  );
};
''')

# 11. src/pages/ReportsExport.tsx
write("frontend/src/pages/ReportsExport.tsx", '''
import React from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Printer, Download, Building2, CheckCircle2 } from 'lucide-react';
import { formatINR, formatDate } from '../../utils/formatters';

export const ReportsExport: React.FC = () => {
  const { company, selectedProject, metrics, towers, units, customers, expenses } = useBuilderData();

  const handlePrint = () => {
    window.print();
  };

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  return (
    <div className="p-6 max-w-4xl mx-auto space-y-6 text-xs">
      <div className="flex items-center justify-between pb-4 border-b border-slate-800 no-print">
        <div>
          <h2 className="text-xl font-black text-white">Executive Project Audit Report</h2>
          <p className="text-slate-400">Printable construction and sales statement</p>
        </div>
        <button
          onClick={handlePrint}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-2 shadow-lg shadow-amber-500/20"
        >
          <Printer className="h-4 w-4" /> Print / Export PDF
        </button>
      </div>

      {/* Printable Sheet */}
      <div className="p-8 rounded-3xl border border-slate-800 bg-slate-900 space-y-6 print:border-none print:bg-white print:text-black">
        <div className="flex items-center justify-between pb-4 border-b border-slate-800 print:border-black">
          <div>
            <h1 className="text-xl font-black text-white print:text-black">{company?.name || 'BuildSmart AI Developer'}</h1>
            <div className="text-slate-400 print:text-gray-600 text-[11px]">{company?.office_address} {company?.city} • GSTIN: {company?.gstin || 'N/A'}</div>
          </div>
          <div className="text-right">
            <div className="text-xs font-bold text-amber-400 print:text-black uppercase">Project Audit</div>
            <div className="text-slate-400 print:text-gray-600 text-[10px]">Generated on {new Date().toLocaleDateString('en-IN')}</div>
          </div>
        </div>

        <div className="space-y-1">
          <h2 className="text-base font-bold text-white print:text-black">{selectedProject.name} ({selectedProject.project_code})</h2>
          <p className="text-slate-400 print:text-gray-600">{selectedProject.location} • RERA: {selectedProject.rera_number || 'N/A'}</p>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 p-4 rounded-2xl bg-slate-950 border border-slate-800 print:bg-gray-100 print:border-gray-300">
          <div>
            <span className="text-slate-500 print:text-gray-600">Total Units:</span>
            <div className="font-bold text-white print:text-black text-sm">{metrics.totalUnits} Units</div>
          </div>
          <div>
            <span className="text-slate-500 print:text-gray-600">Agreement Value:</span>
            <div className="font-bold text-amber-400 print:text-black text-sm">{formatINR(metrics.agreementValue)}</div>
          </div>
          <div>
            <span className="text-slate-500 print:text-gray-600">Total Collected:</span>
            <div className="font-bold text-emerald-400 print:text-black text-sm">{formatINR(metrics.collectedAmount)}</div>
          </div>
          <div>
            <span className="text-slate-500 print:text-gray-600">Outstanding Due:</span>
            <div className="font-bold text-rose-400 print:text-black text-sm">{formatINR(metrics.outstandingAmount)}</div>
          </div>
        </div>

        <div className="space-y-2">
          <h3 className="font-bold text-white print:text-black text-sm">Building Wings & Progress</h3>
          <div className="divide-y divide-slate-800 print:divide-gray-300 border border-slate-800 print:border-gray-300 rounded-xl overflow-hidden">
            {towers.map(t => (
              <div key={t.id} className="p-3 flex justify-between">
                <span className="font-bold text-slate-200 print:text-black">{t.name} ({t.floors_count} Floors, {t.units_count} Units)</span>
                <span className="font-mono text-amber-400 print:text-black font-bold">{t.current_progress}% Complete</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
''')

print("Step 4: Created all updated builder-input pages.")
