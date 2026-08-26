import React from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Sparkles, AlertTriangle, TrendingUp, CheckCircle2, DollarSign } from 'lucide-react';
import { formatINR } from '../utils/formatters';

export const AIInsightsPage: React.FC = () => {
  const { selectedProject, metrics, units, materials, tasks, expenses } = useBuilderData();

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  const lowStockMats = materials.filter(m => m.current_stock < m.min_stock_level);
  const delayedTasks = tasks.filter(t => t.status === 'delayed');
  const soldPct = metrics.totalUnits > 0 ? Math.round(((metrics.bookedUnits + metrics.soldUnits) / metrics.totalUnits) * 100) : 0;

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-amber-400" />
            AI Intelligence & Discrepancy Analysis
          </h2>
          <p className="text-slate-400">
            Real-time automated correlations based on your actual site data for <strong className="text-slate-200">{selectedProject.name}</strong>
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Sales Velocity */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-2">
          <div className="flex items-center gap-2 text-amber-400 font-bold">
            <TrendingUp className="h-4 w-4" /> Sales Absorption Rate
          </div>
          <div className="text-2xl font-black text-white">{soldPct}% Inventory Absorbed</div>
          <p className="text-slate-400 text-[11px]">
            {metrics.bookedUnits + metrics.soldUnits} of {metrics.totalUnits} flats booked. Total agreement value locked: {formatINR(metrics.agreementValue)}.
          </p>
        </div>

        {/* Material Buffer */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-2">
          <div className="flex items-center gap-2 text-rose-400 font-bold">
            <AlertTriangle className="h-4 w-4" /> Material Stock Risk
          </div>
          <div className="text-2xl font-black text-white">{lowStockMats.length} Buffer Alerts</div>
          <p className="text-slate-400 text-[11px]">
            {lowStockMats.length > 0 ? `${lowStockMats.map(m => m.name).join(', ')} below minimum threshold.` : 'All material inventory buffers within healthy margins.'}
          </p>
        </div>

        {/* Schedule Discrepancy */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5 space-y-2">
          <div className="flex items-center gap-2 text-blue-400 font-bold">
            <CheckCircle2 className="h-4 w-4" /> Work Package Health
          </div>
          <div className="text-2xl font-black text-white">{delayedTasks.length} Delayed Tasks</div>
          <p className="text-slate-400 text-[11px]">
            {delayedTasks.length > 0 ? `${delayedTasks.length} activities require contractor acceleration.` : 'Construction activities proceeding on target schedule.'}
          </p>
        </div>
      </div>
    </div>
  );
};
