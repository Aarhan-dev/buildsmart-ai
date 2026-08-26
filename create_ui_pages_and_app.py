import os
from pathlib import Path

def write(filepath, content):
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"Wrote {filepath}")

# 1. src/pages/AuthLandingPage.tsx
write("frontend/src/pages/AuthLandingPage.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { authService } from '../services/authService';
import { 
  Building2, HardHat, ShieldCheck, Sparkles, ArrowRight, 
  Lock, Mail, User as UserIcon, Eye, EyeOff, CheckCircle2,
  Layers, ShoppingBag, DollarSign, Users, ChevronRight
} from 'lucide-react';

export const AuthLandingPage: React.FC = () => {
  const { setCurrentUser } = useBuilderData();
  const [isSignUp, setIsSignUp] = useState(false);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (isSignUp) {
      if (!fullName.trim()) {
        setError('Please enter your full name');
        return;
      }
      if (password !== confirmPassword) {
        setError('Passwords do not match');
        return;
      }
      if (password.length < 6) {
        setError('Password must be at least 6 characters');
        return;
      }
    }

    setLoading(true);
    try {
      if (isSignUp) {
        const res = await authService.signUp(email, password, fullName);
        if (res.user) setCurrentUser(res.user as any);
      } else {
        const res = await authService.signIn(email, password);
        if (res.user) setCurrentUser(res.user as any);
      }
    } catch (err: any) {
      setError(err.message || 'Authentication failed. Please check your credentials.');
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleAuth = async () => {
    setError('');
    try {
      await authService.signInWithGoogle();
    } catch (err: any) {
      setError(err.message || 'Google OAuth failed');
    }
  };

  const handleDemoLogin = (roleEmail: string, rolePass: string, roleName: string) => {
    setEmail(roleEmail);
    setPassword(rolePass);
    const user = {
      id: `usr_${Date.now()}`,
      email: roleEmail,
      full_name: roleName,
      role: 'builder',
      is_active: true,
      created_at: new Date().toISOString()
    };
    setCurrentUser(user as any);
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col justify-between relative overflow-hidden font-sans">
      {/* Background Decorative Glows */}
      <div className="absolute -top-40 -left-40 w-96 h-96 bg-amber-500/10 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute -bottom-40 -right-40 w-96 h-96 bg-orange-500/10 rounded-full blur-3xl pointer-events-none" />

      {/* Top Navbar */}
      <header className="h-20 border-b border-slate-800/80 px-6 sm:px-12 flex items-center justify-between z-10 backdrop-blur-md">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/20">
            <Building2 className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-lg font-black text-white tracking-tight flex items-center gap-2">
              <span>BuildSmart</span>
              <span className="text-amber-400">AI</span>
              <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 font-mono font-bold">SAAS</span>
            </h1>
            <p className="text-[11px] text-slate-400">Construction & Real-Estate Platform</p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => setIsSignUp(false)}
            className={`px-4 py-2 rounded-xl text-xs font-bold transition ${!isSignUp ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-white'}`}
          >
            Sign In
          </button>
          <button
            onClick={() => setIsSignUp(true)}
            className={`px-4 py-2 rounded-xl text-xs font-bold transition ${isSignUp ? 'bg-amber-500 text-slate-950' : 'bg-slate-800 text-amber-400 hover:bg-slate-700'}`}
          >
            Sign Up Free
          </button>
        </div>
      </header>

      {/* Main Container */}
      <main className="flex-1 max-w-7xl mx-auto px-6 py-10 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center z-10">
        {/* Left Value Proposition */}
        <div className="lg:col-span-7 space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/20 text-amber-300 text-xs font-bold">
            <Sparkles className="h-3.5 w-3.5" /> Built for Indian Builders & Real-Estate Developers
          </div>

          <h2 className="text-3xl sm:text-4xl lg:text-5xl font-black text-white tracking-tight leading-tight">
            Connect what you <span className="text-amber-400">PLAN</span> with what happens on the <span className="text-orange-400">SITE</span>.
          </h2>

          <p className="text-sm text-slate-300 max-w-xl leading-relaxed">
            All-in-one multi-tenant construction management, flat inventory matrix, customer sales agreements, RERA milestones, site labour, and AI computer vision monitoring.
          </p>

          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 pt-2 text-xs">
            <div className="p-3 rounded-2xl bg-slate-900/60 border border-slate-800 space-y-1">
              <Building2 className="h-4 w-4 text-blue-400" />
              <div className="font-bold text-white">Towers & Units</div>
              <div className="text-slate-400 text-[11px]">Bulk generate 1/2/3 BHK flats with carpet areas.</div>
            </div>
            <div className="p-3 rounded-2xl bg-slate-900/60 border border-slate-800 space-y-1">
              <ShoppingBag className="h-4 w-4 text-amber-400" />
              <div className="font-bold text-white">Sales & CRM</div>
              <div className="text-slate-400 text-[11px]">Bookings, token deposits, and UPI/Cheque ledger.</div>
            </div>
            <div className="p-3 rounded-2xl bg-slate-900/60 border border-slate-800 space-y-1">
              <ShieldCheck className="h-4 w-4 text-emerald-400" />
              <div className="font-bold text-white">Site AI & Safety</div>
              <div className="text-slate-400 text-[11px]">Hazard zone raycasting and PPE compliance.</div>
            </div>
          </div>
        </div>

        {/* Right Auth Card */}
        <div className="lg:col-span-5 w-full">
          <div className="rounded-3xl border border-slate-800 bg-slate-900/90 shadow-2xl p-8 backdrop-blur-xl space-y-6">
            <div>
              <h3 className="text-xl font-bold text-white">
                {isSignUp ? 'Create Builder Account' : 'Sign In to Your Workspace'}
              </h3>
              <p className="text-xs text-slate-400 mt-1">
                {isSignUp ? 'Start configuring your construction company and projects' : 'Welcome back! Enter your corporate credentials'}
              </p>
            </div>

            {error && (
              <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-400">
                {error}
              </div>
            )}

            {/* Google OAuth Button */}
            <button
              type="button"
              onClick={handleGoogleAuth}
              className="w-full py-2.5 px-4 rounded-xl bg-slate-950 border border-slate-800 hover:border-slate-700 text-xs font-bold text-slate-200 flex items-center justify-center gap-3 transition hover:bg-slate-800/50"
            >
              <svg className="h-4 w-4" viewBox="0 0 24 24">
                <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
                <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
                <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z" />
                <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z" />
              </svg>
              <span>Continue with Google</span>
            </button>

            <div className="relative flex items-center justify-center">
              <div className="border-t border-slate-800 w-full" />
              <span className="bg-slate-900 px-3 text-[10px] uppercase tracking-wider text-slate-500 font-bold">
                Or with email
              </span>
            </div>

            {/* Email Form */}
            <form onSubmit={handleSubmit} className="space-y-4 text-xs">
              {isSignUp && (
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Full Name *</label>
                  <div className="relative">
                    <UserIcon className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                    <input
                      type="text"
                      required
                      placeholder="Rajesh Singhania"
                      value={fullName}
                      onChange={e => setFullName(e.target.value)}
                      className="w-full pl-9 pr-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
                    />
                  </div>
                </div>
              )}

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Corporate Email Address *</label>
                <div className="relative">
                  <Mail className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                  <input
                    type="email"
                    required
                    placeholder="builder@buildsmart.ai"
                    value={email}
                    onChange={e => setEmail(e.target.value)}
                    className="w-full pl-9 pr-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Password *</label>
                <div className="relative">
                  <Lock className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    placeholder="••••••••"
                    value={password}
                    onChange={e => setPassword(e.target.value)}
                    className="w-full pl-9 pr-10 py-2 rounded-xl bg-slate-950 border border-slate-800 text-slate-100 focus:border-amber-500 focus:outline-none"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-2.5 text-slate-500 hover:text-slate-300"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              {isSignUp && (
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Confirm Password *</label>
                  <div className="relative">
                    <Lock className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                    <input
                      type="password"
                      required
                      placeholder="••••••••"
                      value={confirmPassword}
                      onChange={e => setConfirmPassword(e.target.value)}
                      className="w-full pl-9 pr-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-slate-100 focus:border-amber-500 focus:outline-none"
                    />
                  </div>
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 active:scale-95 transition flex items-center justify-center gap-2 shadow-lg shadow-amber-500/20 disabled:opacity-50 text-xs"
              >
                <span>{loading ? 'Authenticating...' : (isSignUp ? 'Create Account & Continue →' : 'Sign In to Platform →')}</span>
              </button>
            </form>

            <div className="text-center">
              <button
                onClick={() => { setIsSignUp(!isSignUp); setError(''); }}
                className="text-xs text-amber-400 hover:underline"
              >
                {isSignUp ? 'Already have an account? Sign In' : "Don't have an account? Sign Up Free"}
              </button>
            </div>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-900 py-6 text-center text-xs text-slate-600">
        BuildSmart AI • Multi-Tenant Real-Estate SaaS Platform
      </footer>
    </div>
  );
};
''')

# 2. src/pages/TeamManagementPage.tsx
write("frontend/src/pages/TeamManagementPage.tsx", '''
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
''')

# 3. src/pages/CompanyProfileSettingsPage.tsx
write("frontend/src/pages/CompanyProfileSettingsPage.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Building2, Save, Plus, Trash2, ShieldCheck, User } from 'lucide-react';

export const CompanyProfileSettingsPage: React.FC = () => {
  const { company, saveCompanyProfile, budgetCategories, addBudgetCategory, removeBudgetCategory, customProjectFields, customUnitFields, customCustomerFields, addCustomField } = useBuilderData();
  const [form, setForm] = useState(company || {
    name: '',
    company_type: 'Private Limited',
    owner_name: '',
    phone: '',
    email: '',
    office_address: '',
    city: '',
    state: 'Maharashtra',
    gstin: '',
    website: '',
    created_at: new Date().toISOString()
  });

  const [newCat, setNewCat] = useState('');
  const [newCustomField, setNewCustomField] = useState('');
  const [customTarget, setCustomTarget] = useState<'project' | 'unit' | 'customer'>('unit');
  const [savedMsg, setSavedMsg] = useState(false);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    saveCompanyProfile(form);
    setSavedMsg(true);
    setTimeout(() => setSavedMsg(false), 3000);
  };

  const handleAddCat = (e: React.FormEvent) => {
    e.preventDefault();
    if (newCat.trim()) {
      addBudgetCategory(newCat.trim());
      setNewCat('');
    }
  };

  const handleAddCustomField = (e: React.FormEvent) => {
    e.preventDefault();
    if (newCustomField.trim()) {
      addCustomField(customTarget, newCustomField.trim());
      setNewCustomField('');
    }
  };

  return (
    <div className="p-6 space-y-8 max-w-5xl mx-auto text-xs">
      <div className="pb-4 border-b border-slate-800">
        <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
          <Building2 className="h-5 w-5 text-amber-400" />
          Company Profile & Organization Settings
        </h2>
        <p className="text-slate-400">Configure builder corporate details, custom budget categories, and custom fields</p>
      </div>

      {savedMsg && (
        <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 font-bold">
          ✓ Organization settings saved successfully.
        </div>
      )}

      {/* Company Form */}
      <form onSubmit={handleSave} className="rounded-3xl border border-slate-800 bg-slate-900 p-6 space-y-4 shadow-sm">
        <h3 className="text-sm font-bold text-white">Corporate Identity</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-slate-300 font-semibold mb-1">Company / Builder Name</label>
            <input required value={form.name} onChange={e => setForm({...form, name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
          </div>
          <div>
            <label className="block text-slate-300 font-semibold mb-1">Legal Entity Type</label>
            <select value={form.company_type} onChange={e => setForm({...form, company_type: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
              <option value="Private Limited">Private Limited</option>
              <option value="LLP">LLP</option>
              <option value="Partnership">Partnership</option>
              <option value="Proprietorship">Proprietorship</option>
            </select>
          </div>
          <div>
            <label className="block text-slate-300 font-semibold mb-1">Owner / MD Name</label>
            <input required value={form.owner_name} onChange={e => setForm({...form, owner_name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
          </div>
          <div>
            <label className="block text-slate-300 font-semibold mb-1">GSTIN</label>
            <input value={form.gstin || ''} onChange={e => setForm({...form, gstin: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
          </div>
          <div>
            <label className="block text-slate-300 font-semibold mb-1">Phone</label>
            <input value={form.phone} onChange={e => setForm({...form, phone: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
          </div>
          <div>
            <label className="block text-slate-300 font-semibold mb-1">Email</label>
            <input value={form.email} onChange={e => setForm({...form, email: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
          </div>
        </div>

        <div>
          <label className="block text-slate-300 font-semibold mb-1">Office Address</label>
          <input value={form.office_address} onChange={e => setForm({...form, office_address: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
        </div>

        <button
          type="submit"
          className="px-6 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 flex items-center gap-2"
        >
          <Save className="h-4 w-4" /> Save Profile Changes
        </button>
      </form>

      {/* Flexible Budget Categories */}
      <div className="rounded-3xl border border-slate-800 bg-slate-900 p-6 space-y-4">
        <div>
          <h3 className="text-sm font-bold text-white">Custom Financial Budget Categories</h3>
          <p className="text-slate-400">Define custom expenditure classifications for project accounting</p>
        </div>

        <div className="flex flex-wrap gap-2">
          {budgetCategories.map(cat => (
            <span key={cat} className="px-3 py-1.5 rounded-xl bg-slate-950 border border-slate-800 text-slate-200 flex items-center gap-2 font-mono">
              <span>{cat}</span>
              <button onClick={() => removeBudgetCategory(cat)} className="text-slate-500 hover:text-rose-400">×</button>
            </span>
          ))}
        </div>

        <form onSubmit={handleAddCat} className="flex gap-2 max-w-md pt-2">
          <input
            placeholder="e.g. Sanction & Municipal Approvals"
            value={newCat}
            onChange={e => setNewCat(e.target.value)}
            className="flex-1 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
          />
          <button type="submit" className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-amber-400 font-bold">
            + Add Category
          </button>
        </form>
      </div>

      {/* Custom Fields Generator */}
      <div className="rounded-3xl border border-slate-800 bg-slate-900 p-6 space-y-4">
        <div>
          <h3 className="text-sm font-bold text-white">Custom Entity Attributes & Fields</h3>
          <p className="text-slate-400">Attach custom parameters to Projects, Flats, or Customers</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-2">
            <span className="font-bold text-amber-400">Project Fields</span>
            <div className="space-y-1">
              {customProjectFields.map(f => (
                <div key={f} className="text-slate-300">• {f}</div>
              ))}
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-2">
            <span className="font-bold text-blue-400">Unit / Flat Fields</span>
            <div className="space-y-1">
              {customUnitFields.map(f => (
                <div key={f} className="text-slate-300">• {f}</div>
              ))}
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-2">
            <span className="font-bold text-emerald-400">Customer Fields</span>
            <div className="space-y-1">
              {customCustomerFields.map(f => (
                <div key={f} className="text-slate-300">• {f}</div>
              ))}
            </div>
          </div>
        </div>

        <form onSubmit={handleAddCustomField} className="flex gap-2 max-w-md pt-2">
          <select value={customTarget} onChange={e => setCustomTarget(e.target.value as any)} className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
            <option value="unit">Flat / Unit</option>
            <option value="project">Project</option>
            <option value="customer">Customer</option>
          </select>
          <input
            placeholder="Field name (e.g. Vaastu Score)..."
            value={newCustomField}
            onChange={e => setNewCustomField(e.target.value)}
            className="flex-1 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
          />
          <button type="submit" className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-amber-400 font-bold">
            + Add Field
          </button>
        </form>
      </div>
    </div>
  );
};
''')

