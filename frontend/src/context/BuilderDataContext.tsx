import React, { createContext, useContext, useState, useEffect, useCallback, useMemo, useRef } from 'react';
import { 
  CompanyProfile, Project, Tower, Floor, Unit, Customer, PaymentRecord,
  Task, Milestone, Material, InventoryTransaction, Worker, Contractor,
  Vendor, Expense, DailyReport, Camera, Incident, DocumentItem, UnitStatus,
  TeamMember, RoleType, User, BudgetRevision, TimelineRevision, ProjectActivityLog, WorkforceLog,
  WorkspaceStatus, DashboardMetrics, AuditLogEntry
} from '../types';
import { authService } from '../services/authService';
import { workspaceService, WorkspaceData } from '../services/workspaceService';
import { SESSION_EXPIRED_EVENT, describeApiError } from '../services/api';
import { auditService } from '../services/auditService';
import { calculateDashboardMetrics } from '../services/dashboardMetrics';

interface BuilderDataContextType {
  // Auth & Current User
  currentUser: User | null;
  setCurrentUser: (user: User | null) => void;
  logout: () => void;
  workspaceLoading: boolean;
  workspaceStatus: WorkspaceStatus;
  /** Set when the cloud workspace could not be loaded/saved; local edits are not synced. */
  workspaceSyncError: string | null;
  retryWorkspaceSync: () => void;

  // Company / Organization
  company: CompanyProfile | null;
  saveCompanyProfile: (profile: CompanyProfile) => void;
  budgetCategories: string[];
  addBudgetCategory: (cat: string) => void;
  removeBudgetCategory: (cat: string) => void;
  renameBudgetCategory: (oldName: string, newName: string) => void;

  // Team Management & RBAC
  teamMembers: TeamMember[];
  inviteTeamMember: (member: Omit<TeamMember, 'id' | 'invited_at' | 'status'>) => TeamMember;
  removeTeamMember: (id: string) => void;

  // Projects
  projects: Project[];
  selectedProject: Project | null;
  selectedProjectId: string | null;
  setSelectedProjectId: (id: string | null) => void;
  setSelectedProject: (p: Project | null) => void;
  addProject: (p: Omit<Project, 'id' | 'created_at' | 'spent' | 'setup_completed_steps'>, id?: string) => Project;
  updateProject: (id: string, updates: Partial<Project>) => void;
  deleteProject: (id: string) => void;

  // Towers & Floors
  towers: Tower[];
  addTower: (t: Omit<Tower, 'id' | 'created_at'>) => Tower;
  updateTower: (id: string, updates: Partial<Tower>) => void;
  deleteTower: (id: string) => void;
  floors: Floor[];
  addFloor: (f: Omit<Floor, 'id'>) => Floor;
  bulkGenerateFloors: (towerId: string, totalFloors: number, unitsPerFloor: number, floorType?: string) => void;

  // Flats / Units Inventory
  units: Unit[];
  addUnit: (u: Omit<Unit, 'id' | 'created_at'>) => Unit;
  updateUnit: (id: string, updates: Partial<Unit>) => void;
  bulkGenerateUnits: (options: {
    projectId: string;
    towerId: string;
    startFloor: number;
    endFloor: number;
    flatsPerFloor: number;
    bhk: string;
    carpetArea: number;
    basePrice: number;
    otherCharges: number;
  }) => void;
  updateUnitStatus: (id: string, status: UnitStatus, customerId?: string) => void;
  deleteUnit: (id: string) => void;

  // Customers & Sales
  customers: Customer[];
  addCustomer: (c: Omit<Customer, 'id' | 'created_at'>) => Customer;
  updateCustomer: (id: string, updates: Partial<Customer>) => void;
  deleteCustomer: (id: string) => void;
  payments: PaymentRecord[];
  addPayment: (p: Omit<PaymentRecord, 'id' | 'created_at'>) => PaymentRecord;
  updatePayment: (id: string, updates: Partial<PaymentRecord>) => void;
  deletePayment: (id: string) => void;

  // Construction Tasks & Milestones
  tasks: Task[];
  addTask: (t: Omit<Task, 'id' | 'created_at'>) => Task;
  updateTask: (id: string, updates: Partial<Task>) => void;
  deleteTask: (id: string) => void;
  milestones: Milestone[];
  addMilestone: (m: Omit<Milestone, 'id'>) => Milestone;
  updateMilestone: (id: string, updates: Partial<Milestone>) => void;
  deleteMilestone: (id: string) => void;

  // Materials & Stock
  materials: Material[];
  addMaterial: (m: Omit<Material, 'id' | 'created_at'>) => Material;
  updateMaterial: (id: string, updates: Partial<Material>) => void;
  recordMaterialTransaction: (tx: Omit<InventoryTransaction, 'id' | 'created_at'>) => void;
  deleteMaterial: (id: string) => void;

  // Workforce
  workers: Worker[];
  addWorker: (w: Omit<Worker, 'id'>) => Worker;
  updateWorker: (id: string, updates: Partial<Worker>) => void;
  toggleWorkerPresence: (id: string) => void;
  deleteWorker: (id: string) => void;

  // Stakeholders
  contractors: Contractor[];
  addContractor: (c: Omit<Contractor, 'id'>) => Contractor;
  updateContractor: (id: string, updates: Partial<Contractor>) => void;
  deleteContractor: (id: string) => void;
  vendors: Vendor[];
  addVendor: (v: Omit<Vendor, 'id'>) => Vendor;
  updateVendor: (id: string, updates: Partial<Vendor>) => void;
  deleteVendor: (id: string) => void;

  // Finance
  expenses: Expense[];
  addExpense: (e: Omit<Expense, 'id' | 'created_at'>) => Expense;
  updateExpense: (id: string, updates: Partial<Expense>) => void;
  deleteExpense: (id: string) => void;

  // Daily Reports & Documents
  dailyReports: DailyReport[];
  addDailyReport: (r: Omit<DailyReport, 'id' | 'created_at'>) => DailyReport;
  documents: DocumentItem[];
  addDocument: (d: Partial<DocumentItem> & { project_id: string; title: string; category: any; file_url: string }) => DocumentItem;
  updateDocument: (id: string, updates: Partial<DocumentItem>) => void;
  deleteDocument: (id: string) => void;

