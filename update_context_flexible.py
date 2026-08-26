with open("frontend/src/context/BuilderDataContext.tsx", "r") as f:
    code = f.read()

# Let's inspect imports and context type
replacement_imports = """import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { 
  CompanyProfile, Project, Tower, Floor, Unit, Customer, PaymentRecord,
  Task, Milestone, Material, InventoryTransaction, Worker, Contractor,
  Vendor, Expense, DailyReport, Camera, Incident, DocumentItem, UnitStatus,
  TeamMember, RoleType, User, BudgetRevision, TimelineRevision, ProjectActivityLog, WorkforceLog
} from '../types';
import { authService } from '../services/authService';"""

code = code.replace(
    code.split("interface BuilderDataContextType")[0],
    replacement_imports + "\n\n"
)

# Add new methods to BuilderDataContextType
context_type_extra = """
  // Revisions & Activity Audit Log
  budgetRevisions: BudgetRevision[];
  addBudgetRevision: (rev: Omit<BudgetRevision, 'id' | 'date' | 'user_name'>) => BudgetRevision;
  timelineRevisions: TimelineRevision[];
  addTimelineRevision: (rev: Omit<TimelineRevision, 'id' | 'date' | 'user_name'>) => TimelineRevision;
  activityLogs: ProjectActivityLog[];
  logActivity: (action: string, prevVal?: string, newVal?: string, details?: string, projectId?: string) => void;

  // Workforce Deployment Logs
  workforceLogs: WorkforceLog[];
  addWorkforceLog: (w: Omit<WorkforceLog, 'id'>) => WorkforceLog;
  deleteWorkforceLog: (id: string) => void;

  // Flexible Floor & Unit Template Management
  updateFloor: (id: string, updates: Partial<Floor>) => void;
  deleteFloor: (id: string) => void;
  applyFloorTemplateToRange: (options: {
    projectId: string;
    towerId: string;
    startFloor: number;
    endFloor: number;
    unitTemplates: {
      bhk: string;
      unitType?: string;
      carpetArea: number;
      basePrice: number;
      otherCharges: number;
      facing?: string;
      parking?: string;
    }[];
  }) => void;
  duplicateFloorConfiguration: (sourceFloorId: string, targetFloorIds: string[]) => void;
"""

code = code.replace(
    "  // Computed Metrics",
    context_type_extra + "\n  // Computed Metrics"
)

# Add keys to BASE_KEYS
base_keys_extra = """  BUDGET_REVISIONS: 'budget_revisions',
  TIMELINE_REVISIONS: 'timeline_revisions',
  ACTIVITY_LOGS: 'activity_logs',
  WORKFORCE_LOGS: 'workforce_logs',"""

code = code.replace(
    "  CUSTOM_CUST_FIELDS: 'custom_cust_fields',",
    "  CUSTOM_CUST_FIELDS: 'custom_cust_fields',\n" + base_keys_extra
)

# Add state in Provider
state_init = """  const [budgetRevisions, setBudgetRevisions] = useState<BudgetRevision[]>(() => getStoredForUser(userId, BASE_KEYS.BUDGET_REVISIONS, []));
  const [timelineRevisions, setTimelineRevisions] = useState<TimelineRevision[]>(() => getStoredForUser(userId, BASE_KEYS.TIMELINE_REVISIONS, []));
  const [activityLogs, setActivityLogs] = useState<ProjectActivityLog[]>(() => getStoredForUser(userId, BASE_KEYS.ACTIVITY_LOGS, []));
  const [workforceLogs, setWorkforceLogs] = useState<WorkforceLog[]>(() => getStoredForUser(userId, BASE_KEYS.WORKFORCE_LOGS, []));"""

code = code.replace(
    "  const [customCustomerFields, setCustomCustomerFields] = useState<string[]>(() => getStoredForUser(userId, BASE_KEYS.CUSTOM_CUST_FIELDS, []));",
    "  const [customCustomerFields, setCustomCustomerFields] = useState<string[]>(() => getStoredForUser(userId, BASE_KEYS.CUSTOM_CUST_FIELDS, []));\n" + state_init
)

# Add setCurrentUser sync
set_current_user_extra = """    setBudgetRevisions(getStoredForUser(uid, BASE_KEYS.BUDGET_REVISIONS, []));
    setTimelineRevisions(getStoredForUser(uid, BASE_KEYS.TIMELINE_REVISIONS, []));
    setActivityLogs(getStoredForUser(uid, BASE_KEYS.ACTIVITY_LOGS, []));
    setWorkforceLogs(getStoredForUser(uid, BASE_KEYS.WORKFORCE_LOGS, []));"""

code = code.replace(
    "    setCustomCustomerFields(getStoredForUser(uid, BASE_KEYS.CUSTOM_CUST_FIELDS, []));",
    "    setCustomCustomerFields(getStoredForUser(uid, BASE_KEYS.CUSTOM_CUST_FIELDS, []));\n" + set_current_user_extra
)

