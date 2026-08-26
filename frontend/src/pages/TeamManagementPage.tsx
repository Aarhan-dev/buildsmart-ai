import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { TeamMember, RoleType } from '../types';
import { Users, Plus, ShieldCheck, Mail, Phone, Trash2, CheckCircle2, UserCheck } from 'lucide-react';
import { formatDate } from '../utils/formatters';

export const TeamManagementPage: React.FC = () => {
  const { teamMembers, inviteTeamMember, removeTeamMember, projects } = useBuilderData();
  const [showInviteModal, setShowInviteModal] = useState(false);

  const [form, setForm] = useState({
    name: '',
    email: '',
    phone: '',
    role: 'pm' as RoleType,
    assigned_project_ids: [] as string[]
  });

  const handleInvite = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.name.trim() || !form.email.trim()) {
      alert('Please fill member name and email');
      return;
    }
    inviteTeamMember({
      name: form.name.trim(),
      email: form.email.trim().toLowerCase(),
      phone: form.phone.trim(),
      role: form.role,
      assigned_project_ids: form.assigned_project_ids
    });
    setShowInviteModal(false);
    setForm({ name: '', email: '', phone: '', role: 'pm', assigned_project_ids: [] });
  };

  const getRoleBadge = (role: RoleType) => {
    switch(role) {
      case 'builder': return 'bg-amber-500/20 text-amber-300 border-amber-500/30';
      case 'pm': return 'bg-blue-500/20 text-blue-300 border-blue-500/30';
      case 'site_engineer': return 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30';
      case 'contractor': return 'bg-purple-500/20 text-purple-300 border-purple-500/30';
      case 'worker': return 'bg-cyan-500/20 text-cyan-300 border-cyan-500/30';
      case 'admin': return 'bg-rose-500/20 text-rose-300 border-rose-500/30';
    }
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Users className="h-5 w-5 text-amber-400" />
            Team Member Management & RBAC Permissions
          </h2>
          <p className="text-slate-400">
            Invite project managers, site engineers, and trade contractors with role-based access control
          </p>
        </div>
        <button
          onClick={() => setShowInviteModal(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
        >
          <Plus className="h-4 w-4" /> Invite Team Member
        </button>
      </div>

      {teamMembers.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <Users className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">Your team hasn't been added yet</h3>
            <p className="text-slate-400 max-w-sm mx-auto">Invite project managers, site engineers, and contractors to collaborate on projects.</p>
          </div>
          <button
            onClick={() => setShowInviteModal(true)}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs"
          >
            + Add Team Member
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {teamMembers.map(member => (
            <div key={member.id} className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-3 flex flex-col justify-between">
              <div className="space-y-2">
                <div className="flex items-start justify-between">
                  <div>
                    <h3 className="font-bold text-white text-base">{member.name}</h3>
                    <div className="text-[11px] text-slate-400">{member.email}</div>
                  </div>
                  <button
                    onClick={() => removeTeamMember(member.id)}
                    className="p-1 text-slate-500 hover:text-rose-400 transition"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>

                <div className="flex items-center gap-2">
                  <span className={`px-2 py-0.5 rounded-lg border text-[10px] font-bold uppercase ${getRoleBadge(member.role)}`}>
                    {member.role.replace('_', ' ')}
                  </span>
                  <span className="px-2 py-0.5 rounded-lg bg-slate-800 text-slate-300 text-[10px] font-mono">
                    {member.status}
                  </span>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-800 text-[10px] text-slate-500 flex items-center justify-between">
                <span>Invited {formatDate(member.invited_at)}</span>
                <span>{member.phone || '-'}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Invite Modal */}
      {showInviteModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white">Invite Team Member</h3>
            <form onSubmit={handleInvite} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Full Name *</label>
                <input required placeholder="e.g. David Chen" value={form.name} onChange={e => setForm({...form, name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Email Address *</label>
                <input type="email" required placeholder="engineer@buildsmart.ai" value={form.email} onChange={e => setForm({...form, email: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Role Permission</label>
                  <select value={form.role} onChange={e => setForm({...form, role: e.target.value as RoleType})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    <option value="pm">Project Manager</option>
                    <option value="site_engineer">Site Engineer</option>
                    <option value="contractor">Contractor</option>
                    <option value="worker">Worker</option>
                    <option value="admin">System Admin</option>
                    <option value="builder">Builder / Owner</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Phone Number</label>
                  <input placeholder="+91 98765 00000" value={form.phone} onChange={e => setForm({...form, phone: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowInviteModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Send Invite</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
