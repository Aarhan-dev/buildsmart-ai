import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Task, Milestone } from '../types';
import { HardHat, Plus, CheckCircle2, Calendar, Clock, AlertCircle, Trash2 } from 'lucide-react';
import { formatDate } from '../utils/formatters';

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
