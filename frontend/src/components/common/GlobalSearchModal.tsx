import React, { useState } from 'react';
import { useBuilderData } from '../../context/BuilderDataContext';
import { Search, X, Building, Building2, User, HardHat, Layers, DollarSign, FolderKanban } from 'lucide-react';
import { formatINR } from '../../utils/formatters';

interface GlobalSearchModalProps {
  isOpen: boolean;
  onClose: () => void;
  onNavigate: (tab: string) => void;
}

export const GlobalSearchModal: React.FC<GlobalSearchModalProps> = ({ isOpen, onClose, onNavigate }) => {
  const { projects, towers, units, customers, workers, contractors, materials, tasks, expenses } = useBuilderData();
  const [query, setQuery] = useState('');

  if (!isOpen) return null;

  const q = query.toLowerCase().trim();

  const matchedProjects = q ? projects.filter(p => p.name.toLowerCase().includes(q) || p.project_code.toLowerCase().includes(q)) : [];
  const matchedTowers = q ? towers.filter(t => t.name.toLowerCase().includes(q)) : [];
  const matchedUnits = q ? units.filter(u => u.flat_no.toLowerCase().includes(q) || u.bhk.toLowerCase().includes(q)) : [];
  const matchedCustomers = q ? customers.filter(c => c.name.toLowerCase().includes(q) || c.phone.includes(q)) : [];
  const matchedWorkers = q ? workers.filter(w => w.name.toLowerCase().includes(q) || w.role.toLowerCase().includes(q)) : [];
  const matchedContractors = q ? contractors.filter(c => c.name.toLowerCase().includes(q) || c.category.toLowerCase().includes(q)) : [];
  const matchedMaterials = q ? materials.filter(m => m.name.toLowerCase().includes(q)) : [];
  const matchedTasks = q ? tasks.filter(t => t.name.toLowerCase().includes(q)) : [];

  const totalResults = matchedProjects.length + matchedTowers.length + matchedUnits.length + matchedCustomers.length + matchedWorkers.length + matchedContractors.length + matchedMaterials.length + matchedTasks.length;

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center bg-black/80 backdrop-blur-sm p-4 pt-20">
      <div className="w-full max-w-2xl rounded-3xl border border-slate-800 bg-slate-900 shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        {/* Search Bar */}
        <div className="p-4 border-b border-slate-800 flex items-center gap-3">
          <Search className="h-5 w-5 text-amber-400" />
          <input
            autoFocus
            type="text"
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder="Search projects, towers, flats, customers, workforce, contractors..."
            className="w-full bg-transparent text-sm text-slate-100 placeholder-slate-500 focus:outline-none"
          />
          <button onClick={onClose} className="p-1 text-slate-500 hover:text-white"><X className="h-5 w-5" /></button>
        </div>

        {/* Results List */}
        <div className="max-h-96 overflow-y-auto p-4 space-y-4 text-xs">
          {!q && (
            <div className="text-center py-8 text-slate-500">
              Type to search across your registered construction and real-estate records.
            </div>
          )}

          {q && totalResults === 0 && (
            <div className="text-center py-8 text-slate-500">
              No matching records found for "{query}".
            </div>
          )}

          {matchedProjects.length > 0 && (
            <div className="space-y-1">
              <span className="text-[10px] font-bold text-amber-400 uppercase">Projects</span>
              {matchedProjects.map(p => (
                <div key={p.id} onClick={() => { onNavigate('projects'); onClose(); }} className="p-2.5 rounded-xl bg-slate-950 border border-slate-800/80 hover:border-amber-500 cursor-pointer flex justify-between">
                  <span className="font-bold text-white">{p.name} ({p.project_code})</span>
                  <span className="text-slate-400">{p.location}</span>
                </div>
              ))}
            </div>
          )}

          {matchedUnits.length > 0 && (
            <div className="space-y-1">
              <span className="text-[10px] font-bold text-blue-400 uppercase">Flats / Inventory</span>
              {matchedUnits.map(u => (
                <div key={u.id} onClick={() => { onNavigate('inventory'); onClose(); }} className="p-2.5 rounded-xl bg-slate-950 border border-slate-800/80 hover:border-blue-500 cursor-pointer flex justify-between">
                  <span className="font-bold text-white">{u.flat_no} • {u.bhk}</span>
                  <span className="text-emerald-400 font-mono">{formatINR(u.total_price)}</span>
                </div>
              ))}
            </div>
          )}

          {matchedCustomers.length > 0 && (
            <div className="space-y-1">
              <span className="text-[10px] font-bold text-emerald-400 uppercase">Customers & Bookings</span>
              {matchedCustomers.map(c => (
                <div key={c.id} onClick={() => { onNavigate('sales'); onClose(); }} className="p-2.5 rounded-xl bg-slate-950 border border-slate-800/80 hover:border-emerald-500 cursor-pointer flex justify-between">
                  <span className="font-bold text-white">{c.name}</span>
                  <span className="text-slate-400">{c.phone}</span>
                </div>
              ))}
            </div>
          )}

          {matchedWorkers.length > 0 && (
            <div className="space-y-1">
              <span className="text-[10px] font-bold text-purple-400 uppercase">Workforce</span>
              {matchedWorkers.map(w => (
                <div key={w.id} onClick={() => { onNavigate('workforce'); onClose(); }} className="p-2.5 rounded-xl bg-slate-950 border border-slate-800/80 hover:border-purple-500 cursor-pointer flex justify-between">
                  <span className="font-bold text-white">{w.name} ({w.role})</span>
                  <span className="text-slate-400 font-mono">{w.worker_code}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