  // Site Cameras & Safety Incidents
  cameras: Camera[];
  addCamera: (c: Omit<Camera, 'id' | 'created_at'>) => Camera;
  updateCamera: (id: string, updates: Partial<Camera>) => void;
  deleteCamera: (id: string) => void;
  incidents: Incident[];
  addIncident: (i: Omit<Incident, 'id' | 'created_at'>) => Incident;
  updateIncidentStatus: (id: string, status: 'new' | 'acknowledged' | 'resolved') => void;

  // Custom Fields
  customProjectFields: string[];
  customUnitFields: string[];
  customCustomerFields: string[];
  addCustomField: (entity: 'project' | 'unit' | 'customer', name: string) => void;
  removeCustomField: (entity: 'project' | 'unit' | 'customer', name: string) => void;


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

  // Computed Metrics
  metrics: DashboardMetrics;
}

const BuilderDataContext = createContext<BuilderDataContextType | undefined>(undefined);

const DEFAULT_BUDGET_CATEGORIES = [
  'Land',
  'Civil Construction',
  'Labour',
  'Materials',
  'Contractors',
  'Equipment & Machinery',
  'Transportation',
  'Marketing & Sales',
  'Legal & Approvals',
  'Administrative',
  'Contingency',
  'Other'
];

// --- PER-USER STORAGE: All keys are prefixed with user ID ---
// This ensures that when a new user signs up, they get a completely empty workspace.
// When an existing user signs in, they get exactly their own data back.

function getUserStorageKey(userId: string | number | undefined, baseKey: string): string {
  if (!userId) return `buildsmart_anon_${baseKey}`;
  return `buildsmart_${userId}_${baseKey}`;
}

