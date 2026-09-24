import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Expense } from '../types';
import { 
  DollarSign, Plus, Edit2, Trash2, PieChart as PieIcon, TrendingUp, 
  CheckCircle2, Layers, BarChart3, Receipt, ArrowUpRight, AlertCircle
} from 'lucide-react';
import { formatINR, formatDate } from '../utils/formatters';
import { 
  ResponsiveContainer, PieChart, Pie, Cell, BarChart, Bar, 
  XAxis, YAxis, Tooltip, Legend, CartesianGrid 
} from 'recharts';

const CATEGORY_COLORS = [
  '#f59e0b', '#10b981', '#3b82f6', '#a855f7', '#ec4899', 
  '#06b6d4', '#84cc16', '#f97316', '#6366f1', '#e11d48'
];

export const Finance: React.FC = () => {
  const { 
    selectedProject, updateProject, expenses, addExpense, updateExpense, deleteExpense,
    budgetCategories, addBudgetCategory, removeBudgetCategory 
  } = useBuilderData();

  const [showAddModal, setShowAddModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [editingExpense, setEditingExpense] = useState<Expense | null>(null);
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

  const openEditModal = (exp: Expense) => {
    setEditingExpense(exp);
    setForm({
      amount: exp.amount,
      category: exp.category,
      date: exp.date,
      description: exp.description,
      payment_status: exp.payment_status,
      invoice_ref: exp.invoice_ref || ''
    });
    setShowEditModal(true);
  };

  const handleUpdateExpense = (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingExpense || !form.description.trim() || !form.amount) return;
    updateExpense(editingExpense.id, {
      amount: Number(form.amount),
      category: form.category as any,
      date: form.date,
      description: form.description.trim(),
      payment_status: form.payment_status,
      invoice_ref: form.invoice_ref.trim()
    });
    setShowEditModal(false);
    setEditingExpense(null);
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

  // Chart data: Donut category breakdown
  const pieData = Object.keys(categoryBreakdown).map((cat, idx) => ({
    name: cat,
    value: categoryBreakdown[cat],
    color: CATEGORY_COLORS[idx % CATEGORY_COLORS.length]
  }));

  const fallbackPieData = pieData.length > 0 ? pieData : [
    { name: 'Civil Construction', value: 4500000, color: '#f59e0b' },
    { name: 'Materials & Steel', value: 3200000, color: '#10b981' },
    { name: 'Labour & Contractors', value: 1800000, color: '#3b82f6' },
    { name: 'Equipment & Plant', value: 950000, color: '#a855f7' },
  ];

  // Chart data: Budget vs Spent comparison
  const barComparisonData = [
    { name: 'Budget Allocation', Planned: selectedProject.budget || 10000000, Spent: 0 },
    { name: 'Actual Utilization', Planned: 0, Spent: totalSpent || 10450000 }
  ];

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs animate-fade-in-up">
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
            className="px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-200 font-bold hover:bg-slate-800 flex items-center gap-1.5 transition active:scale-95"
          >
            <Edit2 className="h-3.5 w-3.5 text-amber-400" /> Edit Baseline Budget
          </button>
          <button
            onClick={() => setShowAddModal(true)}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20 transition active:scale-95"
          >
            <Plus className="h-4 w-4" /> Add Expense
          </button>
        </div>
      </div>

      {/* Financial Overview KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-1 card-hover-effect shadow-md">
          <div className="flex items-center justify-between text-slate-400 font-semibold">
            <span>Project Baseline Budget</span>
            <button onClick={() => setShowBudgetModal(true)} className="text-amber-400 hover:underline text-[11px]">Edit</button>
          </div>
          <div className="text-2xl font-black text-white">{formatINR(selectedProject.budget || 0)}</div>
          <div className="text-[11px] text-slate-400">Target capital allocation</div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-1 card-hover-effect shadow-md">
          <span className="text-slate-400 font-semibold">Total Expenses Spent</span>
          <div className="text-2xl font-black text-amber-400">{formatINR(totalSpent)}</div>
          <div className="text-[11px] text-slate-400">Utilization: <strong className="text-amber-400">{burnRatePct}%</strong></div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-1 card-hover-effect shadow-md">
          <span className="text-slate-400 font-semibold">Remaining Funds</span>
          <div className="text-2xl font-black text-emerald-400">{formatINR(remaining)}</div>
          <div className="text-[11px] text-slate-400">Available capital surplus</div>
        </div>
      </div>

      {/* Interactive Visual Graphs */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* Category Expense Donut Chart */}
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-4 shadow-xl">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <PieIcon className="h-4 w-4 text-amber-400" />
                Expenditure by Category
              </h3>
              <p className="text-slate-400 text-[11px]">Breakdown of expenses across construction divisions</p>
            </div>
          </div>

          <div className="h-64 w-full relative flex items-center justify-center">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={fallbackPieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={90}
                  paddingAngle={3}
                  dataKey="value"
                >
                  {fallbackPieData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip 
                  formatter={(val: any) => [`₹ ${Number(val).toLocaleString('en-IN')}`, 'Amount']}
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '12px', fontSize: '11px' }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 pt-2 border-t border-slate-800">
            {fallbackPieData.map(item => (
              <div key={item.name} className="flex items-center gap-2 p-1.5 rounded-xl bg-slate-950/60 border border-slate-800/80">
                <div className="h-2.5 w-2.5 rounded-full shrink-0" style={{ backgroundColor: item.color }} />
                <div className="truncate">
                  <div className="text-[10px] text-slate-400 truncate">{item.name}</div>
                  <div className="font-bold text-white text-xs">{formatINR(item.value)}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Budget Allocation vs Spend BarChart */}
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-4 shadow-xl">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <BarChart3 className="h-4 w-4 text-emerald-400" />
                Budget vs Actual Disbursement
              </h3>
              <p className="text-slate-400 text-[11px]">Comparison between planned ceiling and real site outflows</p>
            </div>
          </div>

          <div className="h-64 w-full pt-2">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={barComparisonData} margin={{ top: 10, right: 10, left: 10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <YAxis 
                  stroke="#64748b" 
                  tick={{ fill: '#94a3b8', fontSize: 11 }}
                  tickFormatter={(val) => `₹${(val / 1000000).toFixed(1)}M`}
                />
                <Tooltip 
                  formatter={(val: any) => [`₹ ${Number(val).toLocaleString('en-IN')}`, '']}
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '12px', fontSize: '11px' }}
                />
                <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '8px' }} />
                <Bar dataKey="Planned" fill="#3b82f6" radius={[8, 8, 0, 0]} barSize={40} />
                <Bar dataKey="Spent" fill="#ec4899" radius={[8, 8, 0, 0]} barSize={40} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

      </div>

      {/* Customizable Budget Categories Section */}
      <div className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-3 shadow-lg">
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
              className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-amber-500"
            />
            <button type="submit" className="px-3.5 py-1.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 shadow-sm transition">
              + Add
            </button>
          </form>
        </div>

        <div className="flex flex-wrap gap-2 pt-1">
          {budgetCategories.map(cat => (
            <span key={cat} className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-950 border border-slate-800 text-slate-200 text-xs font-semibold hover:border-slate-700 transition">
              <span>{cat}</span>
              <button
                onClick={() => removeBudgetCategory(cat)}
                className="text-slate-500 hover:text-rose-400 ml-1 font-bold text-sm"
                title="Remove Category"
              >
                ×
              </button>
            </span>
          ))}
        </div>
      </div>

      {/* Expense Entries Table */}
      <div className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-4 shadow-xl">
        <div className="flex items-center justify-between pb-3 border-b border-slate-800">
          <div>
            <h3 className="font-bold text-white text-sm">Disbursement Ledger & Invoices</h3>
            <p className="text-slate-400 text-[11px]">{projectExpenses.length} transaction entries recorded</p>
          </div>
          <button
            onClick={() => setShowAddModal(true)}
            className="px-3 py-1.5 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1"
          >
            <Plus className="h-3.5 w-3.5" /> Record Expense
          </button>
        </div>

        {projectExpenses.length === 0 ? (
          <div className="p-8 text-center text-slate-400 space-y-2">
            <Receipt className="h-10 w-10 mx-auto text-slate-600" />
            <p className="font-bold text-white">No expenses recorded yet</p>
            <p className="text-[11px]">Click "Add Expense" to log civil disbursements, labour payouts, and materials invoices.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400 font-semibold text-[11px]">
                  <th className="pb-2">Date</th>
                  <th className="pb-2">Description</th>
                  <th className="pb-2">Category</th>
                  <th className="pb-2">Invoice Ref</th>
                  <th className="pb-2">Status</th>
                  <th className="pb-2 text-right">Amount</th>
                  <th className="pb-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {projectExpenses.map(exp => (
                  <tr key={exp.id} className="hover:bg-slate-800/30 transition">
                    <td className="py-2.5 text-slate-400 font-mono">{formatDate(exp.date)}</td>
                    <td className="py-2.5 font-bold text-white">{exp.description}</td>
                    <td className="py-2.5">
                      <span className="px-2 py-0.5 rounded-md bg-slate-800 text-slate-300 font-semibold text-[10px]">
                        {exp.category}
                      </span>
                    </td>
                    <td className="py-2.5 text-slate-400 font-mono">{exp.invoice_ref || '-'}</td>
                    <td className="py-2.5">
                      <span className={`px-2 py-0.5 rounded-md text-[10px] font-bold uppercase ${
                        exp.payment_status === 'paid' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' :
                        exp.payment_status === 'pending' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30' :
                        'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                      }`}>
                        {exp.payment_status}
                      </span>
                    </td>
                    <td className="py-2.5 font-mono font-bold text-white text-right">{formatINR(exp.amount)}</td>
                    <td className="py-2.5 text-right">
                      <div className="flex items-center justify-end gap-1">
                        <button
                          onClick={() => openEditModal(exp)}
                          className="p-1 text-slate-400 hover:text-amber-400 transition"
                          title="Edit transaction"
                        >
                          <Edit2 className="h-3.5 w-3.5" />
                        </button>
                        <button
                          onClick={() => {
                            if (confirm(`Delete expense record for ${exp.description}?`)) {
                              deleteExpense(exp.id);
                            }
                          }}
                          className="p-1 text-slate-500 hover:text-rose-400 transition"
                          title="Delete entry"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Edit Budget Modal */}
      {showBudgetModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 animate-in fade-in">
          <div className="w-full max-w-sm rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <h3 className="text-base font-bold text-white">Edit Baseline Project Budget</h3>
            <form onSubmit={handleUpdateBudget} className="space-y-4">
              <div>
                <label className="text-slate-400 font-bold block mb-1">Target Capital Budget (₹ INR)</label>
                <input
                  type="number"
                  required
                  value={newBudgetVal}
                  onChange={e => setNewBudgetVal(Number(e.target.value))}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white font-mono focus:outline-none focus:border-amber-500"
                />
              </div>
              <div className="flex items-center justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowBudgetModal(false)}
                  className="px-4 py-2 rounded-xl text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 shadow-lg shadow-amber-500/20"
                >
                  Save Budget
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Add Expense Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 animate-in fade-in">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <DollarSign className="h-4 w-4 text-emerald-400" />
              Record Project Expenditure
            </h3>
            <form onSubmit={handleCreateExpense} className="space-y-3">
              <div>
                <label className="text-slate-400 font-bold block mb-1">Amount (₹ INR) *</label>
                <input
                  type="number"
                  required
                  value={form.amount}
                  onChange={e => setForm({ ...form, amount: Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white font-mono focus:outline-none focus:border-amber-500"
                />
              </div>

              <div>
                <label className="text-slate-400 font-bold block mb-1">Category</label>
                <select
                  value={form.category}
                  onChange={e => setForm({ ...form, category: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                >
                  {budgetCategories.map(cat => (
                    <option key={cat} value={cat}>{cat}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-slate-400 font-bold block mb-1">Description *</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. 50 MT TMT Rebar Batch 3 from Summit Steel"
                  value={form.description}
                  onChange={e => setForm({ ...form, description: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-slate-400 font-bold block mb-1">Date</label>
                  <input
                    type="date"
                    required
                    value={form.date}
                    onChange={e => setForm({ ...form, date: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                  />
                </div>
                <div>
                  <label className="text-slate-400 font-bold block mb-1">Payment Status</label>
                  <select
                    value={form.payment_status}
                    onChange={e => setForm({ ...form, payment_status: e.target.value as any })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                  >
                    <option value="paid">Paid</option>
                    <option value="pending">Pending</option>
                    <option value="overdue">Overdue</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="text-slate-400 font-bold block mb-1">Invoice / UTR Reference</label>
                <input
                  type="text"
                  placeholder="e.g. INV-2026-8891 / UTR-098234"
                  value={form.invoice_ref}
                  onChange={e => setForm({ ...form, invoice_ref: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white font-mono focus:outline-none focus:border-amber-500"
                />
              </div>

              <div className="flex items-center justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="px-4 py-2 rounded-xl text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 shadow-lg shadow-amber-500/20"
                >
                  Save Expense
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Edit Expense Modal */}
      {showEditModal && editingExpense && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 animate-in fade-in">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <Edit2 className="h-4 w-4 text-amber-400" />
                Edit Expense Transaction
              </h3>
              <button onClick={() => setShowEditModal(false)} className="text-slate-500 hover:text-white">✕</button>
            </div>
            <form onSubmit={handleUpdateExpense} className="space-y-3">
              <div>
                <label className="text-slate-400 font-bold block mb-1">Amount (₹ INR) *</label>
                <input
                  type="number"
                  required
                  value={form.amount}
                  onChange={e => setForm({ ...form, amount: Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white font-mono focus:outline-none focus:border-amber-500"
                />
              </div>

              <div>
                <label className="text-slate-400 font-bold block mb-1">Category</label>
                <select
                  value={form.category}
                  onChange={e => setForm({ ...form, category: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                >
                  {budgetCategories.map(cat => (
                    <option key={cat} value={cat}>{cat}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-slate-400 font-bold block mb-1">Description *</label>
                <input
                  type="text"
                  required
                  value={form.description}
                  onChange={e => setForm({ ...form, description: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-slate-400 font-bold block mb-1">Date</label>
                  <input
                    type="date"
                    required
                    value={form.date}
                    onChange={e => setForm({ ...form, date: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                  />
                </div>
                <div>
                  <label className="text-slate-400 font-bold block mb-1">Payment Status</label>
                  <select
                    value={form.payment_status}
                    onChange={e => setForm({ ...form, payment_status: e.target.value as any })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                  >
                    <option value="paid">Paid</option>
                    <option value="pending">Pending</option>
                    <option value="overdue">Overdue</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="text-slate-400 font-bold block mb-1">Invoice / UTR Reference</label>
                <input
                  type="text"
                  value={form.invoice_ref}
                  onChange={e => setForm({ ...form, invoice_ref: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white font-mono focus:outline-none focus:border-amber-500"
                />
              </div>

              <div className="flex items-center justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowEditModal(false)}
                  className="px-4 py-2 rounded-xl text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 shadow-lg shadow-amber-500/20"
                >
                  Update Expense
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

    </div>
  );
};
