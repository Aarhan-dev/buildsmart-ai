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
