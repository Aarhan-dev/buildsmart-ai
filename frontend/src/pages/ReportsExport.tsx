import React from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Printer, Download, Building2, CheckCircle2 } from 'lucide-react';
import { formatINR, formatDate } from '../utils/formatters';

export const ReportsExport: React.FC = () => {
  const { company, selectedProject, metrics, towers, units, customers, expenses } = useBuilderData();

  const handlePrint = () => {
    window.print();
  };

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  return (
    <div className="p-6 max-w-4xl mx-auto space-y-6 text-xs">
      <div className="flex items-center justify-between pb-4 border-b border-slate-800 no-print">
        <div>
          <h2 className="text-xl font-black text-white">Executive Project Audit Report</h2>
          <p className="text-slate-400">Printable construction and sales statement</p>
        </div>
        <button
          onClick={handlePrint}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-2 shadow-lg shadow-amber-500/20"
        >
          <Printer className="h-4 w-4" /> Print / Export PDF
        </button>
      </div>

      {/* Printable Sheet */}
      <div className="p-8 rounded-3xl border border-slate-800 bg-slate-900 space-y-6 print:border-none print:bg-white print:text-black">
        <div className="flex items-center justify-between pb-4 border-b border-slate-800 print:border-black">
          <div>
            <h1 className="text-xl font-black text-white print:text-black">{company?.name || 'BuildSmart AI Developer'}</h1>
            <div className="text-slate-400 print:text-gray-600 text-[11px]">{company?.office_address} {company?.city} • GSTIN: {company?.gstin || 'N/A'}</div>
          </div>
          <div className="text-right">
            <div className="text-xs font-bold text-amber-400 print:text-black uppercase">Project Audit</div>
            <div className="text-slate-400 print:text-gray-600 text-[10px]">Generated on {new Date().toLocaleDateString('en-IN')}</div>
          </div>
        </div>

        <div className="space-y-1">
          <h2 className="text-base font-bold text-white print:text-black">{selectedProject.name} ({selectedProject.project_code})</h2>
          <p className="text-slate-400 print:text-gray-600">{selectedProject.location} • RERA: {selectedProject.rera_number || 'N/A'}</p>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 p-4 rounded-2xl bg-slate-950 border border-slate-800 print:bg-gray-100 print:border-gray-300">
          <div>
            <span className="text-slate-500 print:text-gray-600">Total Units:</span>
            <div className="font-bold text-white print:text-black text-sm">{metrics.totalUnits} Units</div>
          </div>
          <div>
            <span className="text-slate-500 print:text-gray-600">Agreement Value:</span>
            <div className="font-bold text-amber-400 print:text-black text-sm">{formatINR(metrics.agreementValue)}</div>
          </div>
          <div>
            <span className="text-slate-500 print:text-gray-600">Total Collected:</span>
            <div className="font-bold text-emerald-400 print:text-black text-sm">{formatINR(metrics.collectedAmount)}</div>
          </div>
          <div>
            <span className="text-slate-500 print:text-gray-600">Outstanding Due:</span>
            <div className="font-bold text-rose-400 print:text-black text-sm">{formatINR(metrics.outstandingAmount)}</div>
          </div>
        </div>

        <div className="space-y-2">
          <h3 className="font-bold text-white print:text-black text-sm">Building Wings & Progress</h3>
          <div className="divide-y divide-slate-800 print:divide-gray-300 border border-slate-800 print:border-gray-300 rounded-xl overflow-hidden">
            {towers.map(t => (
              <div key={t.id} className="p-3 flex justify-between">
                <span className="font-bold text-slate-200 print:text-black">{t.name} ({t.floors_count} Floors, {t.units_count} Units)</span>
                <span className="font-mono text-amber-400 print:text-black font-bold">{t.current_progress}% Complete</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
