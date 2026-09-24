import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Customer, PaymentRecord, PaymentMethod, LeadStage, LeadSource, SiteVisitLog } from '../types';
import { 
  ShoppingBag, Plus, DollarSign, Calendar, User, Phone, CheckCircle2, 
  CreditCard, Trash2, Edit3, Search, Filter, ArrowRight, Clock, 
  MapPin, Building2, Tag, FileText, ChevronRight, Eye, UserCheck, Star
} from 'lucide-react';
import { formatINR, formatDate } from '../utils/formatters';

const STAGES: { key: LeadStage; label: string; color: string }[] = [
  { key: 'new_enquiry', label: 'New Enquiry', color: 'bg-blue-500/20 text-blue-400 border-blue-500/30' },
  { key: 'contacted', label: 'Contacted', color: 'bg-cyan-500/20 text-cyan-400 border-cyan-500/30' },
  { key: 'site_visit', label: 'Site Visit', color: 'bg-purple-500/20 text-purple-400 border-purple-500/30' },
  { key: 'negotiation', label: 'Negotiation', color: 'bg-amber-500/20 text-amber-400 border-amber-500/30' },
  { key: 'booked', label: 'Booked', color: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30' },
  { key: 'sold', label: 'Sold / Closed', color: 'bg-green-500/20 text-green-300 border-green-500/30' },
  { key: 'lost', label: 'Lost', color: 'bg-slate-500/20 text-slate-400 border-slate-500/30' },
];

export const SalesCustomersPage: React.FC = () => {
  const { 
    selectedProject, towers, units, customers, payments, 
    addCustomer, updateCustomer, deleteCustomer, 
    addPayment, updatePayment, deletePayment,
    teamMembers
  } = useBuilderData();

  const [searchQuery, setSearchQuery] = useState('');
  const [selectedStage, setSelectedStage] = useState<string>('all');
  const [showAddCustomer, setShowAddCustomer] = useState(false);
  const [showAddPayment, setShowAddPayment] = useState(false);
  const [showEditPayment, setShowEditPayment] = useState(false);
  const [editingPayment, setEditingPayment] = useState<PaymentRecord | null>(null);
  const [selectedCustForPayment, setSelectedCustForPayment] = useState<Customer | null>(null);
  const [viewDossierCustomer, setViewDossierCustomer] = useState<Customer | null>(null);
  const [showAddVisit, setShowAddVisit] = useState(false);

  // Add Customer / Lead Form State
  const [custForm, setCustForm] = useState({
    name: '',
    phone: '',
    email: '',
    address: '',
    pan: '',
    tower_id: towers[0]?.id || '',
    unit_id: '',
    stage: 'new_enquiry' as LeadStage,
    lead_source: 'Website' as LeadSource,
    assigned_salesperson: 'Rajesh Singhania',
    bhk_preference: '2 BHK',
    budget_range: '₹60 Lakh - ₹80 Lakh',
    agreement_value: 7500000,
    booking_date: new Date().toISOString().split('T')[0],
    booking_amount: 0,
    payment_plan: 'Construction Linked Plan (CLP)',
    notes: ''
  });

  // Record / Edit Payment Form State
  const [payForm, setPayForm] = useState({
    amount: 500000,
    date: new Date().toISOString().split('T')[0],
    payment_method: 'Bank Transfer' as PaymentMethod,
    transaction_ref: '',
    notes: 'Installment payment',
    receipt_no: `RCP-${Date.now().toString().slice(-4)}`
  });

  // Site Visit Form State
  const [visitForm, setVisitForm] = useState({
    date: new Date().toISOString().split('T')[0],
    time: '11:00 AM',
    conducted_by: 'Rajesh Singhania',
    notes: 'Client inspected Tower A flat layout and sample mock unit.',
    feedback_rating: 4,
  });

  if (!selectedProject) {
    return (
      <div className="p-12 text-center text-slate-400 space-y-3 max-w-md mx-auto">
        <ShoppingBag className="h-12 w-12 mx-auto text-slate-600" />
        <h3 className="font-bold text-white text-base">No Project Selected</h3>
        <p className="text-xs">Please select or create an active project to access the sales CRM, buyer matrix, and payment transactions.</p>
      </div>
    );
  }

  const projectCustomers = customers.filter(c => c.project_id === selectedProject.id);

  // Filtered list
  const filteredCustomers = projectCustomers.filter(c => {
    const matchStage = selectedStage === 'all' || (c.stage || 'booked') === selectedStage;
    const matchSearch = searchQuery.trim() === '' || 
      c.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.phone.includes(searchQuery) ||
      (c.email && c.email.toLowerCase().includes(searchQuery.toLowerCase())) ||
      (c.assigned_salesperson && c.assigned_salesperson.toLowerCase().includes(searchQuery.toLowerCase()));
    return matchStage && matchSearch;
  });

  // Compute CRM pipeline summary
  const totalLeads = projectCustomers.length;
  const bookedCount = projectCustomers.filter(c => (c.stage || 'booked') === 'booked' || (c.stage || 'booked') === 'sold').length;
  const totalAgreed = projectCustomers.reduce((sum, c) => sum + (c.agreement_value || 0), 0);
  const totalCollectedAll = payments.reduce((sum, p) => sum + (p.amount || 0), 0);
  const totalOutstandingAll = Math.max(0, totalAgreed - totalCollectedAll);

  const handleCreateCustomer = (e: React.FormEvent) => {
    e.preventDefault();
    if (!custForm.name.trim() || !custForm.phone.trim()) {
      alert('Please fill customer full name and phone number');
      return;
    }

    addCustomer({
      project_id: selectedProject.id,
      tower_id: custForm.tower_id || towers[0]?.id || '',
      unit_id: custForm.unit_id || units[0]?.id || '',
      name: custForm.name.trim(),
      phone: custForm.phone.trim(),
      email: custForm.email.trim(),
      address: custForm.address,
      pan: custForm.pan,
      stage: custForm.stage,
      lead_source: custForm.lead_source,
      assigned_salesperson: custForm.assigned_salesperson,
      bhk_preference: custForm.bhk_preference,
      budget_range: custForm.budget_range,
      agreement_value: Number(custForm.agreement_value) || 0,
      booking_date: custForm.booking_date,
      booking_amount: Number(custForm.booking_amount) || 0,
      payment_plan: custForm.payment_plan,
      notes: custForm.notes
    });

    setShowAddCustomer(false);
    setCustForm({
      name: '',
      phone: '',
      email: '',
      address: '',
      pan: '',
      tower_id: towers[0]?.id || '',
      unit_id: '',
      stage: 'new_enquiry',
      lead_source: 'Website',
      assigned_salesperson: 'Rajesh Singhania',
      bhk_preference: '2 BHK',
      budget_range: '₹60 Lakh - ₹80 Lakh',
      agreement_value: 7500000,
      booking_date: new Date().toISOString().split('T')[0],
      booking_amount: 0,
      payment_plan: 'Construction Linked Plan (CLP)',
      notes: ''
    });
  };

  const handleRecordPayment = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCustForPayment) return;
    addPayment({
      customer_id: selectedCustForPayment.id,
      unit_id: selectedCustForPayment.unit_id,
      amount: Number(payForm.amount),
      date: payForm.date,
      payment_method: payForm.payment_method,
      transaction_ref: payForm.transaction_ref,
      notes: payForm.notes,
      receipt_no: payForm.receipt_no
    });
    setShowAddPayment(false);
  };

  const handleUpdatePayment = (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingPayment) return;
    updatePayment(editingPayment.id, {
      amount: Number(payForm.amount),
      date: payForm.date,
      payment_method: payForm.payment_method,
      transaction_ref: payForm.transaction_ref,
      notes: payForm.notes,
      receipt_no: payForm.receipt_no
    });
    setShowEditPayment(false);
    setEditingPayment(null);
  };

  const handleAddSiteVisit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!viewDossierCustomer) return;
    const newVisit: SiteVisitLog = {
      id: `vis_${Date.now()}`,
      date: visitForm.date,
      time: visitForm.time,
      conducted_by: visitForm.conducted_by,
      notes: visitForm.notes,
      feedback_rating: Number(visitForm.feedback_rating),
      status: 'completed'
    };
    const updatedVisits = [...(viewDossierCustomer.site_visits || []), newVisit];
    updateCustomer(viewDossierCustomer.id, {
      site_visits: updatedVisits,
      stage: viewDossierCustomer.stage === 'new_enquiry' || viewDossierCustomer.stage === 'contacted' ? 'site_visit' : viewDossierCustomer.stage
    });
    setViewDossierCustomer({
      ...viewDossierCustomer,
      site_visits: updatedVisits
    });
    setShowAddVisit(false);
  };

  const openEditPaymentModal = (pay: PaymentRecord) => {
    setEditingPayment(pay);
    setPayForm({
      amount: pay.amount,
      date: pay.date,
      payment_method: pay.payment_method,
      transaction_ref: pay.transaction_ref || '',
      notes: pay.notes || '',
      receipt_no: pay.receipt_no || `RCP-${pay.id.slice(-4)}`
    });
    setShowEditPayment(true);
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs animate-fade-in-up">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <ShoppingBag className="h-5 w-5 text-amber-400" />
            Real-Estate Sales CRM & Customer Dossiers
          </h2>
          <p className="text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Lead lifecycle pipeline, site visits, booking agreements, and editable financial transaction ledger
          </p>
        </div>
        <button
          onClick={() => setShowAddCustomer(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20 transition active:scale-95"
        >
          <Plus className="h-4 w-4" /> Add Lead / Buyer
        </button>
      </div>

      {/* KPI Metrics Strip */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800 space-y-1 shadow-md">
          <div className="text-[11px] text-slate-400 font-bold uppercase tracking-wider">Total CRM Leads</div>
          <div className="text-2xl font-black text-white">{totalLeads}</div>
          <div className="text-[11px] text-slate-500">{bookedCount} Converted / Booked</div>
        </div>
        <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800 space-y-1 shadow-md">
          <div className="text-[11px] text-slate-400 font-bold uppercase tracking-wider">Total Agreement Value</div>
          <div className="text-2xl font-black text-amber-400">{formatINR(totalAgreed)}</div>
          <div className="text-[11px] text-slate-500">Committed flat value</div>
        </div>
        <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800 space-y-1 shadow-md">
          <div className="text-[11px] text-slate-400 font-bold uppercase tracking-wider">Total Collected (₹)</div>
          <div className="text-2xl font-black text-emerald-400">{formatINR(totalCollectedAll)}</div>
          <div className="text-[11px] text-slate-500">{payments.length} verified transactions</div>
        </div>
        <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800 space-y-1 shadow-md">
          <div className="text-[11px] text-slate-400 font-bold uppercase tracking-wider">Total Outstanding</div>
          <div className="text-2xl font-black text-rose-400">{formatINR(totalOutstandingAll)}</div>
          <div className="text-[11px] text-slate-500">Pending collections balance</div>
        </div>
      </div>

      {/* Pipeline Navigation Tabs & Search */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 pt-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            onClick={() => setSelectedStage('all')}
            className={`px-3 py-1.5 rounded-xl font-bold transition text-xs ${
              selectedStage === 'all'
                ? 'bg-amber-500 text-slate-950 shadow-md shadow-amber-500/20'
                : 'bg-slate-900 border border-slate-800 text-slate-400 hover:text-white'
            }`}
          >
            All Leads ({projectCustomers.length})
          </button>
          {STAGES.map(st => {
            const count = projectCustomers.filter(c => (c.stage || 'booked') === st.key).length;
            return (
              <button
                key={st.key}
                onClick={() => setSelectedStage(st.key)}
                className={`px-3 py-1.5 rounded-xl font-bold transition text-xs flex items-center gap-1.5 ${
                  selectedStage === st.key
                    ? 'bg-slate-800 text-amber-400 border border-amber-500/50 shadow-sm'
                    : 'bg-slate-900 border border-slate-800 text-slate-400 hover:text-white'
                }`}
              >
                <span>{st.label}</span>
                <span className="text-[10px] px-1.5 py-0.2 rounded-full bg-slate-800 text-slate-300 font-mono">
                  {count}
                </span>
              </button>
            );
          })}
        </div>

        <div className="relative w-full md:w-64">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
          <input
            type="text"
            placeholder="Search name, phone, flat..."
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            className="w-full pl-9 pr-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none text-xs"
          />
        </div>
      </div>

      {/* Customer / Lead Cards Matrix */}
      {filteredCustomers.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4 shadow-md">
          <ShoppingBag className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No customers or leads in this view</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">
              Add a new buyer enquiry, record booking deposits, or adjust your filter selection.
            </p>
          </div>
          <button
            onClick={() => setShowAddCustomer(true)}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs"
          >
            + Add Lead / Customer
          </button>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredCustomers.map(cust => {
            const unit = units.find(u => u.id === cust.unit_id);
            const custPayments = payments.filter(p => p.customer_id === cust.id);
            const totalPaid = custPayments.reduce((s, p) => s + (p.amount || 0), 0);
            const outstanding = Math.max(0, cust.agreement_value - totalPaid);
            const currentStage = STAGES.find(s => s.key === (cust.stage || 'booked')) || STAGES[4];

            return (
              <div 
                key={cust.id} 
                className="rounded-3xl border border-slate-800 bg-slate-900 p-6 space-y-4 shadow-md card-hover-effect text-xs"
              >
                {/* Header Row */}
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-slate-800">
                  <div className="flex items-center gap-3">
                    <div className="h-11 w-11 rounded-2xl bg-amber-500/10 text-amber-400 flex items-center justify-center font-bold text-sm">
                      <User className="h-5 w-5" />
                    </div>
                    <div>
                      <div className="flex items-center gap-2 flex-wrap">
                        <h3 className="font-bold text-white text-base">{cust.name}</h3>
                        <span className={`px-2 py-0.5 rounded-lg text-[10px] font-bold uppercase border ${currentStage.color}`}>
                          {currentStage.label}
                        </span>
                        {cust.lead_source && (
                          <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-400">
                            Source: {cust.lead_source}
                          </span>
                        )}
                      </div>
                      <div className="text-[11px] text-slate-400 mt-0.5 flex items-center gap-2 flex-wrap">
                        <span>📞 {cust.phone}</span>
                        {cust.email && <span>• ✉ {cust.email}</span>}
                        {cust.assigned_salesperson && <span>• 👤 Sales: {cust.assigned_salesperson}</span>}
                        <span>• 📅 {formatDate(cust.booking_date)}</span>
                      </div>
                    </div>
                  </div>

                  {/* Stage Dropdown & Action Buttons */}
                  <div className="flex items-center gap-2 flex-wrap">
                    <select
                      value={cust.stage || 'booked'}
                      onChange={e => updateCustomer(cust.id, { stage: e.target.value as LeadStage })}
                      className="px-2.5 py-1.5 rounded-xl bg-slate-950 border border-slate-700 text-slate-200 text-xs font-semibold focus:outline-none cursor-pointer"
                    >
                      {STAGES.map(st => (
                        <option key={st.key} value={st.key}>Stage: {st.label}</option>
                      ))}
                    </select>

                    <button
                      onClick={() => setViewDossierCustomer(cust)}
                      className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 font-bold text-xs flex items-center gap-1 transition"
                    >
                      <Eye className="h-3.5 w-3.5 text-blue-400" /> Dossier
                    </button>

                    <button
                      onClick={() => { setSelectedCustForPayment(cust); setShowAddPayment(true); }}
                      className="px-3 py-1.5 rounded-xl bg-emerald-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1 transition shadow-md shadow-emerald-500/20"
                    >
                      <DollarSign className="h-3.5 w-3.5" /> + Record Payment
                    </button>

                    <button
                      onClick={() => {
                        if (confirm(`Are you sure you want to delete customer ${cust.name}?`)) {
                          deleteCustomer(cust.id);
                        }
                      }}
                      className="p-2 rounded-xl bg-slate-800/80 text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 transition"
                      title="Delete Customer"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                {/* Financial & Unit Strip */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-4 rounded-2xl bg-slate-950 border border-slate-800 text-xs">
                  <div>
                    <span className="text-slate-500">Allotted Flat:</span>
                    <div className="font-bold text-amber-400 text-sm mt-0.5">
                      {unit ? `${unit.flat_no} (${unit.bhk})` : (cust.bhk_preference ? `Pref: ${cust.bhk_preference}` : 'Pending Allocation')}
                    </div>
                  </div>
                  <div>
                    <span className="text-slate-500">Agreement Value:</span>
                    <div className="font-bold text-white text-sm mt-0.5">{formatINR(cust.agreement_value)}</div>
                  </div>
                  <div>
                    <span className="text-slate-500">Total Paid (Ledger):</span>
                    <div className="font-bold text-emerald-400 text-sm mt-0.5">{formatINR(totalPaid)}</div>
                  </div>
                  <div>
                    <span className="text-slate-500">Outstanding Balance:</span>
                    <div className="font-bold text-rose-400 text-sm mt-0.5">{formatINR(outstanding)}</div>
                  </div>
                </div>

                {/* Editable Payment Transaction History Table */}
                {custPayments.length > 0 && (
                  <div className="space-y-2 pt-1">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider flex items-center gap-1">
                        <CreditCard className="h-3 w-3 text-emerald-400" />
                        Verified Payment Receipts & Audit Trail ({custPayments.length})
                      </span>
                    </div>
                    <div className="divide-y divide-slate-800/80 border border-slate-800/80 rounded-2xl overflow-hidden bg-slate-950/60">
                      {custPayments.map(pay => (
                        <div key={pay.id} className="p-3 flex items-center justify-between hover:bg-slate-900/60 transition">
                          <div className="flex items-center gap-3">
                            <div className="h-8 w-8 rounded-xl bg-emerald-500/10 text-emerald-400 flex items-center justify-center font-bold text-xs">
                              ₹
                            </div>
                            <div>
                              <div className="font-bold text-slate-200">
                                {pay.payment_method} • <span className="font-mono text-amber-300">{pay.receipt_no || 'Receipt'}</span>
                              </div>
                              <div className="text-[11px] text-slate-400 flex items-center gap-2">
                                <span>{formatDate(pay.date)}</span>
                                {pay.transaction_ref && <span>• UTR/Ref: <strong className="font-mono text-slate-300">{pay.transaction_ref}</strong></span>}
                                {pay.notes && <span>• {pay.notes}</span>}
                              </div>
                            </div>
                          </div>

                          <div className="flex items-center gap-3">
                            <span className="font-mono font-black text-emerald-400 text-sm">{formatINR(pay.amount)}</span>
                            <div className="flex items-center gap-1">
                              <button
                                onClick={() => openEditPaymentModal(pay)}
                                className="p-1.5 rounded-lg bg-slate-800 text-slate-400 hover:text-amber-400 hover:bg-amber-500/10 transition"
                                title="Edit Transaction"
                              >
                                <Edit3 className="h-3.5 w-3.5" />
                              </button>
                              <button
                                onClick={() => {
                                  if (confirm(`Delete payment transaction of ${formatINR(pay.amount)}?`)) {
                                    deletePayment(pay.id);
                                  }
                                }}
                                className="p-1.5 rounded-lg bg-slate-800 text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 transition"
                                title="Delete Transaction"
                              >
                                <Trash2 className="h-3.5 w-3.5" />
                              </button>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Customer Profile / CRM Dossier Modal */}
      {viewDossierCustomer && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 overflow-y-auto">
          <div className="w-full max-w-2xl rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-5 text-xs my-8">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center gap-3">
                <div className="h-10 w-10 rounded-2xl bg-amber-500/10 text-amber-400 flex items-center justify-center font-bold">
                  <UserCheck className="h-5 w-5" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-white">{viewDossierCustomer.name}</h3>
                  <p className="text-slate-400 text-[11px]">Buyer CRM Dossier & Activity Log</p>
                </div>
              </div>
              <button 
                onClick={() => { setViewDossierCustomer(null); setShowAddVisit(false); }} 
                className="text-slate-500 hover:text-white text-base"
              >
                ✕
              </button>
            </div>

            {/* Dossier Information Grid */}
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 p-4 rounded-2xl bg-slate-950 border border-slate-800">
              <div>
                <span className="text-slate-500 text-[10px] uppercase font-bold">Phone Number</span>
                <div className="font-bold text-white text-xs mt-0.5">{viewDossierCustomer.phone}</div>
              </div>
              <div>
                <span className="text-slate-500 text-[10px] uppercase font-bold">Email Address</span>
                <div className="font-bold text-white text-xs mt-0.5">{viewDossierCustomer.email || 'N/A'}</div>
              </div>
              <div>
                <span className="text-slate-500 text-[10px] uppercase font-bold">PAN Card Number</span>
                <div className="font-mono font-bold text-amber-400 text-xs mt-0.5">{viewDossierCustomer.pan || 'N/A'}</div>
              </div>
              <div>
                <span className="text-slate-500 text-[10px] uppercase font-bold">Lead Source</span>
                <div className="text-slate-300 text-xs mt-0.5">{viewDossierCustomer.lead_source || 'Website'}</div>
              </div>
              <div>
                <span className="text-slate-500 text-[10px] uppercase font-bold">Assigned Salesperson</span>
                <div className="text-slate-300 text-xs mt-0.5">{viewDossierCustomer.assigned_salesperson || 'Rajesh Singhania'}</div>
              </div>
              <div>
                <span className="text-slate-500 text-[10px] uppercase font-bold">Payment Plan</span>
                <div className="text-slate-300 text-xs mt-0.5">{viewDossierCustomer.payment_plan || 'CLP'}</div>
              </div>
            </div>

            {/* Site Visits Section */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <h4 className="font-bold text-white text-xs flex items-center gap-1.5">
                  <MapPin className="h-4 w-4 text-purple-400" /> Site Visits & Inspection History
                </h4>
                <button
                  type="button"
                  onClick={() => setShowAddVisit(!showAddVisit)}
                  className="px-2.5 py-1 rounded-lg bg-purple-500/20 hover:bg-purple-500/30 text-purple-300 font-bold text-[11px]"
                >
                  {showAddVisit ? 'Cancel' : '+ Log Site Visit'}
                </button>
              </div>

              {showAddVisit && (
                <form onSubmit={handleAddSiteVisit} className="p-3.5 rounded-2xl bg-slate-950 border border-purple-500/30 space-y-3">
                  <div className="grid grid-cols-3 gap-2">
                    <div>
                      <label className="block text-slate-400 text-[10px] font-bold mb-1">Date *</label>
                      <input type="date" required value={visitForm.date} onChange={e => setVisitForm({...visitForm, date: e.target.value})} className="w-full rounded-xl border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-slate-100 text-xs" />
                    </div>
                    <div>
                      <label className="block text-slate-400 text-[10px] font-bold mb-1">Time</label>
                      <input placeholder="11:00 AM" value={visitForm.time} onChange={e => setVisitForm({...visitForm, time: e.target.value})} className="w-full rounded-xl border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-slate-100 text-xs" />
                    </div>
                    <div>
                      <label className="block text-slate-400 text-[10px] font-bold mb-1">Rating (1-5)</label>
                      <select value={visitForm.feedback_rating} onChange={e => setVisitForm({...visitForm, feedback_rating: Number(e.target.value)})} className="w-full rounded-xl border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-slate-100 text-xs">
                        <option value="5">★★★★★ Highly Interested (5)</option>
                        <option value="4">★★★★☆ Positive (4)</option>
                        <option value="3">★★★☆☆ Neutral (3)</option>
                        <option value="2">★★☆☆☆ Low Interest (2)</option>
                        <option value="1">★☆☆☆☆ Not Interested (1)</option>
                      </select>
                    </div>
                  </div>
                  <div>
                    <label className="block text-slate-400 text-[10px] font-bold mb-1">Visit Notes & Buyer Feedback</label>
                    <textarea rows={2} value={visitForm.notes} onChange={e => setVisitForm({...visitForm, notes: e.target.value})} className="w-full rounded-xl border border-slate-800 bg-slate-900 p-2 text-slate-100 text-xs" />
                  </div>
                  <div className="flex justify-end gap-2">
                    <button type="submit" className="px-4 py-1.5 rounded-xl bg-purple-500 text-white font-bold text-xs hover:brightness-110">Save Visit Log</button>
                  </div>
                </form>
              )}

              {(!viewDossierCustomer.site_visits || viewDossierCustomer.site_visits.length === 0) ? (
                <div className="p-4 rounded-xl bg-slate-950/60 border border-slate-800 text-slate-400 text-center text-xs">
                  No site visits recorded yet for this buyer.
                </div>
              ) : (
                <div className="space-y-2">
                  {viewDossierCustomer.site_visits.map(vis => (
                    <div key={vis.id} className="p-3 rounded-xl bg-slate-950 border border-slate-800 space-y-1">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-slate-200">{formatDate(vis.date)} {vis.time ? `• ${vis.time}` : ''}</span>
                        <span className="text-amber-400 font-bold text-[11px]">{'★'.repeat(vis.feedback_rating || 4)}</span>
                      </div>
                      <p className="text-slate-300 text-[11px]">{vis.notes}</p>
                      {vis.conducted_by && <div className="text-slate-500 text-[10px]">Conducted by: {vis.conducted_by}</div>}
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="flex justify-end pt-2">
              <button 
                type="button" 
                onClick={() => setViewDossierCustomer(null)} 
                className="px-5 py-2 rounded-xl bg-slate-800 text-slate-200 font-bold hover:bg-slate-700"
              >
                Close Dossier
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Add Lead / Customer Modal */}
      {showAddCustomer && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 overflow-y-auto">
          <div className="w-full max-w-lg rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs my-8">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <ShoppingBag className="h-5 w-5 text-amber-400" />
                Add Lead / Customer Booking
              </h3>
              <button onClick={() => setShowAddCustomer(false)} className="text-slate-500 hover:text-white">✕</button>
            </div>

            <form onSubmit={handleCreateCustomer} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Customer Full Name *</label>
                  <input required placeholder="e.g. Vikramaditya Sharma" value={custForm.name} onChange={e => setCustForm({...custForm, name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Phone Number *</label>
                  <input required placeholder="+91 98765 00000" value={custForm.phone} onChange={e => setCustForm({...custForm, phone: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Email Address</label>
                  <input type="email" placeholder="customer@gmail.com" value={custForm.email} onChange={e => setCustForm({...custForm, email: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">PAN Card Number</label>
                  <input placeholder="ABCDE1234F" value={custForm.pan} onChange={e => setCustForm({...custForm, pan: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 uppercase font-mono" />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Lead Stage</label>
                  <select value={custForm.stage} onChange={e => setCustForm({...custForm, stage: e.target.value as LeadStage})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    {STAGES.map(s => (
                      <option key={s.key} value={s.key}>{s.label}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Lead Source</label>
                  <select value={custForm.lead_source} onChange={e => setCustForm({...custForm, lead_source: e.target.value as LeadSource})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    <option value="Website">Website</option>
                    <option value="Walk-in">Walk-in</option>
                    <option value="Channel Partner">Channel Partner</option>
                    <option value="Referral">Referral</option>
                    <option value="Digital Ads">Digital Ads</option>
                    <option value="Direct Call">Direct Call</option>
                    <option value="Other">Other</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Sales Person</label>
                  <input placeholder="Sales Agent" value={custForm.assigned_salesperson} onChange={e => setCustForm({...custForm, assigned_salesperson: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Select Flat to Book</label>
                  <select 
                    value={custForm.unit_id} 
                    onChange={e => {
                      const u = units.find(unit => unit.id === e.target.value);
                      setCustForm({
                        ...custForm, 
                        unit_id: e.target.value,
                        agreement_value: u?.total_price || custForm.agreement_value
                      });
                    }} 
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                  >
                    <option value="">Select flat or keep pending...</option>
                    {units.map(u => (
                      <option key={u.id} value={u.id}>{u.flat_no} ({u.bhk} - {formatINR(u.total_price)})</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Agreement Value (₹)</label>
                  <input type="number" required value={custForm.agreement_value} onChange={e => setCustForm({...custForm, agreement_value: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Booking Date</label>
                  <input type="date" required value={custForm.booking_date} onChange={e => setCustForm({...custForm, booking_date: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Initial Deposit Token (₹)</label>
                  <input type="number" value={custForm.booking_amount} onChange={e => setCustForm({...custForm, booking_amount: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddCustomer(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Confirm & Save</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Record Payment Modal */}
      {showAddPayment && selectedCustForPayment && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white">Record Customer Payment</h3>
            <p className="text-slate-400">Customer: <strong className="text-white">{selectedCustForPayment.name}</strong></p>
            <form onSubmit={handleRecordPayment} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Payment Amount (₹ INR) *</label>
                <input type="number" required value={payForm.amount} onChange={e => setPayForm({...payForm, amount: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono text-sm" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Payment Method</label>
                  <select value={payForm.payment_method} onChange={e => setPayForm({...payForm, payment_method: e.target.value as PaymentMethod})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    <option value="Bank Transfer">Bank Transfer (NEFT/RTGS/IMPS)</option>
                    <option value="UPI">UPI / QR Code</option>
                    <option value="Cheque">Cheque</option>
                    <option value="Cash">Cash</option>
                    <option value="Other">Other</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Payment Date</label>
                  <input type="date" required value={payForm.date} onChange={e => setPayForm({...payForm, date: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Transaction Ref / UTR / Cheque No</label>
                <input placeholder="e.g. UTR-20260824-998811" value={payForm.transaction_ref} onChange={e => setPayForm({...payForm, transaction_ref: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Receipt Number</label>
                <input placeholder="RCP-XXXX" value={payForm.receipt_no} onChange={e => setPayForm({...payForm, receipt_no: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Notes</label>
                <input placeholder="e.g. 2nd Slab Casting Installment" value={payForm.notes} onChange={e => setPayForm({...payForm, notes: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddPayment(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-emerald-500 text-slate-950 font-bold hover:brightness-110">Save Payment</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Edit Payment Modal */}
      {showEditPayment && editingPayment && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <Edit3 className="h-4 w-4 text-amber-400" />
                Edit Payment Transaction
              </h3>
              <button onClick={() => setShowEditPayment(false)} className="text-slate-500 hover:text-white">✕</button>
            </div>
            <p className="text-slate-400">Modifying receipt <strong className="text-amber-400 font-mono">{editingPayment.receipt_no || editingPayment.id}</strong></p>
            <form onSubmit={handleUpdatePayment} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Payment Amount (₹ INR) *</label>
                <input type="number" required value={payForm.amount} onChange={e => setPayForm({...payForm, amount: Number(e.target.value)})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono text-sm" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Payment Method</label>
                  <select value={payForm.payment_method} onChange={e => setPayForm({...payForm, payment_method: e.target.value as PaymentMethod})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    <option value="Bank Transfer">Bank Transfer</option>
                    <option value="UPI">UPI / QR Code</option>
                    <option value="Cheque">Cheque</option>
                    <option value="Cash">Cash</option>
                    <option value="Other">Other</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Payment Date</label>
                  <input type="date" required value={payForm.date} onChange={e => setPayForm({...payForm, date: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Transaction Ref / UTR / Cheque No</label>
                <input placeholder="e.g. UTR-20260824-998811" value={payForm.transaction_ref} onChange={e => setPayForm({...payForm, transaction_ref: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Receipt Number</label>
                <input placeholder="RCP-XXXX" value={payForm.receipt_no} onChange={e => setPayForm({...payForm, receipt_no: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 font-mono" />
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Notes</label>
                <input placeholder="Notes" value={payForm.notes} onChange={e => setPayForm({...payForm, notes: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowEditPayment(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Update Transaction</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
