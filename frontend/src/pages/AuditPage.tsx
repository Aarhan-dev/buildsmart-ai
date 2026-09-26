import React, { useState, useEffect, useMemo, useCallback } from 'react';
import { 
  ShieldCheck, Search, Filter, RefreshCw, Download, 
  Clock, User, Layers, ArrowRight, Eye, X, AlertTriangle, 
  CheckCircle2, Info, ChevronRight, ArrowUpDown, Building, 
  DollarSign, FileText, Activity, ShieldAlert, SlidersHorizontal
} from 'lucide-react';
import { useBuilderData } from '../context/BuilderDataContext';
import { auditService } from '../services/auditService';
import { AuditLogEntry, AuditStats } from '../types';

export const AuditPage: React.FC = () => {
  const { activityLogs, selectedProject, projects, currentUser } = useBuilderData();
  
  const [serverLogs, setServerLogs] = useState<AuditLogEntry[]>([]);
  const [stats, setStats] = useState<AuditStats | null>(null);
  const [loading, setLoading] = useState(false);
  const [viewMode, setViewMode] = useState<'table' | 'timeline'>('table');
  
  // Filters
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedModule, setSelectedModule] = useState<string>('all');
  const [selectedProjectId, setSelectedProjectId] = useState<string>(selectedProject?.id || 'all');
  const [selectedStatus, setSelectedStatus] = useState<string>('all');
  
  // Drawer state
  const [selectedLog, setSelectedLog] = useState<AuditLogEntry | null>(null);
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);

  // Fetch server logs & stats
  const fetchLogs = useCallback(async () => {
    setLoading(true);
    try {
      const [logsRes, statsRes] = await Promise.allSettled([
        auditService.list({
          project_id: selectedProjectId !== 'all' ? selectedProjectId : undefined,
          module: selectedModule !== 'all' ? selectedModule : undefined,
          search: searchQuery.trim() || undefined,
          limit: 150
        }),
        auditService.getStats(selectedProjectId !== 'all' ? selectedProjectId : undefined)
      ]);

      if (logsRes.status === 'fulfilled' && logsRes.value.items) {
        setServerLogs(logsRes.value.items);
      }
      if (statsRes.status === 'fulfilled') {
        setStats(statsRes.value);
      }
    } catch (err) {
      console.warn('Failed to load audit logs from server, falling back to local logs:', err);
    } finally {
      setLoading(false);
    }
  }, [selectedProjectId, selectedModule, searchQuery]);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  // Merge server logs with local activityLogs if server has fewer
  const unifiedLogs = useMemo<AuditLogEntry[]>(() => {
    const map = new Map<string, AuditLogEntry>();

    // Add server logs
    serverLogs.forEach(log => {
      map.set(String(log.id), log);
    });

    // Merge local client activityLogs
    activityLogs.forEach(act => {
      const key = String(act.id);
      if (!map.has(key)) {
        map.set(key, {
          id: act.id,
          user_name: act.user_name || 'Builder Admin',
          action: act.action,
          module: 'General',
          project_id: act.project_id,
          description: act.details || `${act.action}: ${act.new_value || ''}`,
          old_value: act.previous_value,
          new_value: act.new_value,
          status: 'success',
          created_at: act.date
        });
      }
    });

    let combined = Array.from(map.values());

    // Apply Client-Side Filter if needed
    if (selectedModule !== 'all') {
      combined = combined.filter(l => (l.module || 'General').toLowerCase() === selectedModule.toLowerCase());
    }
    if (selectedProjectId !== 'all') {
      combined = combined.filter(l => String(l.project_id) === selectedProjectId);
    }
    if (selectedStatus !== 'all') {
      combined = combined.filter(l => (l.status || 'success').toLowerCase() === selectedStatus.toLowerCase());
    }
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      combined = combined.filter(l => 
        (l.description && l.description.toLowerCase().includes(q)) ||
        (l.action && l.action.toLowerCase().includes(q)) ||
        (l.user_name && l.user_name.toLowerCase().includes(q)) ||
        (l.entity_type && l.entity_type.toLowerCase().includes(q)) ||
        (l.module && l.module.toLowerCase().includes(q))
      );
    }

    // Sort descending by timestamp
    return combined.sort((a, b) => new Date(b.created_at || 0).getTime() - new Date(a.created_at || 0).getTime());
  }, [serverLogs, activityLogs, selectedModule, selectedProjectId, selectedStatus, searchQuery]);

  // Derived KPI Stats
  const totalCount = unifiedLogs.length;
  const financialCount = unifiedLogs.filter(l => (l.module === 'Finance' || l.action.toLowerCase().includes('payment') || l.action.toLowerCase().includes('expense') || l.action.toLowerCase().includes('budget'))).length;
  const opsCount = unifiedLogs.filter(l => (l.module === 'Operations' || l.module === 'Documents' || l.action.toLowerCase().includes('task') || l.action.toLowerCase().includes('worker') || l.action.toLowerCase().includes('report'))).length;
  const safetyCount = unifiedLogs.filter(l => (l.module === 'Safety' || l.module === 'Monitoring' || l.action.toLowerCase().includes('incident') || l.action.toLowerCase().includes('camera'))).length;

  const handleExportCSV = () => {
    if (unifiedLogs.length === 0) return;
    const headers = ['Timestamp', 'User', 'Module', 'Action', 'Project ID', 'Entity Type', 'Old Value', 'New Value', 'Description', 'Status'];
    const rows = unifiedLogs.map(l => [
      `"${new Date(l.created_at || Date.now()).toLocaleString('en-IN')}"`,
      `"${l.user_name || ''}"`,
      `"${l.module || 'General'}"`,
      `"${l.action}"`,
      `"${l.project_id || ''}"`,
      `"${l.entity_type || ''}"`,
      `"${(l.old_value || '').replace(/"/g, '""')}"`,
      `"${(l.new_value || '').replace(/"/g, '""')}"`,
      `"${(l.description || '').replace(/"/g, '""')}"`,
      `"${l.status || 'success'}"`
    ]);

    const csvContent = 'data:text/csv;charset=utf-8,' + [headers.join(','), ...rows.map(r => r.join(','))].join('\n');
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    link.setAttribute('download', `buildsmart_audit_logs_${new Date().toISOString().split('T')[0]}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const openLogDetails = (log: AuditLogEntry) => {
    setSelectedLog(log);
    setIsDrawerOpen(true);
  };

  const getModuleBadge = (mod: string = 'General') => {
    switch (mod.toLowerCase()) {
      case 'finance':
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"><DollarSign className="w-3 h-3" /> Finance</span>;
      case 'safety':
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium bg-rose-500/10 text-rose-400 border border-rose-500/20"><ShieldAlert className="w-3 h-3" /> Safety</span>;
      case 'operations':
      case 'documents':
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium bg-blue-500/10 text-blue-400 border border-blue-500/20"><Layers className="w-3 h-3" /> Operations</span>;
      case 'inventory':
      case 'projects':
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium bg-amber-500/10 text-amber-400 border border-amber-500/20"><Building className="w-3 h-3" /> Projects</span>;
      default:
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium bg-slate-800 text-slate-300 border border-slate-700"><Activity className="w-3 h-3" /> {mod}</span>;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-white tracking-tight">Enterprise Audit Trail</h1>
            <span className="px-2 py-0.5 text-xs font-semibold rounded bg-amber-500/20 text-amber-400 border border-amber-500/30">
              Immutable Log
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Complete compliance ledger tracking every financial modification, site report, unit status change, and security event.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={fetchLogs}
            disabled={loading}
            className="flex items-center gap-2 px-3 py-2 text-xs font-medium rounded-xl border border-slate-800 bg-slate-900 text-slate-300 hover:text-white hover:bg-slate-800 transition disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin text-amber-400' : ''}`} />
            Refresh
          </button>
          <button
            onClick={handleExportCSV}
            className="flex items-center gap-2 px-3.5 py-2 text-xs font-semibold rounded-xl bg-amber-500 text-slate-950 hover:bg-amber-400 shadow-md shadow-amber-500/10 transition"
          >
            <Download className="w-3.5 h-3.5" />
            Export CSV
          </button>
        </div>
      </div>

      {/* KPI Stats Ribbon */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-slate-900/90 border border-slate-800 p-4 rounded-2xl relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Total Recorded Events</span>
            <Activity className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-2xl font-bold text-white mt-2 font-mono">
            {stats ? (stats.total_activities ?? stats.total_logs ?? totalCount) : totalCount}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">Authoritative workspace ledger</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 p-4 rounded-2xl relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Financial Audit Events</span>
            <DollarSign className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold text-emerald-400 mt-2 font-mono">
            {financialCount}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">Payments, expenses & budgets</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 p-4 rounded-2xl relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Operations & Documents</span>
            <Layers className="w-4 h-4 text-blue-400" />
          </div>
          <div className="text-2xl font-bold text-blue-400 mt-2 font-mono">
            {opsCount}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">Tasks, materials & logs</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 p-4 rounded-2xl relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Safety & Security</span>
            <ShieldCheck className="w-4 h-4 text-indigo-400" />
          </div>
          <div className="text-2xl font-bold text-indigo-400 mt-2 font-mono">
            {safetyCount}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">Camera streams & incidents</div>
        </div>
      </div>

      {/* Control Bar: Filters & View Switcher */}
      <div className="bg-slate-900/80 border border-slate-800 p-4 rounded-2xl flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
        {/* Search */}
        <div className="relative flex-1 min-w-[240px]">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
          <input
            type="text"
            placeholder="Search by action, description, user, entity..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full bg-slate-950 border border-slate-800 text-sm text-white pl-9 pr-4 py-2 rounded-xl focus:outline-none focus:border-amber-500 placeholder-slate-500"
          />
        </div>

        {/* Dropdown Filters */}
        <div className="flex flex-wrap items-center gap-2">
          {/* Project Filter */}
          <select
            value={selectedProjectId}
            onChange={(e) => setSelectedProjectId(e.target.value)}
            className="bg-slate-950 border border-slate-800 text-xs text-slate-300 px-3 py-2 rounded-xl focus:outline-none focus:border-amber-500"
          >
            <option value="all">All Projects</option>
            {projects.map(p => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>

          {/* Module Filter */}
          <select
            value={selectedModule}
            onChange={(e) => setSelectedModule(e.target.value)}
            className="bg-slate-950 border border-slate-800 text-xs text-slate-300 px-3 py-2 rounded-xl focus:outline-none focus:border-amber-500"
          >
            <option value="all">All Modules</option>
            <option value="Finance">Finance</option>
            <option value="Operations">Operations</option>
            <option value="Documents">Documents</option>
            <option value="Safety">Safety</option>
            <option value="Projects">Projects</option>
            <option value="General">General</option>
          </select>

          {/* View Mode Toggle */}
          <div className="flex items-center bg-slate-950 p-1 border border-slate-800 rounded-xl ml-auto">
            <button
              onClick={() => setViewMode('table')}
              className={`px-3 py-1.5 text-xs font-semibold rounded-lg transition ${
                viewMode === 'table' ? 'bg-amber-500 text-slate-950' : 'text-slate-400 hover:text-white'
              }`}
            >
              Table View
            </button>
            <button
              onClick={() => setViewMode('timeline')}
              className={`px-3 py-1.5 text-xs font-semibold rounded-lg transition ${
                viewMode === 'timeline' ? 'bg-amber-500 text-slate-950' : 'text-slate-400 hover:text-white'
              }`}
            >
              Timeline
            </button>
          </div>
        </div>
      </div>

      {/* Main Audit Content */}
      {unifiedLogs.length === 0 ? (
        <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-12 text-center">
          <div className="w-12 h-12 rounded-full bg-slate-800 flex items-center justify-center mx-auto text-slate-500 mb-3">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <h3 className="text-base font-bold text-white">No Audit Logs Found</h3>
          <p className="text-sm text-slate-400 max-w-sm mx-auto mt-1">
            {searchQuery || selectedModule !== 'all' || selectedProjectId !== 'all'
              ? 'No activity records match your current filter parameters. Try clearing some filters.'
              : 'As actions, financial transactions, and site logs are created, they will be immutably cataloged here.'}
          </p>
          {(searchQuery || selectedModule !== 'all' || selectedProjectId !== 'all') && (
            <button
              onClick={() => { setSearchQuery(''); setSelectedModule('all'); setSelectedProjectId('all'); }}
              className="mt-4 px-4 py-2 text-xs font-semibold rounded-xl bg-slate-800 text-slate-300 hover:text-white hover:bg-slate-700 transition"
            >
              Clear Filters
            </button>
          )}
        </div>
      ) : viewMode === 'table' ? (
        /* TABLE VIEW */
        <div className="bg-slate-900/90 border border-slate-800 rounded-2xl overflow-hidden shadow-xl">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-slate-800 bg-slate-950/60 text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                  <th className="py-3 px-4">Timestamp</th>
                  <th className="py-3 px-4">Actor</th>
                  <th className="py-3 px-4">Module & Action</th>
                  <th className="py-3 px-4">Description / Details</th>
                  <th className="py-3 px-4">Before / After Diff</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 text-xs">
                {unifiedLogs.map(log => {
                  const hasDiff = log.old_value || log.new_value;
                  const dateStr = new Date(log.created_at || Date.now()).toLocaleString('en-IN', {
                    day: '2-digit',
                    month: 'short',
                    year: 'numeric',
                    hour: '2-digit',
                    minute: '2-digit',
                    second: '2-digit'
                  });

                  return (
                    <tr 
                      key={log.id}
                      onClick={() => openLogDetails(log)}
                      className="hover:bg-slate-800/40 transition cursor-pointer group"
                    >
                      <td className="py-3.5 px-4 font-mono text-slate-400 text-[11px] whitespace-nowrap">
                        <div className="flex items-center gap-1.5">
                          <Clock className="w-3.5 h-3.5 text-slate-500" />
                          {dateStr}
                        </div>
                      </td>

                      <td className="py-3.5 px-4">
                        <div className="flex items-center gap-2">
                          <div className="w-6 h-6 rounded-full bg-amber-500/20 text-amber-300 font-bold flex items-center justify-center text-[10px] shrink-0 border border-amber-500/30">
                            {(log.user_name || 'U')[0].toUpperCase()}
                          </div>
                          <span className="font-medium text-slate-200 truncate max-w-[130px]">
                            {log.user_name || 'Builder Admin'}
                          </span>
                        </div>
                      </td>

                      <td className="py-3.5 px-4">
                        <div className="flex flex-col gap-1">
                          <div>{getModuleBadge(log.module)}</div>
                          <span className="font-semibold text-white">{log.action}</span>
                        </div>
                      </td>

                      <td className="py-3.5 px-4 text-slate-300 max-w-xs truncate">
                        {log.description || 'Action recorded successfully'}
                      </td>

                      <td className="py-3.5 px-4">
                        {hasDiff ? (
                          <div className="flex items-center gap-1.5 font-mono text-[11px]">
                            {log.old_value && (
                              <span className="px-2 py-0.5 rounded bg-rose-500/10 text-rose-400 line-through border border-rose-500/20">
                                {log.old_value}
                              </span>
                            )}
                            {log.old_value && log.new_value && (
                              <ArrowRight className="w-3 h-3 text-slate-500 shrink-0" />
                            )}
                            {log.new_value && (
                              <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 font-semibold border border-emerald-500/20">
                                {log.new_value}
                              </span>
                            )}
                          </div>
                        ) : (
                          <span className="text-slate-500 text-[11px] italic">No value change</span>
                        )}
                      </td>

                      <td className="py-3.5 px-4 text-right">
                        <button
                          onClick={(e) => { e.stopPropagation(); openLogDetails(log); }}
                          className="p-1.5 rounded-lg bg-slate-800 text-slate-400 group-hover:text-amber-400 group-hover:bg-slate-700 transition"
                        >
                          <Eye className="w-4 h-4" />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        /* TIMELINE VIEW */
        <div className="space-y-4">
          <div className="relative pl-6 border-l-2 border-slate-800 space-y-6">
            {unifiedLogs.map((log) => {
              const dateStr = new Date(log.created_at || Date.now()).toLocaleString('en-IN', {
                day: '2-digit',
                month: 'short',
                year: 'numeric',
                hour: '2-digit',
                minute: '2-digit'
              });

              return (
                <div key={log.id} className="relative group">
                  {/* Marker */}
                  <div className="absolute -left-[31px] top-2 w-4 h-4 rounded-full bg-slate-900 border-2 border-amber-500 flex items-center justify-center">
                    <div className="w-1.5 h-1.5 rounded-full bg-amber-500" />
                  </div>

                  <div 
                    onClick={() => openLogDetails(log)}
                    className="bg-slate-900/90 border border-slate-800 hover:border-slate-700 p-4 rounded-2xl cursor-pointer transition shadow-sm"
                  >
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                      <div className="flex items-center gap-2 flex-wrap">
                        {getModuleBadge(log.module)}
                        <span className="text-sm font-bold text-white">{log.action}</span>
                        <span className="text-xs text-slate-400">• by <strong className="text-slate-300">{log.user_name || 'Builder Admin'}</strong></span>
                      </div>
                      <div className="text-[11px] font-mono text-slate-500 flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        {dateStr}
                      </div>
                    </div>

                    <p className="text-xs text-slate-300 mt-2">
                      {log.description}
                    </p>

                    {(log.old_value || log.new_value) && (
                      <div className="mt-3 pt-3 border-t border-slate-800/80 flex items-center gap-2 font-mono text-xs">
                        <span className="text-slate-500 text-[10px] uppercase font-bold">Value Change:</span>
                        {log.old_value && (
                          <span className="px-2 py-0.5 rounded bg-rose-500/10 text-rose-400 line-through border border-rose-500/20 text-[11px]">
                            {log.old_value}
                          </span>
                        )}
                        {log.old_value && log.new_value && <ArrowRight className="w-3.5 h-3.5 text-slate-500" />}
                        {log.new_value && (
                          <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 font-semibold border border-emerald-500/20 text-[11px]">
                            {log.new_value}
                          </span>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Slide-Over Detail Drawer (Diff Inspector) */}
      {isDrawerOpen && selectedLog && (
        <div className="fixed inset-0 z-50 flex justify-end">
          <div 
            className="fixed inset-0 bg-black/70 backdrop-blur-sm transition-opacity"
            onClick={() => setIsDrawerOpen(false)}
          />
          <div className="relative w-full max-w-lg bg-slate-950 border-l border-slate-800 h-full p-6 shadow-2xl flex flex-col justify-between overflow-y-auto z-10 animate-in slide-in-from-right duration-200">
            <div className="space-y-6">
              {/* Drawer Header */}
              <div className="flex items-center justify-between pb-4 border-b border-slate-800">
                <div className="flex items-center gap-2">
                  <div className="p-2 rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/20">
                    <ShieldCheck className="w-5 h-5" />
                  </div>
                  <div>
                    <h2 className="text-base font-bold text-white">Audit Event Details</h2>
                    <span className="text-xs font-mono text-slate-500">{selectedLog.id}</span>
                  </div>
                </div>
                <button
                  onClick={() => setIsDrawerOpen(false)}
                  className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              {/* Event Metadata */}
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3 text-xs">
                <div className="flex justify-between items-center py-1 border-b border-slate-800/60">
                  <span className="text-slate-400">Action Name</span>
                  <span className="font-bold text-white">{selectedLog.action}</span>
                </div>
                <div className="flex justify-between items-center py-1 border-b border-slate-800/60">
                  <span className="text-slate-400">Functional Module</span>
                  <div>{getModuleBadge(selectedLog.module)}</div>
                </div>
                <div className="flex justify-between items-center py-1 border-b border-slate-800/60">
                  <span className="text-slate-400">Performed By</span>
                  <span className="font-medium text-amber-300">{selectedLog.user_name || 'Builder Admin'}</span>
                </div>
                <div className="flex justify-between items-center py-1 border-b border-slate-800/60">
                  <span className="text-slate-400">Timestamp</span>
                  <span className="font-mono text-slate-300">
                    {new Date(selectedLog.created_at || Date.now()).toLocaleString('en-IN')}
                  </span>
                </div>
                {selectedLog.project_id && (
                  <div className="flex justify-between items-center py-1 border-b border-slate-800/60">
                    <span className="text-slate-400">Project Reference</span>
                    <span className="font-mono text-slate-300">{selectedLog.project_id}</span>
                  </div>
                )}
                {selectedLog.entity_type && (
                  <div className="flex justify-between items-center py-1">
                    <span className="text-slate-400">Target Entity</span>
                    <span className="font-mono text-slate-300">{selectedLog.entity_type} {selectedLog.entity_id ? `(#${selectedLog.entity_id})` : ''}</span>
                  </div>
                )}
              </div>

              {/* Description */}
              <div>
                <label className="text-xs font-bold text-slate-400 uppercase tracking-wider block mb-2">Description</label>
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5 text-xs text-slate-200 leading-relaxed">
                  {selectedLog.description}
                </div>
              </div>

              {/* Diff View */}
              <div>
                <label className="text-xs font-bold text-slate-400 uppercase tracking-wider block mb-2">State Differential</label>
                <div className="grid grid-cols-2 gap-3">
                  <div className="bg-rose-950/20 border border-rose-500/30 rounded-xl p-3">
                    <div className="text-[10px] font-bold text-rose-400 uppercase tracking-wider mb-1">Previous Value</div>
                    <div className="font-mono text-xs text-rose-300 break-words">
                      {selectedLog.old_value || '(None / Created)'}
                    </div>
                  </div>
                  <div className="bg-emerald-950/20 border border-emerald-500/30 rounded-xl p-3">
                    <div className="text-[10px] font-bold text-emerald-400 uppercase tracking-wider mb-1">New Value</div>
                    <div className="font-mono text-xs text-emerald-300 break-words">
                      {selectedLog.new_value || '(None / Deleted)'}
                    </div>
                  </div>
                </div>
              </div>

              {/* Extra Details JSON if present */}
              {selectedLog.details && Object.keys(selectedLog.details).length > 0 && (
                <div>
                  <label className="text-xs font-bold text-slate-400 uppercase tracking-wider block mb-2">Payload Metadata</label>
                  <pre className="bg-slate-900 border border-slate-800 rounded-xl p-3 text-[11px] font-mono text-slate-300 overflow-x-auto">
                    {JSON.stringify(selectedLog.details, null, 2)}
                  </pre>
                </div>
              )}
            </div>

            {/* Drawer Footer */}
            <div className="pt-6 border-t border-slate-800 flex justify-end">
              <button
                onClick={() => setIsDrawerOpen(false)}
                className="px-4 py-2 text-xs font-semibold rounded-xl bg-slate-800 text-slate-200 hover:bg-slate-700 transition"
              >
                Close Inspector
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
