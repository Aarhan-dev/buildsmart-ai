import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Building2, ArrowRight, ShieldCheck, Sparkles, MapPin, Mail, Phone, Globe, FileText } from 'lucide-react';
import { CompanyProfile } from '../../types';

interface CompanySetupModalProps {
  isOpen: boolean;
  onComplete: () => void;
}

export const CompanySetupModal: React.FC<CompanySetupModalProps> = ({ isOpen, onComplete }) => {
  const { saveCompanyProfile } = useBuilderData();

  const [form, setForm] = useState<CompanyProfile>({
    name: '',
    logo: '',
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

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.name.trim() || !form.owner_name.trim() || !form.phone.trim() || !form.email.trim()) {
      alert('Please fill in company name, owner name, phone, and email.');
      return;
    }
    saveCompanyProfile(form);
    onComplete();
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/90 backdrop-blur-md p-4 overflow-y-auto">
      <div className="w-full max-w-2xl rounded-3xl border border-slate-800 bg-slate-900 shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-200 my-8">
        {/* Header */}
        <div className="bg-gradient-to-r from-amber-500/20 via-slate-900 to-slate-950 p-6 border-b border-slate-800">
          <div className="flex items-center gap-3 mb-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/20">
              <Building2 className="h-6 w-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500 text-slate-950 uppercase">
                  Step 1 of 2
                </span>
                <h2 className="text-lg font-bold text-white">Setup Your Construction Company Profile</h2>
              </div>
              <p className="text-xs text-slate-400">Enter your official builder & real estate corporate details to start managing projects</p>
            </div>
          </div>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="p-6 space-y-4 text-xs">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Company / Builder Name *</label>
              <input
                required
                type="text"
                placeholder="e.g. Prestige Infra Developers Ltd"
                value={form.name}
                onChange={e => setForm({ ...form, name: e.target.value })}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-slate-300 font-semibold mb-1">Company Legal Entity Type</label>
              <select
                value={form.company_type}
                onChange={e => setForm({ ...form, company_type: e.target.value })}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 focus:border-amber-500 focus:outline-none"
              >
                <option value="Private Limited">Private Limited (Pvt Ltd)</option>
                <option value="Limited Liability Partnership">Limited Liability Partnership (LLP)</option>
                <option value="Partnership Firm">Partnership Firm</option>
                <option value="Sole Proprietorship">Sole Proprietorship</option>
                <option value="Public Limited">Public Limited</option>
              </select>
            </div>

            <div>
              <label className="block text-slate-300 font-semibold mb-1">Owner / Managing Director Name *</label>
              <input
                required
                type="text"
                placeholder="e.g. Rajesh Singhania"
                value={form.owner_name}
                onChange={e => setForm({ ...form, owner_name: e.target.value })}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-slate-300 font-semibold mb-1">Official GSTIN Number</label>
              <input
                type="text"
                placeholder="e.g. 27AAAAA0000A1Z5"
                value={form.gstin}
                onChange={e => setForm({ ...form, gstin: e.target.value })}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 placeholder-slate-500 font-mono focus:border-amber-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-slate-300 font-semibold mb-1">Corporate Phone Number *</label>
              <input
                required
                type="tel"
                placeholder="+91 98765 43210"
                value={form.phone}
                onChange={e => setForm({ ...form, phone: e.target.value })}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-slate-300 font-semibold mb-1">Corporate Email Address *</label>
              <input
                required
                type="email"
                placeholder="contact@prestigeinfra.com"
                value={form.email}
                onChange={e => setForm({ ...form, email: e.target.value })}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-slate-300 font-semibold mb-1">Head Office Address</label>
            <input
              type="text"
              placeholder="Suite 401, Tech Park Avenue, Near City Center"
              value={form.office_address}
              onChange={e => setForm({ ...form, office_address: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-slate-300 font-semibold mb-1">City</label>
              <input
                type="text"
                placeholder="Mumbai / Bengaluru / Pune"
                value={form.city}
                onChange={e => setForm({ ...form, city: e.target.value })}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-slate-300 font-semibold mb-1">State</label>
              <input
                type="text"
                placeholder="Maharashtra / Karnataka"
                value={form.state}
                onChange={e => setForm({ ...form, state: e.target.value })}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Website URL</label>
              <input
                type="url"
                placeholder="https://www.builderwebsite.com"
                value={form.website}
                onChange={e => setForm({ ...form, website: e.target.value })}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="pt-4 border-t border-slate-800 flex items-center justify-between">
            <span className="text-[11px] text-slate-500">
              You can update company settings anytime from the Settings panel.
            </span>
            <button
              type="submit"
              className="px-6 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 active:scale-95 transition flex items-center gap-2 shadow-lg shadow-amber-500/20"
            >
              <span>Continue to Create Project</span>
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
