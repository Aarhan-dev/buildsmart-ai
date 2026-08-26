import os
from pathlib import Path

def write(filepath, content):
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"Wrote {filepath}")

# 1. AuthLandingPage.tsx - Clean normal authenticator with NO Google OAuth
write("frontend/src/pages/AuthLandingPage.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { authService } from '../services/authService';
import { 
  Building2, Lock, Mail, User as UserIcon, Eye, EyeOff,
  Sparkles, CheckCircle2, ShoppingBag, ShieldCheck, ArrowRight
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

    const cleanEmail = email.trim().toLowerCase();
    if (!cleanEmail) {
      setError('Please enter your email address');
      return;
    }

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
        setError('Password must be at least 6 characters long');
        return;
      }
    }

    setLoading(true);
    try {
      if (isSignUp) {
        const res = await authService.signUp(cleanEmail, password, fullName);
        if (res.user) {
          setCurrentUser(res.user);
        }
      } else {
        const res = await authService.signIn(cleanEmail, password);
        if (res.user) {
          setCurrentUser(res.user);
        }
      }
    } catch (err: any) {
      setError(err.message || 'Authentication failed. Please verify your credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col justify-between relative overflow-hidden font-sans">
      {/* Background Glows */}
      <div className="absolute -top-40 -left-40 w-96 h-96 bg-amber-500/10 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute -bottom-40 -right-40 w-96 h-96 bg-orange-500/10 rounded-full blur-3xl pointer-events-none" />

      {/* Top Header */}
      <header className="h-20 border-b border-slate-800/80 px-6 sm:px-12 flex items-center justify-between z-10 backdrop-blur-md">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/20">
            <Building2 className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-lg font-black text-white tracking-tight flex items-center gap-2">
              <span>BuildSmart</span>
              <span className="text-amber-400">AI</span>
              <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 font-mono font-bold">PRO</span>
            </h1>
            <p className="text-[11px] text-slate-400">Construction Management & Real-Estate Platform</p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => { setIsSignUp(false); setError(''); }}
            className={`px-4 py-2 rounded-xl text-xs font-bold transition ${!isSignUp ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-white'}`}
          >
            Sign In
          </button>
          <button
            onClick={() => { setIsSignUp(true); setError(''); }}
            className={`px-4 py-2 rounded-xl text-xs font-bold transition ${isSignUp ? 'bg-amber-500 text-slate-950' : 'bg-slate-800 text-amber-400 hover:bg-slate-700'}`}
          >
            Sign Up Free
          </button>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-7xl mx-auto px-6 py-10 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center z-10">
        {/* Left Hero */}
        <div className="lg:col-span-7 space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/20 text-amber-300 text-xs font-bold">
            <Sparkles className="h-3.5 w-3.5" /> Built for Indian Real Estate Builders & Contractors
          </div>

          <h2 className="text-3xl sm:text-4xl lg:text-5xl font-black text-white tracking-tight leading-tight">
            Connect what you <span className="text-amber-400">PLAN</span> with what happens on the <span className="text-orange-400">SITE</span>.
          </h2>

          <p className="text-sm text-slate-300 max-w-xl leading-relaxed">
            All-in-one multi-tenant construction management, flat inventory matrix, customer sales agreements, RERA milestones, site labour, material stock, and document archives.
          </p>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2 text-xs">
            <div className="p-3.5 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-1">
              <Building2 className="h-4 w-4 text-blue-400" />
              <div className="font-bold text-white">Towers & Units</div>
              <div className="text-slate-400 text-[11px]">Bulk generate 1/2/3 BHK flats with carpet areas and base prices.</div>
            </div>
            <div className="p-3.5 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-1">
              <ShoppingBag className="h-4 w-4 text-amber-400" />
              <div className="font-bold text-white">Sales & CRM</div>
              <div className="text-slate-400 text-[11px]">Bookings, token deposits, and UPI/Bank/Cheque ledger.</div>
            </div>
            <div className="p-3.5 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-1">
              <ShieldCheck className="h-4 w-4 text-emerald-400" />
              <div className="font-bold text-white">Documents & Safety</div>
              <div className="text-slate-400 text-[11px]">Architectural CAD plans, RERA approvals, and site logs.</div>
            </div>
          </div>
        </div>

        {/* Right Auth Card */}
        <div className="lg:col-span-5 w-full">
          <div className="rounded-3xl border border-slate-800 bg-slate-900/90 shadow-2xl p-8 backdrop-blur-xl space-y-6">
            <div>
              <h3 className="text-xl font-bold text-white">
                {isSignUp ? 'Create New Builder Account' : 'Sign In to Your Workspace'}
              </h3>
              <p className="text-xs text-slate-400 mt-1">
                {isSignUp 
                  ? 'Set up your new company profile and manage your own construction projects' 
                  : 'Welcome back! Enter your email and password to resume your workspace'}
              </p>
            </div>

            {error && (
              <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-400 flex items-start gap-2">
                <span>⚠</span>
                <span>{error}</span>
              </div>
            )}

            {/* Email / Password Form */}
            <form onSubmit={handleSubmit} className="space-y-4 text-xs">
              {isSignUp && (
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Full Name *</label>
                  <div className="relative">
                    <UserIcon className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                    <input
                      type="text"
                      required
                      placeholder="e.g. Rajesh Singhania"
                      value={fullName}
                      onChange={e => setFullName(e.target.value)}
                      className="w-full pl-9 pr-3 py-2.5 rounded-xl bg-slate-950 border border-slate-800 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none text-xs"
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
                    placeholder="builder@yourcompany.com"
                    value={email}
                    onChange={e => setEmail(e.target.value)}
                    className="w-full pl-9 pr-3 py-2.5 rounded-xl bg-slate-950 border border-slate-800 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none text-xs"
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
                    className="w-full pl-9 pr-10 py-2.5 rounded-xl bg-slate-950 border border-slate-800 text-slate-100 focus:border-amber-500 focus:outline-none text-xs"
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
                      className="w-full pl-9 pr-3 py-2.5 rounded-xl bg-slate-950 border border-slate-800 text-slate-100 focus:border-amber-500 focus:outline-none text-xs"
                    />
                  </div>
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full py-3 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 active:scale-95 transition flex items-center justify-center gap-2 shadow-lg shadow-amber-500/20 disabled:opacity-50 text-xs mt-2"
              >
                <span>{loading ? 'Authenticating...' : (isSignUp ? 'Create Account & Start Setup →' : 'Sign In to Workspace →')}</span>
              </button>
            </form>

            <div className="text-center pt-2 border-t border-slate-800">
              <button
                onClick={() => { setIsSignUp(!isSignUp); setError(''); }}
                className="text-xs text-amber-400 hover:underline font-semibold"
              >
                {isSignUp ? 'Already registered? Click here to Sign In' : "New builder? Click here to Sign Up Free"}
              </button>
            </div>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-900 py-4 text-center text-xs text-slate-500">
        BuildSmart AI • Multi-Tenant Real-Estate SaaS Platform
      </footer>
    </div>
  );
};
''')

# 2. Documents.tsx - Upgraded with interactive file upload & category tabs
write("frontend/src/pages/Documents.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { DocumentItem } from '../types';
import { FileText, Plus, Download, Trash2, Folder, Upload, Eye, FileSpreadsheet, FileCheck, Image as ImageIcon } from 'lucide-react';
import { formatDate } from '../utils/formatters';

export const Documents: React.FC = () => {
  const { selectedProject, documents, addDocument, deleteDocument } = useBuilderData();
  const [showModal, setShowModal] = useState(false);
  const [selectedCategory, setSelectedCategory] = useState<string>('all');

  const [form, setForm] = useState({
    title: '',
    category: 'plans' as any,
    file_type: 'PDF',
    file_size: '2.4 MB',
    file_url: '',
    uploaded_by: 'Project Head'
  });

  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  if (!selectedProject) {
    return (
      <div className="p-12 text-center text-slate-400 space-y-2">
        <Folder className="h-10 w-10 mx-auto text-slate-600" />
        <h3 className="font-bold text-white">No Project Selected</h3>
        <p className="text-xs">Please select or create a project from the top bar first to view and upload documents.</p>
      </div>
    );
  }

  const projectDocs = documents.filter(d => d.project_id === selectedProject.id);
  const filteredDocs = selectedCategory === 'all' 
    ? projectDocs 
    : projectDocs.filter(d => d.category === selectedCategory);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setSelectedFile(file);
      const ext = file.name.split('.').pop()?.toUpperCase() || 'FILE';
      const sizeMB = (file.size / (1024 * 1024)).toFixed(1) + ' MB';
      setForm(prev => ({
        ...prev,
        title: prev.title || file.name.replace(/\.[^/.]+$/, ''),
        file_type: ext,
        file_size: sizeMB,
        file_url: URL.createObjectURL(file)
      }));
    }
  };

  const handleAdd = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.title.trim()) return;

    addDocument({
      project_id: selectedProject.id,
      title: form.title.trim(),
      category: form.category,
      file_url: form.file_url || '#',
      file_type: form.file_type || 'PDF',
      file_size: form.file_size || '1.8 MB',
      uploaded_by: form.uploaded_by || 'Site Engineer'
    });

    setShowModal(false);
    setForm({
      title: '',
      category: 'plans',
      file_type: 'PDF',
      file_size: '2.4 MB',
      file_url: '',
      uploaded_by: 'Project Head'
    });
    setSelectedFile(null);
  };

  const getCategoryIcon = (cat: string) => {
    switch (cat) {
      case 'plans': return <Folder className="h-5 w-5 text-blue-400" />;
      case 'permits': return <FileCheck className="h-5 w-5 text-emerald-400" />;
      case 'contracts': return <FileSpreadsheet className="h-5 w-5 text-purple-400" />;
      case 'certificates': return <FileText className="h-5 w-5 text-amber-400" />;
      default: return <FileText className="h-5 w-5 text-slate-400" />;
    }
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <FileText className="h-5 w-5 text-amber-400" />
            Project Documents, Drawings & Plans
          </h2>
          <p className="text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Structural blueprints, municipal NOCs, RERA permits, and contractor agreements
          </p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
        >
          <Upload className="h-4 w-4" /> Upload Document
        </button>
      </div>

      {/* Category Tabs */}
      <div className="flex flex-wrap gap-2">
        {[
          { id: 'all', label: `All Documents (${projectDocs.length})` },
          { id: 'plans', label: 'Architectural Plans' },
          { id: 'permits', label: 'RERA & Permits' },
          { id: 'contracts', label: 'Trade Contracts' },
          { id: 'certificates', label: 'QC Certificates' },
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setSelectedCategory(tab.id)}
            className={`px-3 py-1.5 rounded-xl font-bold transition text-xs ${
              selectedCategory === tab.id
                ? 'bg-amber-500 text-slate-950'
                : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Empty State vs Document Grid */}
      {filteredDocs.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <FileText className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No documents uploaded yet</h3>
            <p className="text-slate-400 max-w-sm mx-auto">
              Upload architectural CAD plans, RERA approvals, municipal NOCs, and trade contracts to keep your site compliant.
            </p>
          </div>
          <button
            onClick={() => setShowModal(true)}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs"
          >
            + Upload First Document
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredDocs.map(doc => (
            <div key={doc.id} className="p-5 rounded-2xl border border-slate-800 bg-slate-900 hover:border-slate-700 transition space-y-3 flex flex-col justify-between">
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-start gap-3">
                    <div className="p-2.5 rounded-xl bg-slate-950 border border-slate-800 shrink-0">
                      {getCategoryIcon(doc.category)}
                    </div>
                    <div>
                      <h4 className="font-bold text-white text-sm line-clamp-1">{doc.title}</h4>
                      <div className="text-[11px] text-slate-400 uppercase font-mono mt-0.5">
                        {doc.category} • {doc.file_type} ({doc.file_size})
                      </div>
                    </div>
                  </div>
                  <button
                    onClick={() => deleteDocument(doc.id)}
                    className="p-1 text-slate-500 hover:text-rose-400 transition shrink-0"
                    title="Delete"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-800 text-[10px] text-slate-400 flex items-center justify-between">
                <span>By: {doc.uploaded_by || 'Admin'}</span>
                <span>{formatDate(doc.created_at)}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Upload Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <Upload className="h-4 w-4 text-amber-400" />
                Upload Project Document
              </h3>
              <button onClick={() => setShowModal(false)} className="text-slate-500 hover:text-white">✕</button>
            </div>

            <form onSubmit={handleAdd} className="space-y-3">
              {/* File Input Area */}
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Select File</label>
                <label className="border-2 border-dashed border-slate-700 hover:border-amber-500/50 rounded-2xl p-4 flex flex-col items-center justify-center cursor-pointer bg-slate-950 transition">
                  <Upload className="h-6 w-6 text-amber-400 mb-1" />
                  <span className="text-slate-300 font-semibold">
                    {selectedFile ? selectedFile.name : 'Click to select file (PDF, DWG, DOCX, PNG)'}
                  </span>
                  <span className="text-[10px] text-slate-500 mt-0.5">Max size 25MB</span>
                  <input type="file" onChange={handleFileChange} className="hidden" />
                </label>
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Document Title *</label>
                <input
                  required
                  placeholder="e.g. Tower A Structural Drawing Rev 3"
                  value={form.title}
                  onChange={e => setForm({...form, title: e.target.value})}
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 focus:border-amber-500 focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Category</label>
                  <select
                    value={form.category}
                    onChange={e => setForm({...form, category: e.target.value as any})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                  >
                    <option value="plans">Architectural & Structural Plans</option>
                    <option value="permits">Municipal & RERA Permits</option>
                    <option value="contracts">Trade & Vendor Contracts</option>
                    <option value="certificates">Material QC Certificates</option>
                  </select>
                </div>

                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Uploaded By</label>
                  <input
                    placeholder="e.g. Chief Architect"
                    value={form.uploaded_by}
                    onChange={e => setForm({...form, uploaded_by: e.target.value})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 hover:bg-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110"
                >
                  Save Document
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
''')

