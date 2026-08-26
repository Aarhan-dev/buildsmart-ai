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