# 4. src/components/layout/Navbar.tsx
write("frontend/src/components/layout/Navbar.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { 
  Building2, Search, Sparkles, Plus, FolderKanban, 
  Layers, CheckCircle2, ChevronDown, User, LogOut, Settings, Users
} from 'lucide-react';
import { formatINR } from '../../utils/formatters';

interface NavbarProps {
  onOpenSearch: () => void;
  onOpenAssistant: () => void;
  onOpenCreateProject: () => void;
  onOpenWizard: () => void;
  onNavigate: (tab: string) => void;
}

export const Navbar: React.FC<NavbarProps> = ({ 
  onOpenSearch, 
  onOpenAssistant, 
  onOpenCreateProject,
  onOpenWizard,
  onNavigate
}) => {
  const { company, currentUser, logout, projects, selectedProject, setSelectedProject } = useBuilderData();
  const [showProfileMenu, setShowProfileMenu] = useState(false);

  return (
    <header className="h-16 border-b border-slate-800 bg-slate-950/80 backdrop-blur-md px-6 flex items-center justify-between sticky top-0 z-30">
      {/* Left: Company & Project Selector */}
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2.5 cursor-pointer" onClick={() => onNavigate('dashboard')}>
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/20">
            <Building2 className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-sm font-black text-white tracking-tight leading-tight flex items-center gap-1.5">
              <span>{company?.name || 'BuildSmart'}</span>
              <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-400 font-bold font-mono">PRO</span>
            </h1>
            <p className="text-[10px] text-slate-400">Construction & Real-Estate Platform</p>
          </div>
        </div>

        {/* Project Selector Dropdown */}
        {projects.length > 0 && (
          <div className="hidden md:flex items-center gap-2 pl-4 border-l border-slate-800">
            <FolderKanban className="h-4 w-4 text-amber-400" />
            <select
              value={selectedProject?.id || ''}
              onChange={(e) => {
                const p = projects.find(proj => proj.id === e.target.value);
                setSelectedProject(p || null);
              }}
              className="bg-slate-900 border border-slate-800 rounded-xl px-3 py-1.5 text-xs font-bold text-slate-200 focus:border-amber-500 focus:outline-none cursor-pointer max-w-[220px] truncate"
            >
              {projects.map(p => (
                <option key={p.id} value={p.id}>{p.name} ({p.project_code})</option>
              ))}
            </select>

            {selectedProject && (
              <button
                onClick={onOpenWizard}
                className="px-2.5 py-1 rounded-lg bg-slate-900 hover:bg-slate-800 text-[11px] font-bold text-amber-400 border border-slate-800 flex items-center gap-1"
                title="Open Setup Wizard"
              >
                <span>Wizard ({selectedProject.setup_completed_steps || 1}/9)</span>
              </button>
            )}
          </div>
        )}
      </div>

      {/* Right: Actions */}
      <div className="flex items-center gap-3 text-xs">
        {/* Search */}
        <button
          onClick={onOpenSearch}
          className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-slate-400 hover:text-slate-200 border border-slate-800 transition"
        >
          <Search className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">Search records...</span>
          <kbd className="hidden sm:inline-block px-1.5 py-0.5 rounded bg-slate-950 border border-slate-800 text-[10px] font-mono text-slate-500">⌘K</kbd>
        </button>

        {/* Create Project CTA */}
        <button
          onClick={onOpenCreateProject}
          className="hidden sm:flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-amber-400 font-bold border border-slate-800 transition"
        >
          <Plus className="h-3.5 w-3.5" />
          <span>New Project</span>
        </button>

        {/* AI Assistant Button */}
        <button
          onClick={onOpenAssistant}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/20 hover:brightness-110 active:scale-95 transition"
        >
          <Sparkles className="h-3.5 w-3.5" />
          <span>AI Assistant</span>
        </button>

        {/* User Profile Dropdown */}
        <div className="relative">
          <button
            onClick={() => setShowProfileMenu(!showProfileMenu)}
            className="flex items-center gap-2 p-1.5 rounded-xl bg-slate-900 border border-slate-800 hover:border-slate-700 transition text-slate-200"
          >
            <div className="h-7 w-7 rounded-lg bg-amber-500/20 text-amber-400 font-bold flex items-center justify-center">
              <User className="h-4 w-4" />
            </div>
            <ChevronDown className="h-3.5 w-3.5 text-slate-500" />
          </button>

          {showProfileMenu && (
            <div className="absolute right-0 mt-2 w-56 rounded-2xl border border-slate-800 bg-slate-900 shadow-2xl p-2 z-50 space-y-1 text-xs">
              <div className="px-3 py-2 border-b border-slate-800">
                <div className="font-bold text-white truncate">{currentUser?.full_name || 'Builder Admin'}</div>
                <div className="text-[10px] text-slate-400 truncate">{currentUser?.email || 'admin@buildsmart.ai'}</div>
              </div>
              <button
                onClick={() => { onNavigate('team'); setShowProfileMenu(false); }}
                className="w-full text-left px-3 py-2 rounded-xl hover:bg-slate-800 text-slate-200 flex items-center gap-2"
              >
                <Users className="h-3.5 w-3.5 text-amber-400" /> Team & Permissions
              </button>
              <button
                onClick={() => { onNavigate('company-settings'); setShowProfileMenu(false); }}
                className="w-full text-left px-3 py-2 rounded-xl hover:bg-slate-800 text-slate-200 flex items-center gap-2"
              >
                <Settings className="h-3.5 w-3.5 text-blue-400" /> Company Settings
              </button>
              <button
                onClick={() => { logout(); setShowProfileMenu(false); }}
                className="w-full text-left px-3 py-2 rounded-xl hover:bg-rose-500/10 text-rose-400 flex items-center gap-2"
              >
                <LogOut className="h-3.5 w-3.5" /> Log Out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};
''')

# 5. src/components/layout/Sidebar.tsx
write("frontend/src/components/layout/Sidebar.tsx", '''
import React from 'react';
import { 
  LayoutDashboard, Building, Building2, ShoppingBag, 
  HardHat, Layers, Users, DollarSign, Calendar, 
  Video, ShieldAlert, Sparkles, Printer, FolderKanban,
  Settings, UserCheck
} from 'lucide-react';

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ activeTab, setActiveTab }) => {
  const menuItems = [
    { id: 'dashboard', label: 'Executive Dashboard', icon: LayoutDashboard },
    { id: 'projects', label: 'Projects Hub', icon: FolderKanban },
    { id: 'towers', label: 'Towers & Floors', icon: Building },
    { id: 'inventory', label: 'Flats & Unit Matrix', icon: Building2 },
    { id: 'sales', label: 'Sales & Customers', icon: ShoppingBag },
    { id: 'tasks', label: 'Tasks & Milestones', icon: HardHat },
    { id: 'materials', label: 'Materials & Stock', icon: Layers },
    { id: 'workforce', label: 'Workforce Roster', icon: Users },
    { id: 'stakeholders', label: 'Contractors & Vendors', icon: Users },
    { id: 'finance', label: 'Project Finance', icon: DollarSign },
    { id: 'daily-reports', label: 'Daily Site Logs', icon: Calendar },
    { id: 'cameras', label: 'Site AI Cameras', icon: Video },
    { id: 'safety', label: 'Safety & Incidents', icon: ShieldAlert },
    { id: 'ai-insights', label: 'AI Intelligence', icon: Sparkles },
    { id: 'reports', label: 'Export / Print Audit', icon: Printer },
  ];

  const adminItems = [
    { id: 'team', label: 'Team & RBAC', icon: UserCheck },
    { id: 'company-settings', label: 'Company Settings', icon: Settings },
  ];

  return (
    <aside className="w-64 border-r border-slate-800 bg-slate-950 flex flex-col justify-between shrink-0 select-none">
      <div className="p-3 space-y-4 overflow-y-auto">
        <div className="space-y-1">
          <div className="px-3 py-1 text-[10px] font-bold text-slate-400 uppercase tracking-wider">
            Operations & Inventory
          </div>
          {menuItems.map(item => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-semibold transition ${
                  isActive
                    ? 'bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/10'
                    : 'text-slate-400 hover:text-slate-100 hover:bg-slate-900'
                }`}
              >
                <Icon className={`h-4 w-4 ${isActive ? 'text-slate-950' : 'text-slate-400'}`} />
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </div>

        <div className="space-y-1 pt-2 border-t border-slate-900">
          <div className="px-3 py-1 text-[10px] font-bold text-slate-400 uppercase tracking-wider">
            Organization & Admin
          </div>
          {adminItems.map(item => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-semibold transition ${
                  isActive
                    ? 'bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/10'
                    : 'text-slate-400 hover:text-slate-100 hover:bg-slate-900'
                }`}
              >
                <Icon className={`h-4 w-4 ${isActive ? 'text-slate-950' : 'text-slate-400'}`} />
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Footer Info */}
      <div className="p-4 border-t border-slate-800/80 bg-slate-950 text-[10px] text-slate-400">
        <div className="font-bold text-slate-300">BuildSmart AI Platform</div>
        <div>Indian Builder Edition • v2.0 Multi-Tenant</div>
      </div>
    </aside>
  );
};
''')

# 6. src/App.tsx
write("frontend/src/App.tsx", '''
import React, { useState, useEffect } from 'react';
import { BuilderDataProvider, useBuilderData } from './context/BuilderDataContext';
import { Navbar } from './components/layout/Navbar';
import { Sidebar } from './components/layout/Sidebar';
import { GlobalSearchModal } from './components/common/GlobalSearchModal';
import { AIAssistantDrawer } from './components/ai/AIAssistantDrawer';
import { CompanySetupModal } from './components/onboarding/CompanySetupModal';
import { CreateFirstProjectModal } from './components/onboarding/CreateFirstProjectModal';
import { ProjectWizardModal } from './components/onboarding/ProjectWizardModal';

// Pages
import { AuthLandingPage } from './pages/AuthLandingPage';
import { Dashboard } from './pages/Dashboard';
import { ProjectsPage } from './pages/Projects';
import { TowersPage } from './pages/TowersPage';
import { UnitInventoryPage } from './pages/UnitInventoryPage';
import { SalesCustomersPage } from './pages/SalesCustomersPage';
import { Tasks } from './pages/Tasks';
import { Materials } from './pages/Materials';
import { Workforce } from './pages/Workforce';
import { Stakeholders } from './pages/Stakeholders';
import { Finance } from './pages/Finance';
import { DailyReports } from './pages/DailyReports';
import { CameraHub } from './pages/CameraHub';
import { SafetyDashboard } from './pages/SafetyDashboard';
import { AIInsightsPage } from './pages/AIInsightsPage';
import { ReportsExport } from './pages/ReportsExport';
import { TeamManagementPage } from './pages/TeamManagementPage';
import { CompanyProfileSettingsPage } from './pages/CompanyProfileSettingsPage';

const MainAppContent: React.FC = () => {
  const { currentUser, company, projects } = useBuilderData();
  const [activeTab, setActiveTab] = useState('dashboard');
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [isAssistantOpen, setIsAssistantOpen] = useState(false);
  const [isCreateProjectOpen, setIsCreateProjectOpen] = useState(false);
  const [isWizardOpen, setIsWizardOpen] = useState(false);

  // Keyboard shortcut for Cmd+K
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        setIsSearchOpen(prev => !prev);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  // 1. If not authenticated, show landing / auth page
  if (!currentUser) {
    return <AuthLandingPage />;
  }

  // 2. If authenticated but company profile not created yet, show onboarding
  if (!company) {
    return (
      <CompanySetupModal
        isOpen={true}
        onComplete={() => {}}
      />
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans antialiased">
      {/* Top Navigation */}
      <Navbar
        onOpenSearch={() => setIsSearchOpen(true)}
        onOpenAssistant={() => setIsAssistantOpen(true)}
        onOpenCreateProject={() => setIsCreateProjectOpen(true)}
        onOpenWizard={() => setIsWizardOpen(true)}
        onNavigate={setActiveTab}
      />

      {/* Main Workspace */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Sidebar */}
        <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />

        {/* Content View */}
        <main className="flex-1 overflow-y-auto bg-slate-950">
          {activeTab === 'dashboard' && (
            <Dashboard
              onNavigate={setActiveTab}
              onOpenCreateProject={() => setIsCreateProjectOpen(true)}
              onOpenAssistant={() => setIsAssistantOpen(true)}
            />
          )}
          {activeTab === 'projects' && (
            <ProjectsPage
              onOpenCreateModal={() => setIsCreateProjectOpen(true)}
              onOpenWizard={() => setIsWizardOpen(true)}
              onSelectProject={setActiveTab}
            />
          )}
          {activeTab === 'towers' && <TowersPage />}
          {activeTab === 'inventory' && <UnitInventoryPage />}
          {activeTab === 'sales' && <SalesCustomersPage />}
          {activeTab === 'tasks' && <Tasks />}
          {activeTab === 'materials' && <Materials />}
          {activeTab === 'workforce' && <Workforce />}
          {activeTab === 'stakeholders' && <Stakeholders />}
          {activeTab === 'finance' && <Finance />}
          {activeTab === 'daily-reports' && <DailyReports />}
          {activeTab === 'cameras' && <CameraHub />}
          {activeTab === 'safety' && <SafetyDashboard />}
          {activeTab === 'ai-insights' && <AIInsightsPage />}
          {activeTab === 'reports' && <ReportsExport />}
          {activeTab === 'team' && <TeamManagementPage />}
          {activeTab === 'company-settings' && <CompanyProfileSettingsPage />}
        </main>
      </div>

      {/* Global Search Modal */}
      <GlobalSearchModal
        isOpen={isSearchOpen}
        onClose={() => setIsSearchOpen(false)}
        onNavigate={setActiveTab}
      />

      {/* AI Assistant Drawer */}
      <AIAssistantDrawer
        isOpen={isAssistantOpen}
        onClose={() => setIsAssistantOpen(false)}
      />

      {/* Create Project Modal */}
      <CreateFirstProjectModal
        isOpen={isCreateProjectOpen}
        onClose={() => setIsCreateProjectOpen(false)}
        onProjectCreated={() => {
          setIsCreateProjectOpen(false);
          setIsWizardOpen(true);
        }}
      />

      {/* 9-Step Project Wizard Modal */}
      <ProjectWizardModal
        isOpen={isWizardOpen}
        onClose={() => setIsWizardOpen(false)}
      />
    </div>
  );
};

export function App() {
  return (
    <BuilderDataProvider>
      <MainAppContent />
    </BuilderDataProvider>
  );
}

export default App;
''')

print("Step 3: Created AuthLandingPage, TeamManagementPage, CompanySettings, and App.tsx.")