# 3. Finance.tsx - Enhanced with full budget editing freedom & custom categories
write("frontend/src/pages/Finance.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Expense } from '../types';
import { DollarSign, Plus, Edit2, Trash2, PieChart, TrendingUp, CheckCircle2, Layers } from 'lucide-react';
import { formatINR, formatDate } from '../utils/formatters';

export const Finance: React.FC = () => {
  const { 
    selectedProject, updateProject, expenses, addExpense, deleteExpense,
    budgetCategories, addBudgetCategory, removeBudgetCategory 
  } = useBuilderData();

  const [showAddModal, setShowAddModal] = useState(false);
  const [showBudgetModal, setShowBudgetModal] = useState(false);
  const [newBudgetVal, setNewBudgetVal] = useState(selectedProject?.budget || 10000000);
  const [newCatName, setNewCatName] = useState('');

  const [form, setForm] = useState({
    amount: 150000,
    category: budgetCategories[0] || 'Civil Construction',
    date: new Date().toISOString().split('T')[0],
    description: '',
    payment_status: 'paid' as 'paid' | 'pending' | 'overdue',
    invoice_ref: ''
  });

  if (!selectedProject) {
    return (
      <div className="p-12 text-center text-slate-400 space-y-2">
        <DollarSign className="h-10 w-10 mx-auto text-slate-600" />
        <h3 className="font-bold text-white">No Project Selected</h3>
        <p className="text-xs">Please select or create a project from the top bar first to view and manage financials.</p>
      </div>
    );
  }

  const projectExpenses = expenses.filter(e => e.project_id === selectedProject.id);
  const totalSpent = projectExpenses.reduce((s, e) => s + (e.amount || 0), 0);
  const remaining = Math.max(0, (selectedProject.budget || 0) - totalSpent);
  const burnRatePct = selectedProject.budget > 0 ? Math.round((totalSpent / selectedProject.budget) * 100) : 0;

  const handleCreateExpense = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.description.trim() || !form.amount) return;
    addExpense({
      project_id: selectedProject.id,
      amount: Number(form.amount),
      category: form.category as any,
      date: form.date,
      description: form.description.trim(),
      payment_status: form.payment_status,
      invoice_ref: form.invoice_ref.trim()
    });
    setShowAddModal(false);
    setForm({
      amount: 150000,
      category: budgetCategories[0] || 'Civil Construction',
      date: new Date().toISOString().split('T')[0],
      description: '',
      payment_status: 'paid',
      invoice_ref: ''
    });
  };

  const handleUpdateBudget = (e: React.FormEvent) => {
    e.preventDefault();
    updateProject(selectedProject.id, { budget: Number(newBudgetVal) });
    setShowBudgetModal(false);
  };

  const handleAddCategory = (e: React.FormEvent) => {
    e.preventDefault();
    if (newCatName.trim()) {
      addBudgetCategory(newCatName.trim());
      setNewCatName('');
    }
  };

  // Group expenses by category
  const categoryBreakdown: Record<string, number> = {};
  projectExpenses.forEach(exp => {
    categoryBreakdown[exp.category] = (categoryBreakdown[exp.category] || 0) + exp.amount;
  });

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <DollarSign className="h-5 w-5 text-emerald-400" />
            Project Financials & Flexible Budget Control
          </h2>
          <p className="text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Track baseline capital, custom categories, trade disbursements, and vendor payments
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => { setNewBudgetVal(selectedProject.budget); setShowBudgetModal(true); }}
            className="px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-200 font-bold hover:bg-slate-800 flex items-center gap-1.5"
          >
            <Edit2 className="h-3.5 w-3.5 text-amber-400" /> Edit Baseline Budget
          </button>
          <button
            onClick={() => setShowAddModal(true)}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
          >
            <Plus className="h-4 w-4" /> Add Expense
          </button>
        </div>
      </div>

      {/* Financial Overview Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-1">
          <div className="flex items-center justify-between text-slate-400 font-semibold">
            <span>Project Baseline Budget</span>
            <button onClick={() => setShowBudgetModal(true)} className="text-amber-400 hover:underline text-[11px]">Edit</button>
          </div>
          <div className="text-2xl font-black text-white">{formatINR(selectedProject.budget || 0)}</div>
          <div className="text-[11px] text-slate-400">Target capital ceiling</div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-1">
          <span className="text-slate-400 font-semibold">Total Expenses Spent</span>
          <div className="text-2xl font-black text-amber-400">{formatINR(totalSpent)}</div>
          <div className="text-[11px] text-slate-400">Utilization: <strong className="text-amber-400">{burnRatePct}%</strong></div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-1">
          <span className="text-slate-400 font-semibold">Remaining Funds</span>
          <div className="text-2xl font-black text-emerald-400">{formatINR(remaining)}</div>
          <div className="text-[11px] text-slate-400">Available capital surplus</div>
        </div>
      </div>

      {/* Customizable Budget Categories Section */}
      <div className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-800 pb-3">
          <div>
            <h3 className="font-bold text-white text-sm flex items-center gap-2">
              <Layers className="h-4 w-4 text-amber-400" />
              Custom Expenditure Categories ({budgetCategories.length})
            </h3>
            <p className="text-slate-400 text-[11px]">Add, customize or remove budget classifications per your builder accounting</p>
          </div>
          <form onSubmit={handleAddCategory} className="flex gap-2">
            <input
              placeholder="New Category (e.g. Land Acquisition)..."
              value={newCatName}
              onChange={e => setNewCatName(e.target.value)}
              className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100"
            />
            <button type="submit" className="px-3 py-1.5 rounded-xl bg-slate-800 text-amber-400 font-bold hover:bg-slate-700">
              + Add
            </button>
          </form>
        </div>

        <div className="flex flex-wrap gap-2 pt-1">
          {budgetCategories.map(cat => {
            const catSpent = categoryBreakdown[cat] || 0;
            return (
              <div key={cat} className="px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-slate-200 flex items-center gap-3">
                <div>
                  <div className="font-bold text-white">{cat}</div>
                  <div className="text-[10px] text-slate-400">Spent: <span className="text-amber-400 font-mono">{formatINR(catSpent)}</span></div>
                </div>
                <button
                  onClick={() => removeBudgetCategory(cat)}
                  className="text-slate-600 hover:text-rose-400 text-sm font-bold pl-1"
                  title="Remove category"
                >
                  ✕
                </button>
              </div>
            );
          })}
        </div>
      </div>

      {/* Expenses Ledger */}
      {projectExpenses.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <DollarSign className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No expenses recorded yet</h3>
            <p className="text-slate-400 max-w-sm mx-auto">
              Record material purchases, contractor milestone payments, equipment rentals, and transport costs.
            </p>
          </div>
          <button onClick={() => setShowAddModal(true)} className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs">
            + Record First Expense
          </button>
        </div>
      ) : (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 overflow-hidden">
          <div className="p-4 border-b border-slate-800 font-bold text-white flex items-center justify-between">
            <span>Expense Transactions Ledger ({projectExpenses.length})</span>
            <span className="font-mono text-amber-400">Total Spent: {formatINR(totalSpent)}</span>
          </div>
          <div className="divide-y divide-slate-800">
            {projectExpenses.map(exp => (
              <div key={exp.id} className="p-4 flex items-center justify-between hover:bg-slate-800/30 transition">
                <div className="space-y-1">
                  <div className="font-bold text-white text-sm">{exp.description}</div>
                  <div className="text-[11px] text-slate-400 flex items-center gap-2">
                    <span className="px-2 py-0.5 rounded-lg bg-slate-950 border border-slate-800 text-amber-400 font-mono">{exp.category}</span>
                    <span>{formatDate(exp.date)}</span>
                    {exp.invoice_ref && <span className="text-slate-500">Ref: {exp.invoice_ref}</span>}
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <span className="font-mono font-bold text-emerald-400 text-base">{formatINR(exp.amount)}</span>
                  <button onClick={() => deleteExpense(exp.id)} className="p-1.5 text-slate-500 hover:text-rose-400 transition" title="Delete">
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Edit Budget Modal */}
      {showBudgetModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <DollarSign className="h-5 w-5 text-emerald-400" />
              Edit Project Baseline Budget
            </h3>
            <form onSubmit={handleUpdateBudget} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Total Baseline Budget (₹ INR)</label>
                <input
                  type="number"
                  required
                  min="0"
                  value={newBudgetVal}
                  onChange={e => setNewBudgetVal(Number(e.target.value))}
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono text-sm"
                />
                <div className="text-[11px] text-slate-400 mt-1">
                  Preview: <strong className="text-white">{formatINR(Number(newBudgetVal) || 0)}</strong>
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
                <button type="button" onClick={() => setShowBudgetModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">
                  Cancel
                </button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">
                  Save Budget
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Add Expense Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Plus className="h-5 w-5 text-amber-400" />
              Add Project Expense
            </h3>
            <form onSubmit={handleCreateExpense} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Description *</label>
                <input
                  required
                  placeholder="e.g. 50 MT TMT Steel Reinforcement Bars"
                  value={form.description}
                  onChange={e => setForm({...form, description: e.target.value})}
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Amount (₹ INR) *</label>
                  <input
                    type="number"
                    required
                    min="1"
                    value={form.amount}
                    onChange={e => setForm({...form, amount: Number(e.target.value)})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Category</label>
                  <select
                    value={form.category}
                    onChange={e => setForm({...form, category: e.target.value})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                  >
                    {budgetCategories.map(cat => (
                      <option key={cat} value={cat}>{cat}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Date</label>
                  <input
                    type="date"
                    value={form.date}
                    onChange={e => setForm({...form, date: e.target.value})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Invoice / Ref No.</label>
                  <input
                    placeholder="INV-2024-001"
                    value={form.invoice_ref}
                    onChange={e => setForm({...form, invoice_ref: e.target.value})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
                <button type="button" onClick={() => setShowAddModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">
                  Cancel
                </button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">
                  Record Expense
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
''')

# 4. Sidebar.tsx - Include Documents & Blueprints
write("frontend/src/components/layout/Sidebar.tsx", '''
import React from 'react';
import { 
  LayoutDashboard, Building, Building2, ShoppingBag, 
  HardHat, Layers, Users, DollarSign, Calendar, 
  Video, ShieldAlert, Sparkles, Printer, FolderKanban,
  Settings, UserCheck, FileText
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
    { id: 'documents', label: 'Documents & Plans', icon: FileText },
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
        <div>Indian Builder Edition • Multi-Tenant SaaS</div>
      </div>
    </aside>
  );
};
''')

# 5. App.tsx - Wire up Documents page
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
import { Documents } from './pages/Documents';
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
          {activeTab === 'documents' && <Documents />}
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

print("All updates written successfully!")