function getStoredForUser<T>(userId: string | number | undefined, baseKey: string, fallback: T): T {
  try {
    const key = getUserStorageKey(userId, baseKey);
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

function saveForUser(userId: string | number | undefined, baseKey: string, data: any) {
  const key = getUserStorageKey(userId, baseKey);
  try {
    localStorage.setItem(key, JSON.stringify(data));
  } catch {
    // Quota exceeded / storage disabled: the cache is an optimisation only.
  }
}

/** Remove every cached workspace key for a user (used on logout / session expiry). */
function clearCacheForUser(userId: string | number | undefined) {
  if (!userId) return;
  const prefix = `buildsmart_${userId}_`;
  try {
    Object.keys(localStorage)
      .filter(k => k.startsWith(prefix))
      .forEach(k => localStorage.removeItem(k));
  } catch { /* storage unavailable */ }
}

// Storage base keys (not full keys - they get prefixed with user ID)
const BASE_KEYS = {
  COMPANY: 'company',
  TEAM: 'team',
  BUDGET_CATEGORIES: 'budget_categories',
  PROJECTS: 'projects',
  SELECTED_PROJECT: 'selected_project_id',
  TOWERS: 'towers',
  FLOORS: 'floors',
  UNITS: 'units',
  CUSTOMERS: 'customers',
  PAYMENTS: 'payments',
  TASKS: 'tasks',
  MILESTONES: 'milestones',
  MATERIALS: 'materials',
  WORKERS: 'workers',
  CONTRACTORS: 'contractors',
  VENDORS: 'vendors',
  EXPENSES: 'expenses',
  DAILY_REPORTS: 'daily_reports',
  DOCUMENTS: 'documents',
  CAMERAS: 'cameras',
  INCIDENTS: 'incidents',
  CUSTOM_PROJ_FIELDS: 'custom_proj_fields',
  CUSTOM_UNIT_FIELDS: 'custom_unit_fields',
  CUSTOM_CUST_FIELDS: 'custom_cust_fields',
  BUDGET_REVISIONS: 'budget_revisions',
  TIMELINE_REVISIONS: 'timeline_revisions',
  ACTIVITY_LOGS: 'activity_logs',
  WORKFORCE_LOGS: 'workforce_logs',
};

export const BuilderDataProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [currentUser, setCurrentUserState] = useState<User | null>(() => {
    try {
      const raw = localStorage.getItem('buildsmart_current_user');
      return raw ? JSON.parse(raw) : null;
    } catch { return null; }
  });

  const userId = currentUser?.id;

  // Cloud workspace synchronization
  const cloudLoadedForUser = useRef<string | number | null>(null);
  const cloudSaveTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const loadingCloudWorkspace = useRef(false);
  const [workspaceLoading, setWorkspaceLoading] = useState(!!userId);
  const [workspaceSyncError, setWorkspaceSyncError] = useState<string | null>(null);
  const [syncAttempt, setSyncAttempt] = useState(0);
  const retryWorkspaceSync = useCallback(() => {
    setWorkspaceSyncError(null);
    setSyncAttempt(n => n + 1);
  }, []);
  const [workspaceStatus, setWorkspaceStatus] = useState<WorkspaceStatus>(() => {
    if (!userId) return 'WORKSPACE_EMPTY';
    const storedProjects = getStoredForUser(userId, BASE_KEYS.PROJECTS, []);
    const storedCompany = getStoredForUser(userId, BASE_KEYS.COMPANY, null);
    if ((storedProjects && storedProjects.length > 0) || storedCompany) {
      return 'WORKSPACE_READY';
    }
    return 'WORKSPACE_LOADING';
  });

  // All state initialized from user-keyed storage
  const [company, setCompany] = useState<CompanyProfile | null>(() => getStoredForUser(userId, BASE_KEYS.COMPANY, null));
  const [teamMembers, setTeamMembers] = useState<TeamMember[]>(() => getStoredForUser(userId, BASE_KEYS.TEAM, []));
  const [budgetCategories, setBudgetCategories] = useState<string[]>(() => getStoredForUser(userId, BASE_KEYS.BUDGET_CATEGORIES, DEFAULT_BUDGET_CATEGORIES));
  const [projects, setProjects] = useState<Project[]>(() => getStoredForUser(userId, BASE_KEYS.PROJECTS, []));
  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(() => getStoredForUser(userId, BASE_KEYS.SELECTED_PROJECT, null));
  const [towers, setTowers] = useState<Tower[]>(() => getStoredForUser(userId, BASE_KEYS.TOWERS, []));
  const [floors, setFloors] = useState<Floor[]>(() => getStoredForUser(userId, BASE_KEYS.FLOORS, []));
  const [units, setUnits] = useState<Unit[]>(() => getStoredForUser(userId, BASE_KEYS.UNITS, []));
  const [customers, setCustomers] = useState<Customer[]>(() => getStoredForUser(userId, BASE_KEYS.CUSTOMERS, []));
  const [payments, setPayments] = useState<PaymentRecord[]>(() => getStoredForUser(userId, BASE_KEYS.PAYMENTS, []));
  const [tasks, setTasks] = useState<Task[]>(() => getStoredForUser(userId, BASE_KEYS.TASKS, []));
  const [milestones, setMilestones] = useState<Milestone[]>(() => getStoredForUser(userId, BASE_KEYS.MILESTONES, []));
  const [materials, setMaterials] = useState<Material[]>(() => getStoredForUser(userId, BASE_KEYS.MATERIALS, []));
  const [workers, setWorkers] = useState<Worker[]>(() => getStoredForUser(userId, BASE_KEYS.WORKERS, []));
  const [contractors, setContractors] = useState<Contractor[]>(() => getStoredForUser(userId, BASE_KEYS.CONTRACTORS, []));
  const [vendors, setVendors] = useState<Vendor[]>(() => getStoredForUser(userId, BASE_KEYS.VENDORS, []));
  const [expenses, setExpenses] = useState<Expense[]>(() => getStoredForUser(userId, BASE_KEYS.EXPENSES, []));
  const [dailyReports, setDailyReports] = useState<DailyReport[]>(() => getStoredForUser(userId, BASE_KEYS.DAILY_REPORTS, []));
  const [documents, setDocuments] = useState<DocumentItem[]>(() => getStoredForUser(userId, BASE_KEYS.DOCUMENTS, []));
  const [cameras, setCameras] = useState<Camera[]>(() => getStoredForUser(userId, BASE_KEYS.CAMERAS, []));
  const [incidents, setIncidents] = useState<Incident[]>(() => getStoredForUser(userId, BASE_KEYS.INCIDENTS, []));
  const [customProjectFields, setCustomProjectFields] = useState<string[]>(() => getStoredForUser(userId, BASE_KEYS.CUSTOM_PROJ_FIELDS, []));
  const [customUnitFields, setCustomUnitFields] = useState<string[]>(() => getStoredForUser(userId, BASE_KEYS.CUSTOM_UNIT_FIELDS, []));
  const [customCustomerFields, setCustomCustomerFields] = useState<string[]>(() => getStoredForUser(userId, BASE_KEYS.CUSTOM_CUST_FIELDS, []));
  const [budgetRevisions, setBudgetRevisions] = useState<BudgetRevision[]>(() => getStoredForUser(userId, BASE_KEYS.BUDGET_REVISIONS, []));
  const [timelineRevisions, setTimelineRevisions] = useState<TimelineRevision[]>(() => getStoredForUser(userId, BASE_KEYS.TIMELINE_REVISIONS, []));
  const [activityLogs, setActivityLogs] = useState<ProjectActivityLog[]>(() => getStoredForUser(userId, BASE_KEYS.ACTIVITY_LOGS, []));
  const [workforceLogs, setWorkforceLogs] = useState<WorkforceLog[]>(() => getStoredForUser(userId, BASE_KEYS.WORKFORCE_LOGS, []));

  // When user changes (login/logout/switch), reload ALL data from that user's storage
  const setCurrentUser = useCallback((user: User | null) => {
    setWorkspaceLoading(!!user);
    const storedProjects = getStoredForUser(user?.id, BASE_KEYS.PROJECTS, []);
    const storedCompany = getStoredForUser(user?.id, BASE_KEYS.COMPANY, null);
    if (!user) {
      setWorkspaceStatus('WORKSPACE_EMPTY');
    } else if ((storedProjects && storedProjects.length > 0) || storedCompany) {
      setWorkspaceStatus('WORKSPACE_READY');
    } else {
      setWorkspaceStatus('WORKSPACE_LOADING');
    }
    setCurrentUserState(user);
    if (user) {
      localStorage.setItem('buildsmart_current_user', JSON.stringify(user));
    } else {
      localStorage.removeItem('buildsmart_current_user');
    }
    // Reload all data for the new user
    const uid = user?.id;
    setCompany(getStoredForUser(uid, BASE_KEYS.COMPANY, null));
    setTeamMembers(getStoredForUser(uid, BASE_KEYS.TEAM, []));
    setBudgetCategories(getStoredForUser(uid, BASE_KEYS.BUDGET_CATEGORIES, DEFAULT_BUDGET_CATEGORIES));
    setProjects(getStoredForUser(uid, BASE_KEYS.PROJECTS, []));
    setSelectedProjectId(getStoredForUser(uid, BASE_KEYS.SELECTED_PROJECT, null));
    setTowers(getStoredForUser(uid, BASE_KEYS.TOWERS, []));
    setFloors(getStoredForUser(uid, BASE_KEYS.FLOORS, []));
    setUnits(getStoredForUser(uid, BASE_KEYS.UNITS, []));
    setCustomers(getStoredForUser(uid, BASE_KEYS.CUSTOMERS, []));
    setPayments(getStoredForUser(uid, BASE_KEYS.PAYMENTS, []));
    setTasks(getStoredForUser(uid, BASE_KEYS.TASKS, []));
    setMilestones(getStoredForUser(uid, BASE_KEYS.MILESTONES, []));
    setMaterials(getStoredForUser(uid, BASE_KEYS.MATERIALS, []));
    setWorkers(getStoredForUser(uid, BASE_KEYS.WORKERS, []));
    setContractors(getStoredForUser(uid, BASE_KEYS.CONTRACTORS, []));
    setVendors(getStoredForUser(uid, BASE_KEYS.VENDORS, []));
    setExpenses(getStoredForUser(uid, BASE_KEYS.EXPENSES, []));
    setDailyReports(getStoredForUser(uid, BASE_KEYS.DAILY_REPORTS, []));
    setDocuments(getStoredForUser(uid, BASE_KEYS.DOCUMENTS, []));
    setCameras(getStoredForUser(uid, BASE_KEYS.CAMERAS, []));
    setIncidents(getStoredForUser(uid, BASE_KEYS.INCIDENTS, []));
    setCustomProjectFields(getStoredForUser(uid, BASE_KEYS.CUSTOM_PROJ_FIELDS, []));
    setCustomUnitFields(getStoredForUser(uid, BASE_KEYS.CUSTOM_UNIT_FIELDS, []));
    setCustomCustomerFields(getStoredForUser(uid, BASE_KEYS.CUSTOM_CUST_FIELDS, []));
    setBudgetRevisions(getStoredForUser(uid, BASE_KEYS.BUDGET_REVISIONS, []));
    setTimelineRevisions(getStoredForUser(uid, BASE_KEYS.TIMELINE_REVISIONS, []));
    setActivityLogs(getStoredForUser(uid, BASE_KEYS.ACTIVITY_LOGS, []));
    setWorkforceLogs(getStoredForUser(uid, BASE_KEYS.WORKFORCE_LOGS, []));
  }, []);

  // Cloud workspace synchronization
  const buildWorkspaceData = useCallback((): WorkspaceData => ({
    company,
    team: teamMembers,
    budget_categories: budgetCategories,
    projects,
    selected_project_id: selectedProjectId,
    towers,
    floors,
    units,
    customers,
    payments,
    tasks,
    milestones,
    materials,
    workers,
    contractors,
    vendors,
    expenses,
    daily_reports: dailyReports,
    documents,
    cameras,
    incidents,
    custom_proj_fields: customProjectFields,
    custom_unit_fields: customUnitFields,
    custom_cust_fields: customCustomerFields,
    budget_revisions: budgetRevisions,
    timeline_revisions: timelineRevisions,
    activity_logs: activityLogs,
    workforce_logs: workforceLogs,
  }), [
    company, teamMembers, budgetCategories, projects, selectedProjectId,
    towers, floors, units, customers, payments, tasks, milestones,
    materials, workers, contractors, vendors, expenses, dailyReports,
    documents, cameras, incidents, customProjectFields, customUnitFields,
    customCustomerFields, budgetRevisions, timelineRevisions,
    activityLogs, workforceLogs,
  ]);

  // Load cloud workspace after login
  useEffect(() => {
    if (!userId) {
      cloudLoadedForUser.current = null;
      loadingCloudWorkspace.current = false;
      setWorkspaceLoading(false);
      return;
    }

    const uid = String(userId);

    if (cloudLoadedForUser.current === uid) {
      setWorkspaceLoading(false);
      return;
    }

    let cancelled = false;

    const loadCloudWorkspace = async () => {
      loadingCloudWorkspace.current = true;
      setWorkspaceLoading(true);
      setWorkspaceSyncError(null);

      try {
        const data = await workspaceService.load();

        if (cancelled) return;

        if (Object.keys(data).length > 0) {
          if (data.company !== undefined) setCompany(data.company);
          if (data.team !== undefined) setTeamMembers(data.team);
          if (data.budget_categories !== undefined) setBudgetCategories(data.budget_categories);
          if (data.projects !== undefined) setProjects(data.projects);
          if (data.selected_project_id !== undefined) setSelectedProjectId(data.selected_project_id);
          if (data.towers !== undefined) setTowers(data.towers);
          if (data.floors !== undefined) setFloors(data.floors);
          if (data.units !== undefined) setUnits(data.units);
          if (data.customers !== undefined) setCustomers(data.customers);
          if (data.payments !== undefined) setPayments(data.payments);
          if (data.tasks !== undefined) setTasks(data.tasks);
          if (data.milestones !== undefined) setMilestones(data.milestones);
          if (data.materials !== undefined) setMaterials(data.materials);
          if (data.workers !== undefined) setWorkers(data.workers);
          if (data.contractors !== undefined) setContractors(data.contractors);
          if (data.vendors !== undefined) setVendors(data.vendors);
          if (data.expenses !== undefined) setExpenses(data.expenses);
          if (data.daily_reports !== undefined) setDailyReports(data.daily_reports);
          if (data.documents !== undefined) setDocuments(data.documents);
          if (data.cameras !== undefined) setCameras(data.cameras);
          if (data.incidents !== undefined) setIncidents(data.incidents);
          if (data.custom_proj_fields !== undefined) setCustomProjectFields(data.custom_proj_fields);
          if (data.custom_unit_fields !== undefined) setCustomUnitFields(data.custom_unit_fields);
          if (data.custom_cust_fields !== undefined) setCustomCustomerFields(data.custom_cust_fields);
          if (data.budget_revisions !== undefined) setBudgetRevisions(data.budget_revisions);
          if (data.timeline_revisions !== undefined) setTimelineRevisions(data.timeline_revisions);
          if (data.activity_logs !== undefined) setActivityLogs(data.activity_logs);
          if (data.workforce_logs !== undefined) setWorkforceLogs(data.workforce_logs);

          const hasData = (data.projects && data.projects.length > 0) || !!data.company;
          setWorkspaceStatus(hasData ? 'WORKSPACE_READY' : 'WORKSPACE_EMPTY');
        } else {
          setWorkspaceStatus('WORKSPACE_EMPTY');
        }

        cloudLoadedForUser.current = uid;
      } catch (error: any) {
        if (cancelled) return;
        console.error("Failed to load cloud workspace:", error);
        if (error?.response?.status === 401) return; // session-expired handler signs the user out
        setWorkspaceSyncError(describeApiError(error, 'Could not reach the server.'));
        // With no cached copy we must NOT fall through to onboarding (it would look like an
        // empty account); show an explicit error with a retry instead.
        setWorkspaceStatus(prev => prev === 'WORKSPACE_LOADING' ? 'WORKSPACE_ERROR' : prev);
      } finally {
        if (!cancelled) {
          loadingCloudWorkspace.current = false;
          setWorkspaceLoading(false);
        }
      }
    };

    loadCloudWorkspace();

    return () => {
      cancelled = true;
    };
  }, [userId, syncAttempt]);

  // Retry a failed sync automatically when the browser comes back online (no polling).
  useEffect(() => {
    if (!workspaceSyncError) return;
    const onOnline = () => retryWorkspaceSync();
    window.addEventListener('online', onOnline);
    return () => window.removeEventListener('online', onOnline);
  }, [workspaceSyncError, retryWorkspaceSync]);

  // Save workspace to Supabase/PostgreSQL
  useEffect(() => {
    if (!userId) return;

    const uid = String(userId);

    if (cloudLoadedForUser.current !== uid) return;
    if (loadingCloudWorkspace.current) return;

    if (cloudSaveTimer.current) {
      clearTimeout(cloudSaveTimer.current);
    }

    cloudSaveTimer.current = setTimeout(() => {
      const snapshot = buildWorkspaceData();
      // Local cache of the synced workspace: the next visit renders instantly from it
      // while the (possibly sleeping) backend is contacted in the background.
      Object.entries(snapshot).forEach(([key, value]) => saveForUser(uid, key, value));
      workspaceService.save(snapshot)
        .then(() => setWorkspaceSyncError(null))
        .catch((error: any) => {
          console.error("Failed to save cloud workspace:", error);
          if (error?.response?.status === 401) return;
          setWorkspaceSyncError('Recent changes could not be saved to the cloud. ' + describeApiError(error, ''));
        });
    }, 700);

    return () => {
      if (cloudSaveTimer.current) {
        clearTimeout(cloudSaveTimer.current);
      }
    };
  }, [userId, buildWorkspaceData]);

  const selectedProject = projects.find(p => p.id === selectedProjectId) || (projects.length > 0 ? projects[0] : null);

  const logout = () => {
    if (cloudSaveTimer.current) {
      clearTimeout(cloudSaveTimer.current);
    }

    cloudLoadedForUser.current = null;
    loadingCloudWorkspace.current = false;
    setWorkspaceLoading(false);
    setWorkspaceSyncError(null);

    // Do not leave business data in this browser after signing out (shared devices).
    clearCacheForUser(currentUser?.id);
    authService.signOut();
    setCurrentUserState(null);

    setCompany(null);
    setTeamMembers([]);
    setBudgetCategories(DEFAULT_BUDGET_CATEGORIES);
    setProjects([]);
    setSelectedProjectId(null);
    setTowers([]);
    setFloors([]);
    setUnits([]);
    setCustomers([]);
    setPayments([]);
    setTasks([]);
    setMilestones([]);
    setMaterials([]);
    setWorkers([]);
    setContractors([]);
    setVendors([]);
    setExpenses([]);
    setDailyReports([]);
    setDocuments([]);
    setCameras([]);
    setIncidents([]);
    setCustomProjectFields([]);
    setCustomUnitFields([]);
    setCustomCustomerFields([]);
    setBudgetRevisions([]);
    setTimelineRevisions([]);
    setActivityLogs([]);
    setWorkforceLogs([]);
  };

  // An API call returned 401 (expired/invalid token): sign out cleanly instead of leaving a
  // half-logged-in shell whose saves silently fail.
  const logoutRef = useRef(logout);
  useEffect(() => {
    logoutRef.current = logout;
  });
  useEffect(() => {
    const onExpired = () => logoutRef.current();
    window.addEventListener(SESSION_EXPIRED_EVENT, onExpired);
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, onExpired);
  }, []);

  const saveCompanyProfile =(profile: CompanyProfile) => setCompany(profile);

  const addBudgetCategory = (cat: string) => {
    const trimmed = cat.trim();
    if (trimmed && !budgetCategories.includes(trimmed)) setBudgetCategories(prev => [...prev, trimmed]);
  };
  const removeBudgetCategory = (cat: string) => setBudgetCategories(prev => prev.filter(c => c !== cat));
  const renameBudgetCategory = (oldName: string, newName: string) => {
    const trimmed = newName.trim();
    if (!trimmed) return;
    setBudgetCategories(prev => prev.map(c => c === oldName ? trimmed : c));
  };

  const inviteTeamMember = (memberData: Omit<TeamMember, 'id' | 'invited_at' | 'status'>) => {
    const newMember: TeamMember = {
      ...memberData,
      id: `team_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`,
      status: 'active',
      invited_at: new Date().toISOString(),
      joined_at: new Date().toISOString()
    };
    setTeamMembers(prev => [...prev, newMember]);
    return newMember;
  };
  const removeTeamMember = (id: string) => setTeamMembers(prev => prev.filter(m => m.id !== id));

  const addCustomField = (entity: 'project' | 'unit' | 'customer', name: string) => {
    const trimmed = name.trim();
    if (!trimmed) return;
    if (entity === 'project' && !customProjectFields.includes(trimmed)) setCustomProjectFields(prev => [...prev, trimmed]);
    else if (entity === 'unit' && !customUnitFields.includes(trimmed)) setCustomUnitFields(prev => [...prev, trimmed]);
    else if (entity === 'customer' && !customCustomerFields.includes(trimmed)) setCustomCustomerFields(prev => [...prev, trimmed]);
  };
  const removeCustomField = (entity: 'project' | 'unit' | 'customer', name: string) => {
    if (entity === 'project') setCustomProjectFields(prev => prev.filter(f => f !== name));
    else if (entity === 'unit') setCustomUnitFields(prev => prev.filter(f => f !== name));
    else if (entity === 'customer') setCustomCustomerFields(prev => prev.filter(f => f !== name));
  };

  // --- Project CRUD ---
  const addProject = (pData: Omit<Project, 'id' | 'created_at' | 'spent' | 'setup_completed_steps'>, id?: string) => {
    const newProj: Project = {
      ...pData,
      id: id || `proj_${Date.now()}`,  // projects registered on the server bring their own id
      spent: 0,
      setup_completed_steps: 1,
      created_at: new Date().toISOString()
    };
    setProjects(prev => [...prev, newProj]);
    setSelectedProjectId(newProj.id);
    return newProj;
  };
  const updateProject = (id: string, updates: Partial<Project>) => setProjects(prev => prev.map(p => p.id === id ? { ...p, ...updates } : p));
  const deleteProject = (id: string) => {
    setProjects(prev => prev.filter(p => p.id !== id));
    setTowers(prev => prev.filter(t => t.project_id !== id));
    setUnits(prev => prev.filter(u => u.project_id !== id));
    setCustomers(prev => prev.filter(c => c.project_id !== id));
    setTasks(prev => prev.filter(t => t.project_id !== id));
    setMilestones(prev => prev.filter(m => m.project_id !== id));
    setMaterials(prev => prev.filter(m => m.project_id !== id));
    setWorkers(prev => prev.filter(w => w.project_id !== id));
    setExpenses(prev => prev.filter(e => e.project_id !== id));
    if (selectedProjectId === id) setSelectedProjectId(null);
  };

  // --- Tower & Floor CRUD ---
  const addTower = (tData: Omit<Tower, 'id' | 'created_at'>) => {
    const newTower: Tower = { ...tData, id: `tower_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`, created_at: new Date().toISOString() };
    setTowers(prev => [...prev, newTower]);
    return newTower;
  };
  const updateTower = (id: string, updates: Partial<Tower>) => setTowers(prev => prev.map(t => t.id === id ? { ...t, ...updates } : t));
  const deleteTower = (id: string) => {
    setTowers(prev => prev.filter(t => t.id !== id));
    setFloors(prev => prev.filter(f => f.tower_id !== id));
    setUnits(prev => prev.filter(u => u.tower_id !== id));
  };
  const addFloor = (fData: Omit<Floor, 'id'>) => {
    const newFloor: Floor = { ...fData, id: `floor_${Date.now()}_${Math.random().toString(36).substring(2, 5)}` };
    setFloors(prev => [...prev, newFloor]);
    return newFloor;
  };
  const bulkGenerateFloors = (towerId: string, totalFloors: number, unitsPerFloor: number, floorType = 'Residential') => {
    const newFloorsList: Floor[] = [];
    for (let i = 1; i <= totalFloors; i++) {
      newFloorsList.push({ id: `floor_${Date.now()}_${i}`, tower_id: towerId, floor_number: i, floor_name: `Floor ${i}`, floor_type: floorType as any, units_count: unitsPerFloor, construction_progress: 0 });
    }
    setFloors(prev => [...prev.filter(f => f.tower_id !== towerId), ...newFloorsList]);
  };

  // --- Unit Inventory ---
  const addUnit = (uData: Omit<Unit, 'id' | 'created_at'>) => {
    const newUnit: Unit = { ...uData, id: `unit_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`, created_at: new Date().toISOString() };
    setUnits(prev => [...prev, newUnit]);
    return newUnit;
  };
  const updateUnit = (id: string, updates: Partial<Unit>) => setUnits(prev => prev.map(u => u.id === id ? { ...u, ...updates } : u));
  const bulkGenerateUnits = (options: { projectId: string; towerId: string; startFloor: number; endFloor: number; flatsPerFloor: number; bhk: string; carpetArea: number; basePrice: number; otherCharges: number; }) => {
    const tower = towers.find(t => t.id === options.towerId);
    const towerPrefix = tower?.name ? tower.name.replace(/[^A-Za-z0-9]/g, '').substring(0, 3).toUpperCase() : 'U';
    const newUnits: Unit[] = [];
    for (let f = options.startFloor; f <= options.endFloor; f++) {
      for (let flatIndex = 1; flatIndex <= options.flatsPerFloor; flatIndex++) {
        const flatNo = `${towerPrefix}-${f}${flatIndex.toString().padStart(2, '0')}`;
        newUnits.push({
          id: `unit_${Date.now()}_${f}_${flatIndex}`, project_id: options.projectId, tower_id: options.towerId,
          flat_no: flatNo, floor_number: f, bhk: options.bhk, carpet_area: options.carpetArea,
          built_up_area: Math.round(options.carpetArea * 1.25), super_built_up_area: Math.round(options.carpetArea * 1.45),
          facing: flatIndex % 2 === 0 ? 'East' : 'North', parking: '1 Covered',
          base_price: options.basePrice, other_charges: options.otherCharges, total_price: options.basePrice + options.otherCharges,
          status: 'available', created_at: new Date().toISOString()
        });
      }
    }
    setUnits(prev => [...prev, ...newUnits]);
  };
  const updateUnitStatus = (id: string, status: UnitStatus, customerId?: string) => setUnits(prev => prev.map(u => u.id === id ? { ...u, status, customer_id: customerId } : u));
  const deleteUnit = (id: string) => setUnits(prev => prev.filter(u => u.id !== id));

  // --- Customer & Payment ---
  const addCustomer = (cData: Omit<Customer, 'id' | 'created_at'>) => {
    const newCustomer: Customer = { ...cData, id: `cust_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`, created_at: new Date().toISOString() };
    setCustomers(prev => [...prev, newCustomer]);
    if (newCustomer.unit_id) updateUnitStatus(newCustomer.unit_id, 'booked', newCustomer.id);
    if (newCustomer.booking_amount > 0) {
      addPayment({ customer_id: newCustomer.id, unit_id: newCustomer.unit_id, amount: newCustomer.booking_amount, date: newCustomer.booking_date || new Date().toISOString().split('T')[0], payment_method: 'Bank Transfer', notes: 'Initial Booking Deposit', receipt_no: `RCP-${Date.now().toString().slice(-4)}` });
    }
    return newCustomer;
  };
  const updateCustomer = (id: string, updates: Partial<Customer>) => setCustomers(prev => prev.map(c => c.id === id ? { ...c, ...updates } : c));
  const deleteCustomer = (id: string) => {
    const customer = customers.find(c => c.id === id);
    if (customer?.unit_id) updateUnitStatus(customer.unit_id, 'available');
    setCustomers(prev => prev.filter(c => c.id !== id));
    setPayments(prev => prev.filter(p => p.customer_id !== id));
  };
  const addPayment = (pData: Omit<PaymentRecord, 'id' | 'created_at'>) => {
    const newPayment: PaymentRecord = { ...pData, id: `pay_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`, created_at: new Date().toISOString() };
    setPayments(prev => [...prev, newPayment]);
    const cust = customers.find(c => c.id === newPayment.customer_id);
    logActivity('Payment Received', undefined, `₹${newPayment.amount.toLocaleString('en-IN')}`, `Recorded ${newPayment.payment_method} payment (${newPayment.receipt_no || 'Receipt'}) for customer ${cust?.name || 'Customer'}`);
    return newPayment;
  };
  const updatePayment = (id: string, updates: Partial<PaymentRecord>) => {
    const prevPay = payments.find(p => p.id === id);
    setPayments(prev => prev.map(p => p.id === id ? { ...p, ...updates } : p));
    if (prevPay) {
      logActivity('Payment Modified', `₹${prevPay.amount.toLocaleString('en-IN')}`, updates.amount ? `₹${updates.amount.toLocaleString('en-IN')}` : undefined, `Updated payment transaction ${prevPay.receipt_no || id}`);
    }
  };
  const deletePayment = (id: string) => {
    const prevPay = payments.find(p => p.id === id);
    setPayments(prev => prev.filter(p => p.id !== id));
    if (prevPay) {
      logActivity('Payment Deleted', `₹${prevPay.amount.toLocaleString('en-IN')}`, undefined, `Deleted payment record ${prevPay.receipt_no || id}`);
    }
  };

  // --- Tasks & Milestones ---
  const addTask = (tData: Omit<Task, 'id' | 'created_at'>) => {
    const newTask: Task = { ...tData, id: `task_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`, created_at: new Date().toISOString() };
    setTasks(prev => [...prev, newTask]);
    return newTask;
  };
  const updateTask = (id: string, updates: Partial<Task>) => setTasks(prev => prev.map(t => t.id === id ? { ...t, ...updates } : t));
  const deleteTask = (id: string) => setTasks(prev => prev.filter(t => t.id !== id));
  const addMilestone = (mData: Omit<Milestone, 'id'>) => {
    const newMs: Milestone = { ...mData, id: `ms_${Date.now()}_${Math.random().toString(36).substring(2, 5)}` };
    setMilestones(prev => [...prev, newMs]);
    return newMs;
  };
  const updateMilestone = (id: string, updates: Partial<Milestone>) => setMilestones(prev => prev.map(m => m.id === id ? { ...m, ...updates } : m));
  const deleteMilestone = (id: string) => setMilestones(prev => prev.filter(m => m.id !== id));

  // --- Materials ---
  const addMaterial = (mData: Omit<Material, 'id' | 'created_at'>) => {
    const newMat: Material = { ...mData, id: `mat_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`, created_at: new Date().toISOString() };
    setMaterials(prev => [...prev, newMat]);
    return newMat;
  };
  const updateMaterial = (id: string, updates: Partial<Material>) => setMaterials(prev => prev.map(m => m.id === id ? { ...m, ...updates } : m));
  const recordMaterialTransaction = (txData: Omit<InventoryTransaction, 'id' | 'created_at'>) => {
    setMaterials(prev => prev.map(m => {
      if (m.id === txData.material_id) {
        let updatedStock = m.current_stock;
        if (txData.type === 'purchase') updatedStock += txData.quantity;
        else if (txData.type === 'consumption') updatedStock = Math.max(0, updatedStock - txData.quantity);
        else if (txData.type === 'adjustment') updatedStock = txData.quantity;
        return { ...m, current_stock: updatedStock };
      }
      return m;
    }));
  };
  const deleteMaterial = (id: string) => setMaterials(prev => prev.filter(m => m.id !== id));

  // --- Workforce ---
  const addWorker = (wData: Omit<Worker, 'id'>) => {
    const newW: Worker = { ...wData, id: `wrk_${Date.now()}_${Math.random().toString(36).substring(2, 5)}` };
    setWorkers(prev => [...prev, newW]);
    return newW;
  };
  const updateWorker = (id: string, updates: Partial<Worker>) => setWorkers(prev => prev.map(w => w.id === id ? { ...w, ...updates } : w));
  const toggleWorkerPresence = (id: string) => setWorkers(prev => prev.map(w => w.id === id ? { ...w, is_currently_on_site: !w.is_currently_on_site } : w));
  const deleteWorker = (id: string) => setWorkers(prev => prev.filter(w => w.id !== id));

  // --- Stakeholders ---
  const addContractor = (cData: Omit<Contractor, 'id'>) => {
    const newC: Contractor = { ...cData, id: `cnt_${Date.now()}_${Math.random().toString(36).substring(2, 5)}` };
    setContractors(prev => [...prev, newC]);
    return newC;
  };
  const updateContractor = (id: string, updates: Partial<Contractor>) => setContractors(prev => prev.map(c => c.id === id ? { ...c, ...updates } : c));
  const deleteContractor = (id: string) => setContractors(prev => prev.filter(c => c.id !== id));
  const addVendor = (vData: Omit<Vendor, 'id'>) => {
    const newV: Vendor = { ...vData, id: `vnd_${Date.now()}_${Math.random().toString(36).substring(2, 5)}` };
    setVendors(prev => [...prev, newV]);
    return newV;
  };
  const updateVendor = (id: string, updates: Partial<Vendor>) => setVendors(prev => prev.map(v => v.id === id ? { ...v, ...updates } : v));
  const deleteVendor = (id: string) => setVendors(prev => prev.filter(v => v.id !== id));

  // --- Finance ---
  const addExpense = (eData: Omit<Expense, 'id' | 'created_at'>) => {
    const newExp: Expense = { ...eData, id: `exp_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`, created_at: new Date().toISOString() };
    setExpenses(prev => [...prev, newExp]);
    setProjects(prev => prev.map(p => p.id === newExp.project_id ? { ...p, spent: (p.spent || 0) + newExp.amount } : p));
    logActivity('Expense Incurred', undefined, `₹${newExp.amount.toLocaleString('en-IN')}`, `Recorded ${newExp.category} expense: "${newExp.description}"`, newExp.project_id, 'Finance', 'Expense', newExp.id);
    return newExp;
  };
  const updateExpense = (id: string, updates: Partial<Expense>) => {
    const prev = expenses.find(e => e.id === id);
    setExpenses(prevList => prevList.map(e => e.id === id ? { ...e, ...updates } : e));
    if (prev) {
      logActivity('Expense Modified', `₹${prev.amount.toLocaleString('en-IN')}`, updates.amount !== undefined ? `₹${updates.amount.toLocaleString('en-IN')}` : undefined, `Modified expense "${prev.description}"`, prev.project_id, 'Finance', 'Expense', id);
    }
  };
  const deleteExpense = (id: string) => {
    const exp = expenses.find(e => e.id === id);
    if (exp) {
      setProjects(prev => prev.map(p => p.id === exp.project_id ? { ...p, spent: Math.max(0, (p.spent || 0) - exp.amount) } : p));
      logActivity('Expense Deleted', `₹${exp.amount.toLocaleString('en-IN')}`, undefined, `Deleted expense "${exp.description}" (${exp.category})`, exp.project_id, 'Finance', 'Expense', id);
    }
    setExpenses(prev => prev.filter(e => e.id !== id));
  };

  // --- Reports & Documents ---
  const addDailyReport = (rData: Omit<DailyReport, 'id' | 'created_at'>) => {
    const newRep: DailyReport = { ...rData, id: `rep_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`, created_at: new Date().toISOString() };
    setDailyReports(prev => [newRep, ...prev]);
    logActivity('Daily Report Filed', undefined, newRep.date, `Work completed: ${newRep.work_completed || 'Site log'}`, newRep.project_id, 'Operations', 'DailyReport', newRep.id);
    return newRep;
  };
  const addDocument = (dData: Partial<DocumentItem> & { project_id: string; title: string; category: any; file_url: string }) => {
    const newDoc: DocumentItem = {
      id: dData.id ? String(dData.id) : `doc_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`,
      project_id: String(dData.project_id),
      title: dData.title,
      category: dData.category,
      file_url: dData.file_url,
      file_type: dData.file_type || 'PDF',
      file_size: dData.file_size || '1.0 MB',
      uploaded_by: dData.uploaded_by || 'Site Engineer',
      created_at: dData.created_at || new Date().toISOString()
    };
    setDocuments(prev => [newDoc, ...prev.filter(d => d.id !== newDoc.id)]);
    logActivity('Document Uploaded', undefined, newDoc.title, `Uploaded to ${newDoc.category}`, newDoc.project_id, 'Documents', 'Document', newDoc.id);
    return newDoc;
  };
  const updateDocument = (id: string, updates: Partial<DocumentItem>) => setDocuments(prev => prev.map(d => d.id === id ? { ...d, ...updates } : d));
  const deleteDocument = (id: string) => {
    const doc = documents.find(d => d.id === id);
    if (doc) {
      logActivity('Document Deleted', doc.title, undefined, `Deleted from ${doc.category}`, doc.project_id, 'Documents', 'Document', id);
    }
    setDocuments(prev => prev.filter(d => d.id !== id));
  };

  // --- Cameras & Incidents ---
  const addCamera = (cData: Omit<Camera, 'id' | 'created_at'>) => {
    const newCam: Camera = { ...cData, id: `cam_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`, created_at: new Date().toISOString() };
    setCameras(prev => [...prev, newCam]);
    logActivity('Camera Connected', undefined, newCam.name, `Added camera stream ${newCam.location}`, newCam.project_id, 'Monitoring', 'Camera', newCam.id);
    return newCam;
  };
  const updateCamera = (id: string, updates: Partial<Camera>) => setCameras(prev => prev.map(c => c.id === id ? { ...c, ...updates } : c));
  const deleteCamera = (id: string) => setCameras(prev => prev.filter(c => c.id !== id));
  const addIncident = (iData: Omit<Incident, 'id' | 'created_at'>) => {
    const newInc: Incident = { ...iData, id: `inc_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`, created_at: new Date().toISOString() };
    setIncidents(prev => [newInc, ...prev]);
    logActivity('Safety Incident Reported', undefined, newInc.severity.toUpperCase(), `${newInc.type} at ${newInc.location}`, newInc.project_id, 'Safety', 'Incident', newInc.id);
    return newInc;
  };
  const updateIncidentStatus = (id: string, status: 'new' | 'acknowledged' | 'resolved') => {
    const prev = incidents.find(i => i.id === id);
    setIncidents(prevList => prevList.map(i => i.id === id ? { ...i, status } : i));
    if (prev) {
      logActivity('Incident Status Changed', prev.status, status, `Incident "${prev.type}" marked as ${status}`, prev.project_id, 'Safety', 'Incident', id);
    }
  };


  // --- Activity Audit Logger ---
  const logActivity = (
    action: string,
    prevVal?: string,
    newVal?: string,
    details?: string,
    projectId?: string,
    module: string = 'General',
    entityType?: string,
    entityId?: string
  ) => {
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

    // Record server-side audit event asynchronously
    auditService.record({
      user_id: currentUser?.id ? String(currentUser.id) : undefined,
      user_name: currentUser?.full_name || 'Builder Admin',
      action,
      module,
      project_id: currentProjId,
      entity_type: entityType,
      entity_id: entityId,
      description: details || `${action}: ${newVal || ''}`,
      old_value: prevVal,
      new_value: newVal,
      status: 'success',
      details: details ? { note: details } : undefined
    }).catch(err => {
      console.warn('Audit record background failure:', err);
    });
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

  // --- AUTHORITATIVE DASHBOARD METRICS ---
  const metrics = useMemo<DashboardMetrics>(() => {
    return calculateDashboardMetrics({
      projects,
      selectedProjectId,
      towers,
      floors,
      units,
      customers,
      payments,
      expenses,
      tasks,
      milestones,
      workers,
      incidents,
      documents
    });
  }, [
    projects, selectedProjectId, towers, floors, units, customers,
    payments, expenses, tasks, milestones, workers, incidents, documents
  ]);

  return (
    <BuilderDataContext.Provider value={{
      currentUser, setCurrentUser, logout, workspaceLoading, workspaceStatus, workspaceSyncError, retryWorkspaceSync,
      company, saveCompanyProfile, budgetCategories, addBudgetCategory, removeBudgetCategory, renameBudgetCategory,
      teamMembers, inviteTeamMember, removeTeamMember,
      projects, selectedProject, selectedProjectId, setSelectedProjectId, setSelectedProject: (p) => setSelectedProjectId(p ? p.id : null), addProject, updateProject, deleteProject,
      towers, addTower, updateTower, deleteTower, floors, addFloor, bulkGenerateFloors,
      units, addUnit, updateUnit, bulkGenerateUnits, updateUnitStatus, deleteUnit,
      customers, addCustomer, updateCustomer, deleteCustomer, payments, addPayment, updatePayment, deletePayment,
      tasks, addTask, updateTask, deleteTask, milestones, addMilestone, updateMilestone, deleteMilestone,
      materials, addMaterial, updateMaterial, recordMaterialTransaction, deleteMaterial,
      workers, addWorker, updateWorker, toggleWorkerPresence, deleteWorker,
      contractors, addContractor, updateContractor, deleteContractor, vendors, addVendor, updateVendor, deleteVendor,
      expenses, addExpense, updateExpense, deleteExpense,
      dailyReports, addDailyReport, documents, addDocument, updateDocument, deleteDocument,
      cameras, addCamera, updateCamera, deleteCamera, incidents, addIncident, updateIncidentStatus,
      customProjectFields, customUnitFields, customCustomerFields, addCustomField, removeCustomField,
      budgetRevisions, addBudgetRevision,
      timelineRevisions, addTimelineRevision,
      activityLogs, logActivity,
      workforceLogs, addWorkforceLog, deleteWorkforceLog,
      updateFloor, deleteFloor,
      applyFloorTemplateToRange, duplicateFloorConfiguration,
      metrics
    }}>
      {children}
    </BuilderDataContext.Provider>
  );
};

export const useBuilderData = () => {
  const context = useContext(BuilderDataContext);
  if (!context) throw new Error('useBuilderData must be used within BuilderDataProvider');
  return context;
};