# Add useEffect save sync
use_effect_save_extra = """  useEffect(() => { if (userId) saveForUser(userId, BASE_KEYS.BUDGET_REVISIONS, budgetRevisions); }, [userId, budgetRevisions]);
  useEffect(() => { if (userId) saveForUser(userId, BASE_KEYS.TIMELINE_REVISIONS, timelineRevisions); }, [userId, timelineRevisions]);
  useEffect(() => { if (userId) saveForUser(userId, BASE_KEYS.ACTIVITY_LOGS, activityLogs); }, [userId, activityLogs]);
  useEffect(() => { if (userId) saveForUser(userId, BASE_KEYS.WORKFORCE_LOGS, workforceLogs); }, [userId, workforceLogs]);"""

code = code.replace(
    "  useEffect(() => { if (userId) saveForUser(userId, BASE_KEYS.CUSTOM_CUST_FIELDS, customCustomerFields); }, [userId, customCustomerFields]);",
    "  useEffect(() => { if (userId) saveForUser(userId, BASE_KEYS.CUSTOM_CUST_FIELDS, customCustomerFields); }, [userId, customCustomerFields]);\n" + use_effect_save_extra
)

# Add implementation methods
implementation_methods = """
  // --- Activity Audit Logger ---
  const logActivity = (action: string, prevVal?: string, newVal?: string, details?: string, projectId?: string) => {
    const currentProjId = projectId || selectedProjectId || (projects[0] ? projects[0].id : 'global');
    const newLog: ProjectActivityLog = {
      id: `act_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`,
      project_id: currentProjId,
      action,
      previous_value: prevVal,
      new_value: newVal,
      details,
      date: new Date().toISOString(),
      user_name: currentUser?.full_name || 'Builder Admin'
    };
    setActivityLogs(prev => [newLog, ...prev]);
  };

  // --- Budget Revisions ---
  const addBudgetRevision = (revData: Omit<BudgetRevision, 'id' | 'date' | 'user_name'>) => {
    const newRev: BudgetRevision = {
      ...revData,
      id: `brev_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`,
      date: new Date().toISOString(),
      user_name: currentUser?.full_name || 'Builder Admin'
    };
    setBudgetRevisions(prev => [newRev, ...prev]);
    // Also update project current budget
    setProjects(prev => prev.map(p => p.id === revData.project_id ? { ...p, budget: revData.new_amount } : p));
    logActivity(
      'Project Budget Revised',
      `₹ ${revData.previous_amount.toLocaleString('en-IN')}`,
      `₹ ${revData.new_amount.toLocaleString('en-IN')}`,
      `Reason: ${revData.reason}`,
      revData.project_id
    );
    return newRev;
  };

  // --- Timeline Revisions ---
  const addTimelineRevision = (revData: Omit<TimelineRevision, 'id' | 'date' | 'user_name'>) => {
    const newRev: TimelineRevision = {
      ...revData,
      id: `trev_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`,
      date: new Date().toISOString(),
      user_name: currentUser?.full_name || 'Builder Admin'
    };
    setTimelineRevisions(prev => [newRev, ...prev]);
    setProjects(prev => prev.map(p => {
      if (p.id === revData.project_id) {
        return {
          ...p,
          expected_end_date: revData.new_target_date,
          start_date: revData.new_start_date || p.start_date
        };
      }
      return p;
    }));
    logActivity(
      'Target Completion Timeline Revised',
      revData.previous_target_date,
      revData.new_target_date,
      `Reason: ${revData.reason}`,
      revData.project_id
    );
    return newRev;
  };

  // --- Workforce Deployment Logs ---
  const addWorkforceLog = (wData: Omit<WorkforceLog, 'id'>) => {
    const newLog: WorkforceLog = {
      ...wData,
      id: `wlog_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`
    };
    setWorkforceLogs(prev => [newLog, ...prev]);
    return newLog;
  };
  const deleteWorkforceLog = (id: string) => setWorkforceLogs(prev => prev.filter(w => w.id !== id));

  // --- Floor CRUD & Template Application ---
  const updateFloor = (id: string, updates: Partial<Floor>) => {
    setFloors(prev => prev.map(f => f.id === id ? { ...f, ...updates } : f));
  };
  const deleteFloor = (id: string) => {
    setFloors(prev => prev.filter(f => f.id !== id));
    setUnits(prev => prev.filter(u => u.floor_id !== id));
  };

  const applyFloorTemplateToRange = (options: {
    projectId: string;
    towerId: string;
    startFloor: number;
    endFloor: number;
    unitTemplates: {
      bhk: string;
      unitType?: string;
      carpetArea: number;
      basePrice: number;
      otherCharges: number;
      facing?: string;
      parking?: string;
    }[];
  }) => {
    const tower = towers.find(t => t.id === options.towerId);
    const towerPrefix = tower?.name ? tower.name.replace(/[^A-Za-z0-9]/g, '').substring(0, 3).toUpperCase() : 'T';

    // Remove existing units in this floor range for this tower
    setUnits(prev => prev.filter(u => !(u.tower_id === options.towerId && u.floor_number >= options.startFloor && u.floor_number <= options.endFloor)));

    const newUnits: Unit[] = [];
    const newFloors: Floor[] = [];

    for (let f = options.startFloor; f <= options.endFloor; f++) {
      const floorId = `floor_${options.towerId}_${f}`;
      newFloors.push({
        id: floorId,
        tower_id: options.towerId,
        floor_number: f,
        floor_name: `Floor ${f}`,
        floor_type: 'Residential',
        units_count: options.unitTemplates.length,
        construction_progress: 0
      });

      options.unitTemplates.forEach((tmpl, idx) => {
        const unitNumber = `${towerPrefix}-${f}${String(idx + 1).padStart(2, '0')}`;
        newUnits.push({
          id: `unit_${options.towerId}_${f}_${idx + 1}_${Date.now()}`,
          project_id: options.projectId,
          tower_id: options.towerId,
          floor_id: floorId,
          flat_no: unitNumber,
          floor_number: f,
          bhk: tmpl.bhk,
          unit_type: tmpl.unitType || 'Residential',
          carpet_area: tmpl.carpetArea,
          built_up_area: Math.round(tmpl.carpetArea * 1.25),
          super_built_up_area: Math.round(tmpl.carpetArea * 1.45),
          facing: tmpl.facing || 'East',
          parking: tmpl.parking || '1 Covered',
          base_price: tmpl.basePrice,
          other_charges: tmpl.otherCharges,
          total_price: tmpl.basePrice + tmpl.otherCharges,
          status: 'available',
          created_at: new Date().toISOString()
        });
      });
    }

    setFloors(prev => [...prev.filter(fl => !(fl.tower_id === options.towerId && fl.floor_number >= options.startFloor && fl.floor_number <= options.endFloor)), ...newFloors]);
    setUnits(prev => [...prev, ...newUnits]);
    logActivity(
      'Floor Template Applied',
      `Floors ${options.startFloor}–${options.endFloor}`,
      `${options.unitTemplates.length} units per floor (${options.unitTemplates.map(u => u.bhk).join(', ')})`,
      `Applied to Tower ${tower?.name || options.towerId}`,
      options.projectId
    );
  };

  const duplicateFloorConfiguration = (sourceFloorId: string, targetFloorIds: string[]) => {
    const sourceFloor = floors.find(f => f.id === sourceFloorId);
    if (!sourceFloor) return;
    const sourceUnits = units.filter(u => u.floor_id === sourceFloorId);
    if (sourceUnits.length === 0) return;

    targetFloorIds.forEach(targetId => {
      const targetFloor = floors.find(f => f.id === targetId);
      if (!targetFloor) return;
      const tower = towers.find(t => t.id === targetFloor.tower_id);
      const towerPrefix = tower?.name ? tower.name.replace(/[^A-Za-z0-9]/g, '').substring(0, 3).toUpperCase() : 'T';

      // Remove existing units in target floor
      setUnits(prev => prev.filter(u => u.floor_id !== targetId));

      const duplicatedUnits: Unit[] = sourceUnits.map((u, idx) => ({
        ...u,
        id: `unit_${targetFloor.tower_id}_${targetFloor.floor_number}_${idx + 1}_${Date.now()}`,
        floor_id: targetId,
        floor_number: targetFloor.floor_number,
        flat_no: `${towerPrefix}-${targetFloor.floor_number}${String(idx + 1).padStart(2, '0')}`,
        status: 'available',
        customer_id: undefined,
        created_at: new Date().toISOString()
      }));

      setUnits(prev => [...prev, ...duplicatedUnits]);
      updateFloor(targetId, { units_count: duplicatedUnits.length });
    });
  };
"""

code = code.replace(
    "  // --- DYNAMIC METRICS ---",
    implementation_methods + "\n  // --- DYNAMIC METRICS ---"
)

# Add to Provider value object
provider_values_extra = """      budgetRevisions, addBudgetRevision,
      timelineRevisions, addTimelineRevision,
      activityLogs, logActivity,
      workforceLogs, addWorkforceLog, deleteWorkforceLog,
      updateFloor, deleteFloor,
      applyFloorTemplateToRange, duplicateFloorConfiguration,"""

code = code.replace(
    "      customProjectFields, customUnitFields, customCustomerFields, addCustomField, removeCustomField,",
    "      customProjectFields, customUnitFields, customCustomerFields, addCustomField, removeCustomField,\n" + provider_values_extra
)

with open("frontend/src/context/BuilderDataContext.tsx", "w") as f:
    f.write(code)

print("BuilderDataContext.tsx updated with revisions, activity logs, and template replicator.")
