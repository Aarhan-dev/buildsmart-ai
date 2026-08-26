import os
from pathlib import Path

def write(filepath, content):
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"Wrote {filepath}")

# 1. src/components/onboarding/CompanySetupModal.tsx
write("frontend/src/components/onboarding/CompanySetupModal.tsx", '''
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
''')

# 2. src/components/onboarding/CreateFirstProjectModal.tsx
write("frontend/src/components/onboarding/CreateFirstProjectModal.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { FolderPlus, ArrowRight, ShieldCheck, DollarSign, Calendar, MapPin, Building } from 'lucide-react';
import { ProjectType } from '../../types';

interface CreateFirstProjectModalProps {
  isOpen: boolean;
  onClose?: () => void;
  onProjectCreated: (projectId: string) => void;
}

export const CreateFirstProjectModal: React.FC<CreateFirstProjectModalProps> = ({ isOpen, onClose, onProjectCreated }) => {
  const { addProject } = useBuilderData();

  const [form, setForm] = useState({
    name: '',
    project_code: '',
    project_type: 'Residential' as ProjectType,
    location: '',
    address: '',
    city: 'Mumbai',
    state: 'Maharashtra',
    rera_number: '',
    start_date: new Date().toISOString().split('T')[0],
    expected_end_date: '2027-12-31',
    budget: 25000000,
    project_manager: '',
    description: '',
    cover_image: 'https://images.unsplash.com/photo-1541888946425-d0fbb18086f6?w=800&auto=format&fit=crop&q=80'
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.name.trim()) {
      alert('Please enter a Project Name');
      return;
    }

    const code = form.project_code.trim() || `PRJ-${form.name.substring(0, 3).toUpperCase()}-01`;

    const created = addProject({
      name: form.name.trim(),
      project_code: code,
      project_type: form.project_type,
      location: form.location.trim() || form.city,
      address: form.address,
      city: form.city,
      state: form.state,
      rera_number: form.rera_number.trim(),
      start_date: form.start_date,
      expected_end_date: form.expected_end_date,
      budget: Number(form.budget) || 0,
      project_manager: form.project_manager.trim(),
      description: form.description,
      cover_image: form.cover_image
    });

    onProjectCreated(created.id);
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/90 backdrop-blur-md p-4 overflow-y-auto">
      <div className="w-full max-w-2xl rounded-3xl border border-slate-800 bg-slate-900 shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-200 my-8">
        {/* Header */}
        <div className="bg-gradient-to-r from-amber-500/20 via-slate-900 to-slate-950 p-6 border-b border-slate-800">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/20">
              <FolderPlus className="h-6 w-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500 text-slate-950 uppercase">
                  Project Creation
                </span>
                <h2 className="text-lg font-bold text-white">Create Your Construction Project</h2>
              </div>
              <p className="text-xs text-slate-400">Configure project baseline, RERA details, location, and capital budget</p>
            </div>
          </div>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="p-6 space-y-4 text-xs">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Project Name *</label>
              <input
                required
                type="text"
                placeholder="e.g. Skyline Heights Residency"
                value={form.name}
                onChange={e => setForm({ ...form, name: e.target.value })}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none font-medium"
              />
            </div>

            <div>
              <label className="block text-slate-300 font-semibold mb-1">Project Code / Short ID</label>
              <input
                type="text"
                placeholder="e.g. PRJ-SKH-01"
                value={form.project_code}
                onChange={e => setForm({ ...form, project_code: e.target.value })}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 placeholder-slate-500 font-mono focus:border-amber-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-slate-300 font-semibold mb-1">Project Category / Type</label>
              <select
                value={form.project_type}
                onChange={e => setForm({ ...form, project_type: e.target.value as ProjectType })}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 focus:border-amber-500 focus:outline-none"
              >
                <option value="Residential">Residential (Apartments & Towers)</option>
                <option value="Commercial">Commercial (Offices & Retail)</option>
                <option value="Mixed Use">Mixed Use (Commercial + Residential)</option>
                <option value="Villa">Luxury Gated Villas</option>
                <option value="Township">Integrated Mega Township</option>
                <option value="Redevelopment">Urban Society Redevelopment</option>
                <option value="Industrial">Industrial & Logistics Park</option>
              </select>
            </div>

            <div>
              <label className="block text-slate-300 font-semibold mb-1">RERA Registration Number</label>
              <input
                type="text"
                placeholder="e.g. P51800012345"
                value={form.rera_number}
                onChange={e => setForm({ ...form, rera_number: e.target.value })}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 placeholder-slate-500 font-mono focus:border-amber-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-slate-300 font-semibold mb-1">Site Location / Area *</label>
              <input
                required
                type="text"
                placeholder="e.g. Sector 18, Kharghar / Whitefield"
                value={form.location}
                onChange={e => setForm({ ...form, location: e.target.value })}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-slate-300 font-semibold mb-1">Total Project Budget (₹ INR) *</label>
              <input
                required
                type="number"
                placeholder="e.g. 50000000"
                value={form.budget}
                onChange={e => setForm({ ...form, budget: Number(e.target.value) })}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 font-mono focus:border-amber-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-slate-300 font-semibold mb-1">Construction Start Date</label>
              <input
                type="date"
                required
                value={form.start_date}
                onChange={e => setForm({ ...form, start_date: e.target.value })}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 focus:border-amber-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-slate-300 font-semibold mb-1">Expected Completion Date</label>
              <input
                type="date"
                required
                value={form.expected_end_date}
                onChange={e => setForm({ ...form, expected_end_date: e.target.value })}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 focus:border-amber-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-slate-300 font-semibold mb-1">Lead Project Manager Name</label>
            <input
              type="text"
              placeholder="e.g. Amit Verma (Senior Project Head)"
              value={form.project_manager}
              onChange={e => setForm({ ...form, project_manager: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-slate-300 font-semibold mb-1">Project Scope & Specifications</label>
            <textarea
              rows={2}
              placeholder="e.g. 2 Towers, G+24 Storeys, 180 Premium 2 & 3 BHK flats with clubhouse and podium parking..."
              value={form.description}
              onChange={e => setForm({ ...form, description: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
            />
          </div>

          <div className="pt-4 border-t border-slate-800 flex items-center justify-between">
            {onClose ? (
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 hover:bg-slate-700"
              >
                Cancel
              </button>
            ) : <span className="text-[11px] text-slate-500">You will be taken to the 9-Step Project Setup Wizard.</span>}

            <button
              type="submit"
              className="px-6 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 active:scale-95 transition flex items-center gap-2 shadow-lg shadow-amber-500/20"
            >
              <span>Create Project →</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
''')

# 3. src/components/onboarding/ProjectWizardModal.tsx
write("frontend/src/components/onboarding/ProjectWizardModal.tsx", '''
import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { 
  Building2, Layers, CheckCircle2, ArrowRight, ArrowLeft, X, 
  Users, HardHat, ShieldCheck, DollarSign, Calendar, Plus, Trash2
} from 'lucide-react';

interface ProjectWizardModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const ProjectWizardModal: React.FC<ProjectWizardModalProps> = ({ isOpen, onClose }) => {
  const { 
    selectedProject, updateProject, towers, addTower, 
    bulkGenerateFloors, bulkGenerateUnits, addWorker, 
    addContractor, addVendor, addMilestone 
  } = useBuilderData();

  const [step, setStep] = useState(1);

  // Step 2 Tower State
  const [towerName, setTowerName] = useState('Tower A');
  const [towerFloors, setTowerFloors] = useState(15);
  const [towerUnitsPerFloor, setTowerUnitsPerFloor] = useState(4);
  const [towerBHK, setTowerBHK] = useState('2 BHK');
  const [towerCarpet, setTowerCarpet] = useState(650);
  const [towerBasePrice, setTowerBasePrice] = useState(6000000);

  // Step 5 Team State
  const [workerName, setWorkerName] = useState('');
  const [workerRole, setWorkerRole] = useState('Mason');
  const [workerPhone, setWorkerPhone] = useState('');

  // Step 6 Contractor State
  const [contractorName, setContractorName] = useState('');
  const [contractorTrade, setContractorTrade] = useState('Civil & RCC Structural');
  const [contractorValue, setContractorValue] = useState(5000000);

  // Step 7 Vendor State
  const [vendorName, setVendorName] = useState('');
  const [vendorCategory, setVendorCategory] = useState('Ready-Mix Concrete & Cement');

  // Step 9 Milestone State
  const [milestoneName, setMilestoneName] = useState('Foundation & Raft Slab Casting');
  const [milestoneDate, setMilestoneDate] = useState('2026-11-30');

  if (!isOpen || !selectedProject) return null;

  const totalSteps = 9;

  const handleNext = () => {
    if (selectedProject) {
      updateProject(selectedProject.id, {
        setup_completed_steps: Math.max(selectedProject.setup_completed_steps || 1, step + 1)
      });
    }
    if (step < totalSteps) {
      setStep(step + 1);
    } else {
      onClose();
    }
  };

  const handleAddTowerAndGenerate = () => {
    const createdTower = addTower({
      project_id: selectedProject.id,
      name: towerName.trim() || 'Tower A',
      floors_count: Number(towerFloors),
      units_count: Number(towerFloors) * Number(towerUnitsPerFloor),
      tower_type: 'Residential',
      current_progress: 0
    });

    bulkGenerateFloors(createdTower.id, Number(towerFloors), Number(towerUnitsPerFloor));
    bulkGenerateUnits({
      projectId: selectedProject.id,
      towerId: createdTower.id,
      startFloor: 1,
      endFloor: Number(towerFloors),
      flatsPerFloor: Number(towerUnitsPerFloor),
      bhk: towerBHK,
      carpetArea: Number(towerCarpet),
      basePrice: Number(towerBasePrice),
      otherCharges: 400000
    });

    alert(`✅ Created ${createdTower.name} with ${towerFloors} floors and ${Number(towerFloors) * Number(towerUnitsPerFloor)} units!`);
    handleNext();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/90 backdrop-blur-md p-4 overflow-y-auto">
      <div className="w-full max-w-3xl rounded-3xl border border-slate-800 bg-slate-900 shadow-2xl overflow-hidden animate-in fade-in duration-200 my-8 flex flex-col">
        {/* Wizard Header Strip */}
        <div className="bg-slate-950 p-6 border-b border-slate-800">
          <div className="flex items-center justify-between mb-4">
            <div>
              <span className="text-[10px] font-bold text-amber-400 uppercase tracking-widest">
                Project Setup Wizard
              </span>
              <h2 className="text-lg font-black text-white">{selectedProject.name}</h2>
            </div>
            <div className="flex items-center gap-3">
              <span className="text-xs font-bold text-slate-300 font-mono">
                Step {step} of {totalSteps} completed
              </span>
              <button onClick={onClose} className="p-1 rounded-lg text-slate-500 hover:text-white">
                <X className="h-5 w-5" />
              </button>
            </div>
          </div>

          {/* Progress Bar */}
          <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
            <div 
              className="h-full bg-gradient-to-r from-amber-500 to-orange-500 transition-all duration-300 rounded-full"
              style={{ width: `${(step / totalSteps) * 100}%` }}
            />
          </div>
        </div>

        {/* Wizard Step Body */}
        <div className="p-6 flex-1 space-y-6 text-xs min-h-[360px]">
          {/* Step 1: Project Information Overview */}
          {step === 1 && (
            <div className="space-y-4">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" /> Step 1: Project Baseline Information
              </h3>
              <p className="text-slate-400">Review your registered project parameters:</p>
              <div className="grid grid-cols-2 gap-3 p-4 rounded-2xl bg-slate-950 border border-slate-800">
                <div><span className="text-slate-500">Project Code:</span> <div className="font-bold text-slate-200">{selectedProject.project_code}</div></div>
                <div><span className="text-slate-500">Type:</span> <div className="font-bold text-amber-400">{selectedProject.project_type}</div></div>
                <div><span className="text-slate-500">Location:</span> <div className="font-bold text-slate-200">{selectedProject.location}</div></div>
                <div><span className="text-slate-500">RERA No:</span> <div className="font-mono text-slate-300">{selectedProject.rera_number || 'N/A'}</div></div>
                <div><span className="text-slate-500">Start Date:</span> <div className="font-bold text-slate-200">{selectedProject.start_date}</div></div>
                <div><span className="text-slate-500">Target Completion:</span> <div className="font-bold text-slate-200">{selectedProject.expected_end_date}</div></div>
              </div>
            </div>
          )}

          {/* Step 2: Add Towers / Buildings & Bulk Generate */}
          {step === 2 && (
            <div className="space-y-4">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <Building2 className="h-4 w-4 text-amber-400" /> Step 2: Add Towers & Buildings
              </h3>
              <p className="text-slate-400">Configure building wings and automatically generate floors & flat inventory:</p>
              
              <div className="grid grid-cols-2 gap-3 p-4 rounded-2xl bg-slate-950 border border-slate-800">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Tower / Wing Name</label>
                  <input value={towerName} onChange={e => setTowerName(e.target.value)} placeholder="e.g. Tower A" className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Number of Storeys / Floors</label>
                  <input type="number" value={towerFloors} onChange={e => setTowerFloors(Number(e.target.value))} className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Flats per Floor</label>
                  <input type="number" value={towerUnitsPerFloor} onChange={e => setTowerUnitsPerFloor(Number(e.target.value))} className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Default Flat Type (BHK)</label>
                  <select value={towerBHK} onChange={e => setTowerBHK(e.target.value)} className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-100">
                    <option value="1 BHK">1 BHK</option>
                    <option value="2 BHK">2 BHK</option>
                    <option value="3 BHK">3 BHK</option>
                    <option value="4 BHK">4 BHK</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Carpet Area (sq.ft)</label>
                  <input type="number" value={towerCarpet} onChange={e => setTowerCarpet(Number(e.target.value))} className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Base Price (₹ INR)</label>
                  <input type="number" value={towerBasePrice} onChange={e => setTowerBasePrice(Number(e.target.value))} className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-100" />
                </div>
              </div>

              <button
                type="button"
                onClick={handleAddTowerAndGenerate}
                className="w-full py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 transition flex items-center justify-center gap-2"
              >
                <span>+ Create {towerName} & Generate {towerFloors * towerUnitsPerFloor} Flats</span>
              </button>
            </div>
          )}

          {/* Step 3: Floor Configuration */}
          {step === 3 && (
            <div className="space-y-4">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <Layers className="h-4 w-4 text-blue-400" /> Step 3: Configure Floor Typology
              </h3>
              <p className="text-slate-400">Floors have been generated for your towers. You can customize ground lobby, podium parking, and residential levels.</p>
              <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 text-center py-8">
                <div className="font-bold text-emerald-400 text-sm">✅ Floors Initialized</div>
                <p className="text-slate-400 mt-1">You can fine-tune specific floor construction progress inside the Towers module anytime.</p>
              </div>
            </div>
          )}

          {/* Step 4: Unit / Flat Inventory Matrix */}
          {step === 4 && (
            <div className="space-y-4">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <Building2 className="h-4 w-4 text-emerald-400" /> Step 4: Flat & Unit Inventory Matrix
              </h3>
              <p className="text-slate-400">Your unit inventory is set to Available status and ready for customer sales booking and token collection.</p>
              <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 text-center py-8">
                <div className="font-bold text-white text-sm">Inventory Matrix Active</div>
                <p className="text-slate-400 mt-1">Available flats can be assigned with Agreement Value, Payment Plans, and Buyer Agreements.</p>
              </div>
            </div>
          )}

          {/* Step 5: Add Project Team */}
          {step === 5 && (
            <div className="space-y-4">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <Users className="h-4 w-4 text-purple-400" /> Step 5: Add Project Site Workforce
              </h3>
              <p className="text-slate-400">Register lead site engineers, masons, welders, and safety supervisors:</p>
              <div className="grid grid-cols-3 gap-3 p-4 rounded-2xl bg-slate-950 border border-slate-800">
                <div>
                  <label className="block text-slate-400 mb-1">Worker / Staff Name</label>
                  <input value={workerName} onChange={e => setWorkerName(e.target.value)} placeholder="e.g. Rajesh Kumar" className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Role / Trade</label>
                  <select value={workerRole} onChange={e => setWorkerRole(e.target.value)} className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-100">
                    <option value="Site Engineer">Site Engineer</option>
                    <option value="Lead Mason">Lead Mason</option>
                    <option value="Structural Welder">Structural Welder</option>
                    <option value="Electrician">Electrician</option>
                    <option value="Plumber">Plumber</option>
                    <option value="Safety Supervisor">Safety Supervisor</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Phone</label>
                  <input value={workerPhone} onChange={e => setWorkerPhone(e.target.value)} placeholder="+91 98765 00000" className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-100" />
                </div>
              </div>
              <button
                type="button"
                onClick={() => {
                  if (workerName.trim()) {
                    addWorker({
                      project_id: selectedProject.id,
                      worker_code: `WRK-${Date.now().toString().slice(-4)}`,
                      name: workerName.trim(),
                      role: workerRole,
                      phone: workerPhone,
                      joining_date: new Date().toISOString().split('T')[0],
                      status: 'active',
                      is_currently_on_site: true,
                      safety_violations_count: 0
                    });
                    setWorkerName('');
                    alert('Worker added!');
                  }
                }}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-amber-400 font-bold"
              >
                + Add Worker to Roster
              </button>
            </div>
          )}

          {/* Step 6: Add Contractors */}
          {step === 6 && (
            <div className="space-y-4">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <HardHat className="h-4 w-4 text-amber-400" /> Step 6: Add Trade Contractors
              </h3>
              <p className="text-slate-400">Engage specialized civil, electrical, and MEP structural contracting partners:</p>
              <div className="grid grid-cols-3 gap-3 p-4 rounded-2xl bg-slate-950 border border-slate-800">
                <div>
                  <label className="block text-slate-400 mb-1">Contractor Firm Name</label>
                  <input value={contractorName} onChange={e => setContractorName(e.target.value)} placeholder="e.g. Apex Civil Works" className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Trade Category</label>
                  <input value={contractorTrade} onChange={e => setContractorTrade(e.target.value)} className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Contract Value (₹)</label>
                  <input type="number" value={contractorValue} onChange={e => setContractorValue(Number(e.target.value))} className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-100" />
                </div>
              </div>
              <button
                type="button"
                onClick={() => {
                  if (contractorName.trim()) {
                    addContractor({
                      name: contractorName.trim(),
                      company: contractorName.trim(),
                      phone: '+91 90000 00000',
                      category: contractorTrade,
                      contract_value: Number(contractorValue),
                      assigned_project_id: selectedProject.id,
                      amount_paid: 0
                    });
                    setContractorName('');
                    alert('Contractor added!');
                  }
                }}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-amber-400 font-bold"
              >
                + Register Contractor
              </button>
            </div>
          )}

          {/* Step 7: Add Vendors */}
          {step === 7 && (
            <div className="space-y-4">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <Building2 className="h-4 w-4 text-emerald-400" /> Step 7: Add Raw Material Vendors
              </h3>
              <p className="text-slate-400">Add suppliers for concrete, TMT steel rebar, sand, aggregates, and masonry blocks:</p>
              <div className="grid grid-cols-2 gap-3 p-4 rounded-2xl bg-slate-950 border border-slate-800">
                <div>
                  <label className="block text-slate-400 mb-1">Vendor / Supplier Name</label>
                  <input value={vendorName} onChange={e => setVendorName(e.target.value)} placeholder="e.g. UltraTech Cement Depot" className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Supply Category</label>
                  <input value={vendorCategory} onChange={e => setVendorCategory(e.target.value)} className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-100" />
                </div>
              </div>
              <button
                type="button"
                onClick={() => {
                  if (vendorName.trim()) {
                    addVendor({
                      name: vendorName.trim(),
                      company: vendorName.trim(),
                      phone: '+91 91111 22222',
                      category: vendorCategory
                    });
                    setVendorName('');
                    alert('Vendor added!');
                  }
                }}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-amber-400 font-bold"
              >
                + Register Vendor
              </button>
            </div>
          )}

          {/* Step 8: Set Project Budget */}
          {step === 8 && (
            <div className="space-y-4">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <DollarSign className="h-4 w-4 text-emerald-400" /> Step 8: Set Project Capital Budget
              </h3>
              <p className="text-slate-400">Total capital budget currently allocated:</p>
              <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 flex items-center justify-between">
                <div>
                  <span className="text-slate-400">Project Baseline Budget</span>
                  <div className="text-xl font-bold text-emerald-400 mt-1">₹{selectedProject.budget.toLocaleString()}</div>
                </div>
                <span className="text-slate-500 text-xs">Can be modified in Finance ledger anytime</span>
              </div>
            </div>
          )}

          {/* Step 9: Construction Milestones */}
          {step === 9 && (
            <div className="space-y-4">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <Calendar className="h-4 w-4 text-rose-400" /> Step 9: Define Engineering Milestones
              </h3>
              <p className="text-slate-400">Set key project delivery stages:</p>
              <div className="grid grid-cols-2 gap-3 p-4 rounded-2xl bg-slate-950 border border-slate-800">
                <div>
                  <label className="block text-slate-400 mb-1">Milestone Name</label>
                  <input value={milestoneName} onChange={e => setMilestoneName(e.target.value)} placeholder="e.g. Basement 1 Raft Pour" className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-100" />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Target Completion Date</label>
                  <input type="date" value={milestoneDate} onChange={e => setMilestoneDate(e.target.value)} className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-100" />
                </div>
              </div>
              <button
                type="button"
                onClick={() => {
                  if (milestoneName.trim()) {
                    addMilestone({
                      project_id: selectedProject.id,
                      name: milestoneName.trim(),
                      target_date: milestoneDate,
                      progress_pct: 0,
                      status: 'pending',
                      order_index: 1
                    });
                    setMilestoneName('');
                    alert('Milestone added!');
                  }
                }}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-amber-400 font-bold"
              >
                + Add Milestone
              </button>
            </div>
          )}
        </div>

        {/* Wizard Footer Controls */}
        <div className="bg-slate-950 p-4 border-t border-slate-800 flex items-center justify-between">
          <button
            type="button"
            disabled={step === 1}
            onClick={() => setStep(s => Math.max(1, s - 1))}
            className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 hover:bg-slate-700 disabled:opacity-30 flex items-center gap-1.5 text-xs font-semibold"
          >
            <ArrowLeft className="h-4 w-4" /> Previous
          </button>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleNext}
              className="px-4 py-2 rounded-xl text-slate-400 hover:text-white text-xs"
            >
              Skip Step
            </button>

            <button
              type="button"
              onClick={handleNext}
              className="px-6 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 active:scale-95 transition flex items-center gap-2 text-xs shadow-lg shadow-amber-500/20"
            >
              <span>{step === totalSteps ? 'Finish Project Setup ✓' : 'Save & Continue →'}</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
''')

print("Step 3: Created Onboarding Modals & 9-Step Project Wizard.")
