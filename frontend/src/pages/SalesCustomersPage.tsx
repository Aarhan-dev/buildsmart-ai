import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Customer, PaymentMethod } from '../types';
import { ShoppingBag, Plus, DollarSign, Calendar, User, Phone, CheckCircle2, CreditCard, Trash2 } from 'lucide-react';
import { formatINR, formatDate } from '../utils/formatters';

export const SalesCustomersPage: React.FC = () => {
  const { selectedProject, towers, units, customers, payments, addCustomer, deleteCustomer, addPayment } = useBuilderData();
  const [showAddCustomer, setShowAddCustomer] = useState(false);
  const [showAddPayment, setShowAddPayment] = useState(false);
  const [selectedCustForPayment, setSelectedCustForPayment] = useState<Customer | null>(null);

  const [custForm, setCustForm] = useState({
    name: '',
    phone: '',
    email: '',
    address: '',
    pan: '',
    tower_id: towers[0]?.id || '',
    unit_id: '',
    agreement_value: 7500000,
    booking_date: new Date().toISOString().split('T')[0],
    booking_amount: 500000,
    payment_plan: 'Construction Linked Plan (CLP)'
  });

  const [payForm, setPayForm] = useState({
    amount: 500000,
    date: new Date().toISOString().split('T')[0],
    payment_method: 'Bank Transfer' as PaymentMethod,
    transaction_ref: '',
    notes: 'Installment payment',
    receipt_no: `RCP-${Date.now().toString().slice(-4)}`
  });

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  const handleCreateCustomer = (e: React.FormEvent) => {
    e.preventDefault();
    if (!custForm.name.trim() || !custForm.phone.trim()) {
      alert('Please fill customer name and phone');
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
      agreement_value: Number(custForm.agreement_value),
      booking_date: custForm.booking_date,
      booking_amount: Number(custForm.booking_amount),
      payment_plan: custForm.payment_plan
    });

    setShowAddCustomer(false);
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

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <ShoppingBag className="h-5 w-5 text-amber-400" />
            Customer Sales & Payment Collections
          </h2>
          <p className="text-xs text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Record flat bookings, collect installments, and track outstanding balances
          </p>
        </div>
        <button
          onClick={() => setShowAddCustomer(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
        >
          <Plus className="h-4 w-4" /> Add Customer Booking
        </button>
      </div>

      {customers.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <ShoppingBag className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No customer bookings yet</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">Book your first flat, record initial token deposits, and track construction-linked installments.</p>
          </div>
          <button
            onClick={() => setShowAddCustomer(true)}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs"
          >
            + Add First Customer
          </button>
        </div>
      ) : (
        <div className="space-y-4">
          {customers.map(cust => {
            const unit = units.find(u => u.id === cust.unit_id);
            const custPayments = payments.filter(p => p.customer_id === cust.id);
            const totalPaid = custPayments.reduce((s, p) => s + (p.amount || 0), 0);
            const outstanding = Math.max(0, cust.agreement_value - totalPaid);

            return (
              <div key={cust.id} className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-4 shadow-sm text-xs">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-slate-800">
                  <div className="flex items-center gap-3">
                    <div className="h-10 w-10 rounded-2xl bg-amber-500/10 text-amber-400 flex items-center justify-center font-bold text-sm">
                      <User className="h-5 w-5" />
                    </div>
                    <div>
                      <h3 className="font-bold text-white text-base">{cust.name}</h3>
                      <div className="text-[11px] text-slate-400">
                        {cust.phone} • {cust.email} • Booked on {formatDate(cust.booking_date)}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => { setSelectedCustForPayment(cust); setShowAddPayment(true); }}
                      className="px-3.5 py-1.5 rounded-xl bg-emerald-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1"
                    >
                      <DollarSign className="h-4 w-4" /> Record Payment
                    </button>
                    <button
                      onClick={() => deleteCustomer(cust.id)}
                      className="p-1.5 rounded-xl bg-slate-800 text-slate-400 hover:text-rose-400"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                {/* Financial Summary Strip */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-3.5 rounded-2xl bg-slate-950 border border-slate-800 text-xs">
                  <div>
                    <span className="text-slate-500">Allotted Unit:</span>
                    <div className="font-bold text-amber-400 text-sm mt-0.5">{unit?.flat_no || 'Flat Unit'}</div>
                  </div>
                  <div>
                    <span className="text-slate-500">Agreement Value:</span>
                    <div className="font-bold text-white text-sm mt-0.5">{formatINR(cust.agreement_value)}</div>
                  </div>
                  <div>
                    <span className="text-slate-500">Total Collected:</span>
                    <div className="font-bold text-emerald-400 text-sm mt-0.5">{formatINR(totalPaid)}</div>
                  </div>
                  <div>
                    <span className="text-slate-500">Total Outstanding:</span>
                    <div className="font-bold text-rose-400 text-sm mt-0.5">{formatINR(outstanding)}</div>
                  </div>
                </div>

                {/* Recent Payments Breakdown */}
                {custPayments.length > 0 && (
                  <div className="space-y-1.5">
                    <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Payment Transaction History</span>
                    <div className="divide-y divide-slate-800/80 border border-slate-800/60 rounded-xl overflow-hidden text-[11px]">
                      {custPayments.map(pay => (
                        <div key={pay.id} className="p-2.5 bg-slate-950/60 flex items-center justify-between">
                          <div className="flex items-center gap-2">
                            <CreditCard className="h-3.5 w-3.5 text-emerald-400" />
                            <span className="text-slate-300">{pay.payment_method} ({pay.receipt_no || 'Receipt'})</span>
                            <span className="text-slate-500 text-[10px]">{formatDate(pay.date)}</span>
                          </div>
                          <span className="font-mono font-bold text-emerald-400">{formatINR(pay.amount)}</span>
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

      {/* Add Customer Modal */}
      {showAddCustomer && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 overflow-y-auto">
          <div className="w-full max-w-lg rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs my-8">
            <h3 className="text-base font-bold text-white">Add Customer & Book Flat</h3>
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
                    <option value="">Select an available flat...</option>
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
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Confirm Booking</button>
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
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddPayment(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-emerald-500 text-slate-950 font-bold hover:brightness-110">Save Payment</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
