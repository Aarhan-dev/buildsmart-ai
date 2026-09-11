import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { FolderPlus, ArrowRight, ShieldCheck, DollarSign, Calendar, MapPin, Building } from 'lucide-react';
import { ProjectType } from '../../types';
import { projectService } from '../../services/projectService';

interface CreateFirstProjectModalProps {
  isOpen: boolean;
  onClose?: () => void;
  onProjectCreated: (projectId: string) => void;
}

export const CreateFirstProjectModal: React.FC<CreateFirstProjectModalProps> = ({ isOpen, onClose, onProjectCreated }) => {
  const { addProject, updateProject } = useBuilderData();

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

  const handleSubmit = async (e: React.FormEvent) => {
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

    // Sync to backend relational project asynchronously
    try {
      const backendProject = await projectService.create({
        project_code: created.project_code,
        name: created.name,
        client: created.name,
        location: created.location,
        project_type: created.project_type,
        start_date: created.start_date,
        expected_end_date: created.expected_end_date,
        budget: created.budget,
        description: created.description,
        cover_image: created.cover_image
      });
      if (backendProject && backendProject.id) {
        updateProject(created.id, { backend_project_id: Number(backendProject.id) });
      }
    } catch (err) {
      console.error('[CreateFirstProjectModal] Backend project sync error (local workspace project preserved):', err);
    }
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
