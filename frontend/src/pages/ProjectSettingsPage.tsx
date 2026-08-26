import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { 
  Settings, FolderKanban, Calendar, DollarSign, Users, HardHat, 
  Building2, History, Plus, Edit2, Trash2, CheckCircle2, AlertTriangle,
  FileSpreadsheet, ShieldCheck, Layers, ArrowRight, UserCheck
} from 'lucide-react';
import { formatINR, formatDate } from '../utils/formatters';

export const ProjectSettingsPage: React.FC = () => {
  const { 
    selectedProject, updateProject, deleteProject, projects, setSelectedProject,
    towers, contractors, addContractor, updateContractor, deleteContractor,
    vendors, addVendor, updateVendor, deleteVendor,
    teamMembers, inviteTeamMember, removeTeamMember,
    budgetCategories, addBudgetCategory,
    budgetRevisions, addBudgetRevision,
    timelineRevisions, addTimelineRevision,
    activityLogs, logActivity,
    workforceLogs, addWorkforceLog, deleteWorkforceLog
  } = useBuilderData();

  const [activeTab, setActiveTab] = useState<'profile' | 'timeline' | 'budget' | 'team' | 'contractors' | 'vendors' | 'workforce' | 'audit'>('profile');

  // Edit Project Info Form
  const [profileForm, setProfileForm] = useState({
    name: selectedProject?.name || '',
    project_code: selectedProject?.project_code || '',
    project_type: selectedProject?.project_type || 'Residential',
    location: selectedProject?.location || '',
    address: selectedProject?.address || '',
    city: selectedProject?.city || '',
    state: selectedProject?.state || 'Maharashtra',
    rera_number: selectedProject?.rera_number || '',
    status: selectedProject?.status || 'in_progress',
    description: selectedProject?.description || ''
  });

  // Timeline Revision Modal
  const [showTimelineModal, setShowTimelineModal] = useState(false);
  const [timelineForm, setTimelineForm] = useState({
    new_target_date: selectedProject?.expected_end_date || new Date().toISOString().split('T')[0],
    new_start_date: selectedProject?.start_date || new Date().toISOString().split('T')[0],
    possession_date: selectedProject?.possession_date || '',
    rera_completion_date: selectedProject?.rera_completion_date || '',
    reason: ''
  });

  // Budget Revision Modal
  const [showBudgetModal, setShowBudgetModal] = useState(false);
  const [budgetForm, setBudgetForm] = useState({
    new_amount: selectedProject?.budget || 100000000,
    reason: ''
  });

  // Add Contractor Modal
  const [showContractorModal, setShowContractorModal] = useState(false);
  const [contractorForm, setContractorForm] = useState({
    name: '',
    company: '',
    phone: '',
    email: '',
    category: 'Civil & RCC Structural',
    contract_value: 5000000,
    assigned_floors: 'All Floors',
    start_date: new Date().toISOString().split('T')[0],
    end_date: '',
    notes: ''
  });

  // Add Vendor Modal
  const [showVendorModal, setShowVendorModal] = useState(false);
  const [vendorForm, setVendorForm] = useState({
    name: '',
    company: '',
    phone: '',
    email: '',
    category: 'Ready-Mix Concrete & Cement',
    materials_supplied: 'UltraTech OPC 53 Grade',
    purchase_value: 2500000,
    pending_payment: 500000,
    notes: ''
  });

  // Add Team Member Modal
  const [showTeamModal, setShowTeamModal] = useState(false);
  const [teamForm, setTeamForm] = useState({
    name: '',
    email: '',
    phone: '',
    role: 'pm' as any,
    specialization: 'Civil & Structural Engineering',
    assigned_floor_or_package: 'Overall Site'
  });

  // Add Workforce Log Modal
  const [showWorkforceModal, setShowWorkforceModal] = useState(false);
  const [wfForm, setWfForm] = useState({
    category: 'Civil',
    skill_type: 'Mason & Shuttering Labour',
    workers_count: 25,
    shift: 'Day' as 'Day' | 'Night',
    date: new Date().toISOString().split('T')[0],
    labour_cost: 22500,
    status: 'present' as 'present' | 'absent' | 'half_day',
    notes: ''
  });

  const [savedMsg, setSavedMsg] = useState(false);

  if (!selectedProject) {
    return (
      <div className="p-12 text-center text-slate-400 space-y-2">
        <Settings className="h-10 w-10 mx-auto text-slate-600" />
        <h3 className="font-bold text-white">No Project Selected</h3>
        <p className="text-xs">Please create or select a project to configure settings.</p>
      </div>
    );
  }

  const projContractors = contractors.filter(c => !c.assigned_project_id || c.assigned_project_id === selectedProject.id);
  const projVendors = vendors;
  const projTimelineRevs = timelineRevisions.filter(r => r.project_id === selectedProject.id);
  const projBudgetRevs = budgetRevisions.filter(r => r.project_id === selectedProject.id);
  const projActivityLogs = activityLogs.filter(l => l.project_id === selectedProject.id);
  const projWfLogs = workforceLogs.filter(w => w.project_id === selectedProject.id);

  const handleSaveProfile = (e: React.FormEvent) => {
    e.preventDefault();
    updateProject(selectedProject.id, profileForm);
    logActivity('Project Details Updated', undefined, profileForm.name, 'Updated profile details & status', selectedProject.id);
    setSavedMsg(true);
    setTimeout(() => setSavedMsg(false), 3000);
  };

  const handleTimelineRevision = (e: React.FormEvent) => {
    e.preventDefault();
    if (!timelineForm.reason.trim()) {
      alert('Please provide a justification / reason for timeline adjustment');
      return;
    }
    addTimelineRevision({
      project_id: selectedProject.id,
      previous_target_date: selectedProject.expected_end_date,
      new_target_date: timelineForm.new_target_date,
      previous_start_date: selectedProject.start_date,
      new_start_date: timelineForm.new_start_date,
      reason: timelineForm.reason.trim()
    });
    if (timelineForm.possession_date || timelineForm.rera_completion_date) {
      updateProject(selectedProject.id, {
        possession_date: timelineForm.possession_date,
        rera_completion_date: timelineForm.rera_completion_date
      });
    }
    setShowTimelineModal(false);
    setTimelineForm(prev => ({ ...prev, reason: '' }));
  };

  const handleBudgetRevision = (e: React.FormEvent) => {
    e.preventDefault();
    if (!budgetForm.reason.trim()) {
      alert('Please provide a justification / reason for budget adjustment');
      return;
    }
    addBudgetRevision({
      project_id: selectedProject.id,
      previous_amount: selectedProject.budget,
      new_amount: Number(budgetForm.new_amount),
      reason: budgetForm.reason.trim()
    });
    setShowBudgetModal(false);
    setBudgetForm(prev => ({ ...prev, reason: '' }));
  };

  const handleAddContractor = (e: React.FormEvent) => {
    e.preventDefault();
    if (!contractorForm.name.trim() || !contractorForm.company.trim()) return;
    addContractor({
      assigned_project_id: selectedProject.id,
      name: contractorForm.name.trim(),
      company: contractorForm.company.trim(),
      phone: contractorForm.phone.trim(),
      email: contractorForm.email.trim(),
      category: contractorForm.category,
      contract_value: Number(contractorForm.contract_value),
      amount_paid: 0,
      assigned_floors: contractorForm.assigned_floors,
      start_date: contractorForm.start_date,
      end_date: contractorForm.end_date,
      status: 'active',
      notes: contractorForm.notes
    });
    logActivity('Contractor Added', undefined, contractorForm.company, `Category: ${contractorForm.category}`, selectedProject.id);
    setShowContractorModal(false);
  };

  const handleAddVendor = (e: React.FormEvent) => {
    e.preventDefault();
    if (!vendorForm.name.trim() || !vendorForm.company.trim()) return;
    addVendor({
      name: vendorForm.name.trim(),
      company: vendorForm.company.trim(),
      phone: vendorForm.phone.trim(),
      email: vendorForm.email.trim(),
      category: vendorForm.category,
      materials_supplied: vendorForm.materials_supplied,
      purchase_value: Number(vendorForm.purchase_value),
      pending_payment: Number(vendorForm.pending_payment),
      status: 'active',
      notes: vendorForm.notes
    });
    logActivity('Vendor Added', undefined, vendorForm.company, `Materials: ${vendorForm.materials_supplied}`, selectedProject.id);
    setShowVendorModal(false);
  };

  const handleAddTeam = (e: React.FormEvent) => {
    e.preventDefault();
    if (!teamForm.name.trim() || !teamForm.email.trim()) return;
    inviteTeamMember({
      name: teamForm.name.trim(),
      email: teamForm.email.trim().toLowerCase(),
      phone: teamForm.phone.trim(),
      role: teamForm.role,
      assigned_project_ids: [selectedProject.id]
    });
    logActivity('Team Member Added', undefined, teamForm.name, `Role: ${teamForm.role}`, selectedProject.id);
    setShowTeamModal(false);
  };

  const handleAddWorkforce = (e: React.FormEvent) => {
    e.preventDefault();
    addWorkforceLog({
      project_id: selectedProject.id,
      category: wfForm.category,
      skill_type: wfForm.skill_type,
      workers_count: Number(wfForm.workers_count),
      shift: wfForm.shift,
      date: wfForm.date,
      labour_cost: Number(wfForm.labour_cost),
      status: wfForm.status,
      notes: wfForm.notes
    });
    setShowWorkforceModal(false);
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Settings className="h-5 w-5 text-amber-400" />
            Project Settings & Control Center
          </h2>
          <p className="text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> ({selectedProject.project_code}) • Modify project profile, timeline revisions, budget allocations, trade stakeholders, and workforce
          </p>
        </div>

        {savedMsg && (
          <div className="px-3 py-1.5 rounded-xl bg-emerald-500/20 text-emerald-400 font-bold border border-emerald-500/30">
            ✓ Settings Saved
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-1.5 border-b border-slate-800 pb-2">
        {[
          { id: 'profile', label: '1. Project Profile', icon: FolderKanban },
          { id: 'timeline', label: '2. Timeline & Dates', icon: Calendar },
          { id: 'budget', label: '3. Budget & Revisions', icon: DollarSign },
          { id: 'team', label: '4. Project Team', icon: Users },
          { id: 'contractors', label: '5. Contractors', icon: HardHat },
          { id: 'vendors', label: '6. Vendors', icon: Layers },
          { id: 'workforce', label: '7. Workforce Logs', icon: UserCheck },
          { id: 'audit', label: '8. Activity Log', icon: History },
        ].map(tab => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={`px-3 py-2 rounded-xl font-bold transition flex items-center gap-1.5 text-xs ${
                isActive
                  ? 'bg-amber-500 text-slate-950 shadow-lg shadow-amber-500/10'
                  : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* TAB 1: Profile */}
      {activeTab === 'profile' && (
        <form onSubmit={handleSaveProfile} className="rounded-3xl border border-slate-800 bg-slate-900 p-6 space-y-4">
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <div>
              <h3 className="text-sm font-bold text-white">Project Identity & Baseline Information</h3>
              <p className="text-slate-400">All fields can be updated at any stage of development</p>
            </div>
            <button type="submit" className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">
              Save Changes
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Project Name *</label>
              <input
                required
                value={profileForm.name}
                onChange={e => setProfileForm({...profileForm, name: e.target.value})}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Project Code</label>
              <input
                value={profileForm.project_code}
                onChange={e => setProfileForm({...profileForm, project_code: e.target.value})}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono"
              />
            </div>
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Project Category / Type</label>
              <select
                value={profileForm.project_type}
                onChange={e => setProfileForm({...profileForm, project_type: e.target.value as any})}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
              >
                <option value="Residential">Residential High-Rise</option>
                <option value="Commercial">Commercial IT Park / Complex</option>
                <option value="Mixed Use">Mixed-Use (Retail + Residential)</option>
                <option value="Villa">Gated Luxury Villas</option>
                <option value="Township">Integrated Mega Township</option>
                <option value="Redevelopment">Urban Society Redevelopment</option>
                <option value="Industrial">Industrial Warehousing</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Location / Micro-Market *</label>
              <input
                required
                value={profileForm.location}
                onChange={e => setProfileForm({...profileForm, location: e.target.value})}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-300 font-semibold mb-1">City</label>
              <input
                value={profileForm.city}
                onChange={e => setProfileForm({...profileForm, city: e.target.value})}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-300 font-semibold mb-1">State</label>
              <input
                value={profileForm.state}
                onChange={e => setProfileForm({...profileForm, state: e.target.value})}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-slate-300 font-semibold mb-1">RERA Registration Number</label>
              <input
                placeholder="e.g. P51800012345"
                value={profileForm.rera_number}
                onChange={e => setProfileForm({...profileForm, rera_number: e.target.value})}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono"
              />
            </div>
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Development Status</label>
              <select
                value={profileForm.status}
                onChange={e => setProfileForm({...profileForm, status: e.target.value as any})}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
              >
                <option value="planning">Planning & Approvals</option>
                <option value="in_progress">Under Active Construction</option>
                <option value="on_hold">Temporarily On Hold</option>
                <option value="completed">Completed & OC Received</option>
                <option value="delayed">Delayed</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-slate-300 font-semibold mb-1">Project Description / Scope</label>
            <textarea
              rows={3}
              value={profileForm.description}
              onChange={e => setProfileForm({...profileForm, description: e.target.value})}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
            />
          </div>
        </form>
      )}

      {/* TAB 2: Timeline */}
      {activeTab === 'timeline' && (
        <div className="space-y-4">
          <div className="rounded-3xl border border-slate-800 bg-slate-900 p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div>
                <h3 className="text-sm font-bold text-white">Project Schedule & Milestone Deadlines</h3>
                <p className="text-slate-400">Track date revisions without losing original baseline commitments</p>
              </div>
              <button
                onClick={() => setShowTimelineModal(true)}
                className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 flex items-center gap-1.5"
              >
                <Calendar className="h-4 w-4" /> Revise Target Timeline
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
              <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-1">
                <span className="text-slate-400">Current Start Date</span>
                <div className="text-base font-bold text-white">{formatDate(selectedProject.start_date)}</div>
                <div className="text-[10px] text-slate-500">Orig: {formatDate(selectedProject.original_start_date || selectedProject.start_date)}</div>
              </div>
              <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-1">
                <span className="text-slate-400">Target Completion</span>
                <div className="text-base font-bold text-amber-400">{formatDate(selectedProject.expected_end_date)}</div>
                <div className="text-[10px] text-slate-500">Orig: {formatDate(selectedProject.original_end_date || selectedProject.expected_end_date)}</div>
              </div>
              <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-1">
                <span className="text-slate-400">Possession Date</span>
                <div className="text-base font-bold text-emerald-400">{selectedProject.possession_date ? formatDate(selectedProject.possession_date) : 'Not Specified'}</div>
              </div>
              <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-1">
                <span className="text-slate-400">RERA Completion</span>
                <div className="text-base font-bold text-blue-400">{selectedProject.rera_completion_date ? formatDate(selectedProject.rera_completion_date) : 'Aligned with target'}</div>
              </div>
            </div>
          </div>

          {/* Timeline Revision History */}
          <div className="rounded-3xl border border-slate-800 bg-slate-900 p-6 space-y-3">
            <h4 className="font-bold text-white text-sm flex items-center gap-2">
              <History className="h-4 w-4 text-amber-400" />
              Timeline Change & Extension Audit History ({projTimelineRevs.length})
            </h4>

            {projTimelineRevs.length === 0 ? (
              <div className="p-6 text-center text-slate-500 bg-slate-950 rounded-2xl border border-slate-800">
                No timeline revisions recorded yet. All project schedules are on original baseline.
              </div>
            ) : (
              <div className="divide-y divide-slate-800">
                {projTimelineRevs.map(rev => (
                  <div key={rev.id} className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div className="space-y-0.5">
                      <div className="font-bold text-white flex items-center gap-2">
                        <span className="text-slate-400 line-through">{formatDate(rev.previous_target_date)}</span>
                        <ArrowRight className="h-3.5 w-3.5 text-amber-400" />
                        <span className="text-amber-400">{formatDate(rev.new_target_date)}</span>
                      </div>
                      <p className="text-slate-300 text-[11px]">{rev.reason}</p>
                    </div>
                    <div className="text-[10px] text-slate-500 text-right">
                      <div>By: {rev.user_name}</div>
                      <div>{formatDate(rev.date)}</div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 3: Budget */}
      {activeTab === 'budget' && (
        <div className="space-y-4">
          <div className="rounded-3xl border border-slate-800 bg-slate-900 p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div>
                <h3 className="text-sm font-bold text-white">Project Financial Ceiling & Revisions</h3>
                <p className="text-slate-400">Manage capital budgets with recorded approvals and justification logs</p>
              </div>
              <button
                onClick={() => setShowBudgetModal(true)}
                className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 flex items-center gap-1.5"
              >
                <DollarSign className="h-4 w-4" /> Revise Approved Budget
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-1">
                <span className="text-slate-400">Current Approved Budget</span>
                <div className="text-2xl font-black text-white">{formatINR(selectedProject.budget)}</div>
                <div className="text-[10px] text-slate-500">Initial: {formatINR(selectedProject.original_budget || selectedProject.budget)}</div>
              </div>
              <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-1">
                <span className="text-slate-400">Expenses Committed</span>
                <div className="text-2xl font-black text-amber-400">{formatINR(selectedProject.spent || 0)}</div>
                <div className="text-[10px] text-slate-500">Burn: {Math.round(((selectedProject.spent || 0) / (selectedProject.budget || 1)) * 100)}%</div>
              </div>
              <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-1">
                <span className="text-slate-400">Remaining Capital</span>
                <div className="text-2xl font-black text-emerald-400">{formatINR(Math.max(0, selectedProject.budget - (selectedProject.spent || 0)))}</div>
              </div>
            </div>
          </div>

          {/* Budget Revisions Log */}
          <div className="rounded-3xl border border-slate-800 bg-slate-900 p-6 space-y-3">
            <h4 className="font-bold text-white text-sm flex items-center gap-2">
              <History className="h-4 w-4 text-amber-400" />
              Approved Budget Escalation & Adjustment History ({projBudgetRevs.length})
            </h4>

            {projBudgetRevs.length === 0 ? (
              <div className="p-6 text-center text-slate-500 bg-slate-950 rounded-2xl border border-slate-800">
                No budget revisions recorded. Project is operating within original initial allocation.
              </div>
            ) : (
              <div className="divide-y divide-slate-800">
                {projBudgetRevs.map(rev => (
                  <div key={rev.id} className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div className="space-y-0.5">
                      <div className="font-bold text-white flex items-center gap-2">
                        <span className="text-slate-400 line-through">{formatINR(rev.previous_amount)}</span>
                        <ArrowRight className="h-3.5 w-3.5 text-amber-400" />
                        <span className="text-emerald-400 font-mono">{formatINR(rev.new_amount)}</span>
                      </div>
                      <p className="text-slate-300 text-[11px]">{rev.reason}</p>
                    </div>
                    <div className="text-[10px] text-slate-500 text-right">
                      <div>Approved By: {rev.user_name}</div>
                      <div>{formatDate(rev.date)}</div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: Team */}
      {activeTab === 'team' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between pb-2">
            <div>
              <h3 className="text-sm font-bold text-white">Project Engineers, Consultants & Project Management</h3>
              <p className="text-slate-400">Assign multiple discipline leads across civil, structural, MEP, architecture, and safety</p>
            </div>
            <button
              onClick={() => setShowTeamModal(true)}
              className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 flex items-center gap-1.5"
            >
              <Plus className="h-4 w-4" /> Add Team Member
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {teamMembers.map(member => (
              <div key={member.id} className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-2 flex flex-col justify-between">
                <div className="space-y-1">
                  <div className="flex items-start justify-between">
                    <h4 className="font-bold text-white text-sm">{member.name}</h4>
                    <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-400 text-[10px] font-bold uppercase">{member.role}</span>
                  </div>
                  <div className="text-[11px] text-slate-400">{member.email}</div>
                  <div className="text-[10px] text-slate-500">{member.phone || '-'}</div>
                </div>
                <div className="pt-2 border-t border-slate-800 text-[10px] text-slate-400 flex justify-between items-center">
                  <span>Scope: {member.assigned_floor_or_package || 'Site'}</span>
                  <button onClick={() => removeTeamMember(member.id)} className="text-rose-400 hover:underline">Remove</button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 5: Contractors */}
      {activeTab === 'contractors' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between pb-2">
            <div>
              <h3 className="text-sm font-bold text-white">Multiple Trade & Work-Package Contractors</h3>
              <p className="text-slate-400">Manage unlimited contractors across civil, RCC, plumbing, electrical, MEP, and interiors</p>
            </div>
            <button
              onClick={() => setShowContractorModal(true)}
              className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 flex items-center gap-1.5"
            >
              <Plus className="h-4 w-4" /> Add Contractor
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {projContractors.map(c => (
              <div key={c.id} className="p-5 rounded-2xl bg-slate-900 border border-slate-800 space-y-3">
                <div className="flex items-start justify-between">
                  <div>
                    <h4 className="font-bold text-white text-base">{c.company}</h4>
                    <div className="text-slate-400 text-[11px]">Contact: <strong className="text-slate-200">{c.name}</strong> • {c.phone}</div>
                  </div>
                  <span className="px-2.5 py-1 rounded-xl bg-slate-950 border border-slate-800 text-amber-400 font-bold text-[10px]">
                    {c.category}
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-2 p-3 rounded-xl bg-slate-950 border border-slate-800 text-[11px]">
                  <div>
                    <span className="text-slate-500 block">Contract Value:</span>
                    <strong className="text-emerald-400 font-mono">{formatINR(c.contract_value || 0)}</strong>
                  </div>
                  <div>
                    <span className="text-slate-500 block">Assigned Scope:</span>
                    <strong className="text-slate-200">{c.assigned_floors || 'All Floors'}</strong>
                  </div>
                </div>

                <div className="flex justify-between items-center text-[10px] text-slate-500 pt-1">
                  <span>Start: {c.start_date || 'Immediate'}</span>
                  <button onClick={() => deleteContractor(c.id)} className="text-rose-400 hover:underline">Remove</button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 6: Vendors */}
      {activeTab === 'vendors' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between pb-2">
            <div>
              <h3 className="text-sm font-bold text-white">Multiple Material Vendors & Suppliers</h3>
              <p className="text-slate-400">Track purchase order values, material types, and pending vendor payments</p>
            </div>
            <button
              onClick={() => setShowVendorModal(true)}
              className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 flex items-center gap-1.5"
            >
              <Plus className="h-4 w-4" /> Add Vendor
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {projVendors.map(v => (
              <div key={v.id} className="p-5 rounded-2xl bg-slate-900 border border-slate-800 space-y-3">
                <div className="flex items-start justify-between">
                  <div>
                    <h4 className="font-bold text-white text-base">{v.company}</h4>
                    <div className="text-slate-400 text-[11px]">Rep: <strong className="text-slate-200">{v.name}</strong> • {v.phone}</div>
                  </div>
                  <span className="px-2.5 py-1 rounded-xl bg-slate-950 border border-slate-800 text-blue-400 font-bold text-[10px]">
                    {v.category}
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-2 p-3 rounded-xl bg-slate-950 border border-slate-800 text-[11px]">
                  <div>
                    <span className="text-slate-500 block">Purchase Value:</span>
                    <strong className="text-white font-mono">{formatINR(v.purchase_value || 0)}</strong>
                  </div>
                  <div>
                    <span className="text-slate-500 block">Pending Dues:</span>
                    <strong className="text-amber-400 font-mono">{formatINR(v.pending_payment || 0)}</strong>
                  </div>
                </div>

                <div className="flex justify-between items-center text-[10px] text-slate-500 pt-1">
                  <span>Supplies: {v.materials_supplied || 'General materials'}</span>
                  <button onClick={() => deleteVendor(v.id)} className="text-rose-400 hover:underline">Remove</button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 7: Workforce */}
      {activeTab === 'workforce' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between pb-2">
            <div>
              <h3 className="text-sm font-bold text-white">Dynamic Site Workforce & Daily Headcount Logs</h3>
              <p className="text-slate-400">Record daily labour strength by trade classification, contractor, and shift</p>
            </div>
            <button
              onClick={() => setShowWorkforceModal(true)}
              className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 flex items-center gap-1.5"
            >
              <Plus className="h-4 w-4" /> Log Daily Workforce
            </button>
          </div>

          <div className="divide-y divide-slate-800 rounded-3xl border border-slate-800 bg-slate-900 overflow-hidden">
            {projWfLogs.length === 0 ? (
              <div className="p-8 text-center text-slate-500">
                No daily workforce logs recorded yet. Log daily labour deployment for civil, electrical, plumbing, and carpentry trades.
              </div>
            ) : (
              projWfLogs.map(log => (
                <div key={log.id} className="p-4 flex items-center justify-between hover:bg-slate-800/30">
                  <div className="space-y-1">
                    <div className="font-bold text-white text-sm">{log.skill_type || log.category}</div>
                    <div className="text-[11px] text-slate-400 flex items-center gap-2">
                      <span className="px-2 py-0.5 rounded bg-slate-950 border border-slate-800 text-amber-400">{log.category}</span>
                      <span>{log.shift} Shift</span>
                      <span>• {formatDate(log.date)}</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-4">
                    <div className="text-right">
                      <div className="font-bold text-white text-base">{log.workers_count} Workers</div>
                      <div className="text-[10px] text-slate-400 font-mono">{formatINR(log.labour_cost || 0)}</div>
                    </div>
                    <button onClick={() => deleteWorkforceLog(log.id)} className="text-slate-500 hover:text-rose-400 p-1">
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* TAB 8: Activity History */}
      {activeTab === 'audit' && (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-6 space-y-4">
          <div>
            <h3 className="text-sm font-bold text-white">Project Activity & Change Log Audit Trail</h3>
            <p className="text-slate-400">Lightweight historical tracking of timeline revisions, budget alterations, and stakeholder assignments</p>
          </div>

          <div className="divide-y divide-slate-800">
            {projActivityLogs.length === 0 ? (
              <div className="p-6 text-center text-slate-500 bg-slate-950 rounded-2xl border border-slate-800">
                Activity log is initialized. Any changes to project timeline, budget, towers, or contractors will be logged here.
              </div>
            ) : (
              projActivityLogs.map(item => (
                <div key={item.id} className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div className="space-y-0.5">
                    <div className="font-bold text-white text-sm">{item.action}</div>
                    {item.previous_value && item.new_value && (
                      <div className="text-[11px] text-slate-300 flex items-center gap-2 font-mono">
                        <span className="text-slate-500 line-through">{item.previous_value}</span>
                        <ArrowRight className="h-3 w-3 text-amber-400" />
                        <span className="text-amber-400">{item.new_value}</span>
                      </div>
                    )}
                    {item.details && <div className="text-[11px] text-slate-400">{item.details}</div>}
                  </div>
                  <div className="text-[10px] text-slate-500 text-right shrink-0">
                    <div>{item.user_name}</div>
                    <div>{formatDate(item.date)}</div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Timeline Modal */}
      {showTimelineModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Calendar className="h-5 w-5 text-amber-400" />
              Revise Target Completion Date
            </h3>
            <form onSubmit={handleTimelineRevision} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">New Target Completion Date *</label>
                <input
                  type="date"
                  required
                  value={timelineForm.new_target_date}
                  onChange={e => setTimelineForm({...timelineForm, new_target_date: e.target.value})}
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                />
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Possession Date (Optional)</label>
                <input
                  type="date"
                  value={timelineForm.possession_date}
                  onChange={e => setTimelineForm({...timelineForm, possession_date: e.target.value})}
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                />
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Revision Reason / Justification *</label>
                <textarea
                  required
                  rows={3}
                  placeholder="e.g. Delayed municipal water sanction & monsoon extension approved by RERA"
                  value={timelineForm.reason}
                  onChange={e => setTimelineForm({...timelineForm, reason: e.target.value})}
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                />
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
                <button type="button" onClick={() => setShowTimelineModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">
                  Cancel
                </button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">
                  Record Timeline Revision
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Budget Modal */}
      {showBudgetModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <DollarSign className="h-5 w-5 text-emerald-400" />
              Revise Approved Project Budget
            </h3>
            <form onSubmit={handleBudgetRevision} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">New Total Approved Budget (₹ INR) *</label>
                <input
                  type="number"
                  required
                  min="1"
                  value={budgetForm.new_amount}
                  onChange={e => setBudgetForm({...budgetForm, new_amount: Number(e.target.value)})}
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono text-sm"
                />
                <div className="text-[11px] text-slate-400 mt-1">
                  Preview: <strong className="text-white">{formatINR(Number(budgetForm.new_amount) || 0)}</strong>
                </div>
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Approval Reason & Documentation *</label>
                <textarea
                  required
                  rows={3}
                  placeholder="e.g. Escalation in TMT steel & cement rates + addition of 2 clubhouse amenity storeys"
                  value={budgetForm.reason}
                  onChange={e => setBudgetForm({...budgetForm, reason: e.target.value})}
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                />
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
                <button type="button" onClick={() => setShowBudgetModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">
                  Cancel
                </button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">
                  Approve Budget Revision
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Contractor Modal */}
      {showContractorModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <HardHat className="h-5 w-5 text-amber-400" />
              Add Trade Contractor
            </h3>
            <form onSubmit={handleAddContractor} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Company / Contractor Name *</label>
                <input required placeholder="e.g. Larsen RCC & Structural Infra" value={contractorForm.company} onChange={e => setContractorForm({...contractorForm, company: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Contact Person *</label>
                  <input required placeholder="e.g. Ramesh Patel" value={contractorForm.name} onChange={e => setContractorForm({...contractorForm, name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Phone</label>
                  <input placeholder="+91 98200 12345" value={contractorForm.phone} onChange={e => setContractorForm({...contractorForm, phone: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Trade Category</label>
                  <select value={contractorForm.category} onChange={e => setContractorForm({...contractorForm, category: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    <option value="Civil & RCC Structural">Civil & RCC Structural</option>
                    <option value="Electrical & Substation">Electrical & Substation</option>
                    <option value="Plumbing & Firefighting">Plumbing & Firefighting</option>
                    <option value="HVAC & Ventilation">HVAC & Ventilation</option>
                    <option value="Finishing & Painting">Finishing & Painting</option>
                    <option value="Lift & Elevators">Lift & Elevators</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Contract Value (₹)</label>
                  <input type="number" min="0" value={contractorForm.contract_value} onChange={e => setContractorForm({...contractorForm, contract_value: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
                </div>
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Assigned Scope / Floors</label>
                <input placeholder="e.g. Tower A Floors 1–15 & Podium" value={contractorForm.assigned_floors} onChange={e => setContractorForm({...contractorForm, assigned_floors: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
                <button type="button" onClick={() => setShowContractorModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold">Add Contractor</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Vendor Modal */}
      {showVendorModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Layers className="h-5 w-5 text-blue-400" />
              Add Raw Material Vendor
            </h3>
            <form onSubmit={handleAddVendor} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Vendor / Firm Name *</label>
                <input required placeholder="e.g. Tata Tiscon Steel Supply" value={vendorForm.company} onChange={e => setVendorForm({...vendorForm, company: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Contact Person *</label>
                  <input required placeholder="e.g. Vikas Sharma" value={vendorForm.name} onChange={e => setVendorForm({...vendorForm, name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Phone</label>
                  <input placeholder="+91 99300 55443" value={vendorForm.phone} onChange={e => setVendorForm({...vendorForm, phone: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Materials Supplied</label>
                <input placeholder="e.g. Fe 550D TMT Reinforcement Steel Bars" value={vendorForm.materials_supplied} onChange={e => setVendorForm({...vendorForm, materials_supplied: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Purchase Order (₹)</label>
                  <input type="number" min="0" value={vendorForm.purchase_value} onChange={e => setVendorForm({...vendorForm, purchase_value: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Pending Balance (₹)</label>
                  <input type="number" min="0" value={vendorForm.pending_payment} onChange={e => setVendorForm({...vendorForm, pending_payment: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
                <button type="button" onClick={() => setShowVendorModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold">Add Vendor</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Team Member Modal */}
      {showTeamModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Users className="h-5 w-5 text-amber-400" />
              Assign Project Team / Engineer
            </h3>
            <form onSubmit={handleAddTeam} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Full Name *</label>
                <input required placeholder="e.g. Er. Sunil Kulkarni" value={teamForm.name} onChange={e => setTeamForm({...teamForm, name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Email *</label>
                  <input type="email" required placeholder="sunil@builder.com" value={teamForm.email} onChange={e => setTeamForm({...teamForm, email: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Phone</label>
                  <input placeholder="+91 98111 22334" value={teamForm.phone} onChange={e => setTeamForm({...teamForm, phone: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Discipline Role</label>
                <select value={teamForm.role} onChange={e => setTeamForm({...teamForm, role: e.target.value as any})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                  <option value="pm">Project Manager / Lead</option>
                  <option value="site_engineer">Site Engineer</option>
                  <option value="civil_engineer">Civil Engineer</option>
                  <option value="structural_engineer">Structural Engineer</option>
                  <option value="mep_engineer">MEP / Electrical Engineer</option>
                  <option value="architect">Project Architect</option>
                  <option value="interior_designer">Interior Designer</option>
                  <option value="safety_officer">Safety Officer</option>
                  <option value="quantity_surveyor">Quantity Surveyor</option>
                  <option value="consultant">PMC Consultant</option>
                </select>
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Assigned Scope / Area</label>
                <input placeholder="e.g. Tower A & Basement Parking" value={teamForm.assigned_floor_or_package} onChange={e => setTeamForm({...teamForm, assigned_floor_or_package: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
                <button type="button" onClick={() => setShowTeamModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold">Assign Member</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Workforce Log Modal */}
      {showWorkforceModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <UserCheck className="h-5 w-5 text-amber-400" />
              Log Daily Workforce Deployment
            </h3>
            <form onSubmit={handleAddWorkforce} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Trade Category</label>
                  <select value={wfForm.category} onChange={e => setWfForm({...wfForm, category: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    <option value="Civil">Civil / Masonry</option>
                    <option value="RCC">RCC & Barbending</option>
                    <option value="Electrical">Electrical</option>
                    <option value="Plumbing">Plumbing</option>
                    <option value="Carpentry">Carpentry & Formwork</option>
                    <option value="Painting">Painting & Finishing</option>
                    <option value="Unskilled">General Helper / Labour</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Workers Count *</label>
                  <input type="number" min="1" required value={wfForm.workers_count} onChange={e => setWfForm({...wfForm, workers_count: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Shift</label>
                  <select value={wfForm.shift} onChange={e => setWfForm({...wfForm, shift: e.target.value as any})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    <option value="Day">Day Shift</option>
                    <option value="Night">Night Shift</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Date</label>
                  <input type="date" value={wfForm.date} onChange={e => setWfForm({...wfForm, date: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Daily Labour Cost (₹)</label>
                <input type="number" min="0" value={wfForm.labour_cost} onChange={e => setWfForm({...wfForm, labour_cost: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
              </div>
              <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
                <button type="button" onClick={() => setShowWorkforceModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold">Save Log</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
