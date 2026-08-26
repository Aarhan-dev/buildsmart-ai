code = '''import React, { createContext, useContext, useState, useEffect } from 'react';
import { 
  CompanyProfile, Project, Tower, Floor, Unit, Customer, PaymentRecord,
  Task, Milestone, Material, InventoryTransaction, Worker, Contractor,
  Vendor, Expense, DailyReport, Camera, Incident, DocumentItem, UnitStatus,
  TeamMember, RoleType, User
} from '../types';
import { authService } from '../services/authService';

interface BuilderDataContextType {
  // Auth & Current User
  currentUser: User | null;
  setCurrentUser: (user: User | null) => void;
  logout: () => void;

  // Company / Organization
  company: CompanyProfile | null;
  saveCompanyProfile: (profile: CompanyProfile) => void;
  budgetCategories: string[];
  addBudgetCategory: (cat: string) => void;
  removeBudgetCategory: (cat: string) => void;

  // Team Management & RBAC
  teamMembers: TeamMember[];
  inviteTeamMember: (member: Omit<TeamMember, 'id' | 'invited_at' | 'status'>) => TeamMember;
  removeTeamMember: (id: string) => void;

  // Projects
  projects: Project[];
  selectedProject: Project | null;
  setSelectedProject: (p: Project | null) => void;
  addProject: (p: Omit<Project, 'id' | 'created_at' | 'spent' | 'setup_completed_steps'>) => Project;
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
  recordMaterialTransaction: (tx: Omit<InventoryTransaction, 'id' | 'created_at'>) => void;
  deleteMaterial: (id: string) => void;

  // Workforce
  workers: Worker[];
  addWorker: (w: Omit<Worker, 'id'>) => Worker;
  toggleWorkerPresence: (id: string) => void;
  deleteWorker: (id: string) => void;

  // Stakeholders
  contractors: Contractor[];
  addContractor: (c: Omit<Contractor, 'id'>) => Contractor;
  deleteContractor: (id: string) => void;
  vendors: Vendor[];
  addVendor: (v: Omit<Vendor, 'id'>) => Vendor;
  deleteVendor: (id: string) => void;

  // Finance
  expenses: Expense[];
  addExpense: (e: Omit<Expense, 'id' | 'created_at'>) => Expense;
  deleteExpense: (id: string) => void;

  // Daily Reports & Documents
  dailyReports: DailyReport[];
  addDailyReport: (r: Omit<DailyReport, 'id' | 'created_at'>) => DailyReport;
  documents: DocumentItem[];
  addDocument: (d: Omit<DocumentItem, 'id' | 'created_at'>) => DocumentItem;
  deleteDocument: (id: string) => void;

  // Site Cameras & Safety Incidents
  cameras: Camera[];
  addCamera: (c: Omit<Camera, 'id' | 'created_at'>) => Camera;
  deleteCamera: (id: string) => void;
  incidents: Incident[];
  addIncident: (i: Omit<Incident, 'id' | 'created_at'>) => Incident;
  updateIncidentStatus: (id: string, status: 'new' | 'acknowledged' | 'resolved') => void;

  // Custom Fields
  customProjectFields: string[];
  customUnitFields: string[];
  customCustomerFields: string[];
  addCustomField: (entity: 'project' | 'unit' | 'customer', name: string) => void;

  // Computed Metrics
  metrics: {
    totalProjects: number;
    totalTowers: number;
    totalUnits: number;
    availableUnits: number;
    holdUnits: number;
    bookedUnits: number;
    soldUnits: number;
    agreementValue: number;
    collectedAmount: number;
    outstandingAmount: number;
    totalBudget: number;
    totalSpent: number;
    remainingBudget: number;
    activeWorkersCount: number;
    totalWorkersCount: number;
    openIncidentsCount: number;
    overallProgressPct: number;
  };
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

const STORAGE_KEYS = {
  CURRENT_USER: 'buildsmart_current_user',
  COMPANY: 'buildsmart_company',
  TEAM: 'buildsmart_team',
  BUDGET_CATEGORIES: 'buildsmart_budget_categories',
  PROJECTS: 'buildsmart_projects',
  SELECTED_PROJECT: 'buildsmart_selected_project_id',
  TOWERS: 'buildsmart_towers',
  FLOORS: 'buildsmart_floors',
  UNITS: 'buildsmart_units',
  CUSTOMERS: 'buildsmart_customers',
  PAYMENTS: 'buildsmart_payments',
  TASKS: 'buildsmart_tasks',
  MILESTONES: 'buildsmart_milestones',
  MATERIALS: 'buildsmart_materials',
  WORKERS: 'buildsmart_workers',
  CONTRACTORS: 'buildsmart_contractors',
  VENDORS: 'buildsmart_vendors',
  EXPENSES: 'buildsmart_expenses',
  DAILY_REPORTS: 'buildsmart_daily_reports',
  DOCUMENTS: 'buildsmart_documents',
  CAMERAS: 'buildsmart_cameras',
  INCIDENTS: 'buildsmart_incidents',
  CUSTOM_PROJ_FIELDS: 'buildsmart_custom_proj_fields',
  CUSTOM_UNIT_FIELDS: 'buildsmart_custom_unit_fields',
  CUSTOM_CUST_FIELDS: 'buildsmart_custom_cust_fields',
};

const getStored = <T,>(key: string, fallback: T): T => {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
};

export const BuilderDataProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [currentUser, setCurrentUser] = useState<User | null>(() => getStored(STORAGE_KEYS.CURRENT_USER, null));
  const [company, setCompany] = useState<CompanyProfile | null>(() => getStored(STORAGE_KEYS.COMPANY, null));
  const [teamMembers, setTeamMembers] = useState<TeamMember[]>(() => getStored(STORAGE_KEYS.TEAM, []));
  const [budgetCategories, setBudgetCategories] = useState<string[]>(() => getStored(STORAGE_KEYS.BUDGET_CATEGORIES, DEFAULT_BUDGET_CATEGORIES));

  const [projects, setProjects] = useState<Project[]>(() => getStored(STORAGE_KEYS.PROJECTS, []));
  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(() => getStored(STORAGE_KEYS.SELECTED_PROJECT, null));

  const [towers, setTowers] = useState<Tower[]>(() => getStored(STORAGE_KEYS.TOWERS, []));
  const [floors, setFloors] = useState<Floor[]>(() => getStored(STORAGE_KEYS.FLOORS, []));
  const [units, setUnits] = useState<Unit[]>(() => getStored(STORAGE_KEYS.UNITS, []));
  const [customers, setCustomers] = useState<Customer[]>(() => getStored(STORAGE_KEYS.CUSTOMERS, []));
  const [payments, setPayments] = useState<PaymentRecord[]>(() => getStored(STORAGE_KEYS.PAYMENTS, []));
  const [tasks, setTasks] = useState<Task[]>(() => getStored(STORAGE_KEYS.TASKS, []));
  const [milestones, setMilestones] = useState<Milestone[]>(() => getStored(STORAGE_KEYS.MILESTONES, []));
  const [materials, setMaterials] = useState<Material[]>(() => getStored(STORAGE_KEYS.MATERIALS, []));
  const [workers, setWorkers] = useState<Worker[]>(() => getStored(STORAGE_KEYS.WORKERS, []));
  const [contractors, setContractors] = useState<Contractor[]>(() => getStored(STORAGE_KEYS.CONTRACTORS, []));
  const [vendors, setVendors] = useState<Vendor[]>(() => getStored(STORAGE_KEYS.VENDORS, []));
  const [expenses, setExpenses] = useState<Expense[]>(() => getStored(STORAGE_KEYS.EXPENSES, []));
  const [dailyReports, setDailyReports] = useState<DailyReport[]>(() => getStored(STORAGE_KEYS.DAILY_REPORTS, []));
  const [documents, setDocuments] = useState<DocumentItem[]>(() => getStored(STORAGE_KEYS.DOCUMENTS, []));
  const [cameras, setCameras] = useState<Camera[]>(() => getStored(STORAGE_KEYS.CAMERAS, []));
  const [incidents, setIncidents] = useState<Incident[]>(() => getStored(STORAGE_KEYS.INCIDENTS, []));

  const [customProjectFields, setCustomProjectFields] = useState<string[]>(() => getStored(STORAGE_KEYS.CUSTOM_PROJ_FIELDS, ['Zone Code', 'Environmental Clearance']));
  const [customUnitFields, setCustomUnitFields] = useState<string[]>(() => getStored(STORAGE_KEYS.CUSTOM_UNIT_FIELDS, ['Balcony View', 'Clubhouse Facing']));
  const [customCustomerFields, setCustomCustomerFields] = useState<string[]>(() => getStored(STORAGE_KEYS.CUSTOM_CUST_FIELDS, ['Aadhaar Number', 'Co-Applicant Name']));

  // Sync state to localStorage
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.CURRENT_USER, JSON.stringify(currentUser)); }, [currentUser]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.COMPANY, JSON.stringify(company)); }, [company]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.TEAM, JSON.stringify(teamMembers)); }, [teamMembers]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.BUDGET_CATEGORIES, JSON.stringify(budgetCategories)); }, [budgetCategories]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.PROJECTS, JSON.stringify(projects)); }, [projects]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.SELECTED_PROJECT, JSON.stringify(selectedProjectId)); }, [selectedProjectId]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.TOWERS, JSON.stringify(towers)); }, [towers]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.FLOORS, JSON.stringify(floors)); }, [floors]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.UNITS, JSON.stringify(units)); }, [units]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.CUSTOMERS, JSON.stringify(customers)); }, [customers]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.PAYMENTS, JSON.stringify(payments)); }, [payments]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.TASKS, JSON.stringify(tasks)); }, [tasks]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.MILESTONES, JSON.stringify(milestones)); }, [milestones]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.MATERIALS, JSON.stringify(materials)); }, [materials]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.WORKERS, JSON.stringify(workers)); }, [workers]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.CONTRACTORS, JSON.stringify(contractors)); }, [contractors]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.VENDORS, JSON.stringify(vendors)); }, [vendors]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.EXPENSES, JSON.stringify(expenses)); }, [expenses]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.DAILY_REPORTS, JSON.stringify(dailyReports)); }, [dailyReports]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.DOCUMENTS, JSON.stringify(documents)); }, [documents]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.CAMERAS, JSON.stringify(cameras)); }, [cameras]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.INCIDENTS, JSON.stringify(incidents)); }, [incidents]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.CUSTOM_PROJ_FIELDS, JSON.stringify(customProjectFields)); }, [customProjectFields]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.CUSTOM_UNIT_FIELDS, JSON.stringify(customUnitFields)); }, [customUnitFields]);
  useEffect(() => { localStorage.setItem(STORAGE_KEYS.CUSTOM_CUST_FIELDS, JSON.stringify(customCustomerFields)); }, [customCustomerFields]);

  const selectedProject = projects.find(p => p.id === selectedProjectId) || (projects.length > 0 ? projects[0] : null);

  const logout = () => {
    authService.signOut();
    setCurrentUser(null);
  };

  const saveCompanyProfile = (profile: CompanyProfile) => {
    setCompany(profile);
  };

  const addBudgetCategory = (cat: string) => {
    const trimmed = cat.trim();
    if (trimmed && !budgetCategories.includes(trimmed)) {
      setBudgetCategories(prev => [...prev, trimmed]);
    }
  };

  const removeBudgetCategory = (cat: string) => {
    setBudgetCategories(prev => prev.filter(c => c !== cat));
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

  const removeTeamMember = (id: string) => {
    setTeamMembers(prev => prev.filter(m => m.id !== id));
  };

  const addCustomField = (entity: 'project' | 'unit' | 'customer', name: string) => {
    const trimmed = name.trim();
    if (!trimmed) return;
    if (entity === 'project' && !customProjectFields.includes(trimmed)) {
      setCustomProjectFields(prev => [...prev, trimmed]);
    } else if (entity === 'unit' && !customUnitFields.includes(trimmed)) {
      setCustomUnitFields(prev => [...prev, trimmed]);
    } else if (entity === 'customer' && !customCustomerFields.includes(trimmed)) {
      setCustomCustomerFields(prev => [...prev, trimmed]);
    }
  };

  const addProject = (pData: Omit<Project, 'id' | 'created_at' | 'spent' | 'setup_completed_steps'>) => {
    const newProj: Project = {
      ...pData,
      id: `proj_${Date.now()}`,
      spent: 0,
      setup_completed_steps: 1,
      created_at: new Date().toISOString()
    };
    setProjects(prev => [...prev, newProj]);
    setSelectedProjectId(newProj.id);
    return newProj;
  };

  const updateProject = (id: string, updates: Partial<Project>) => {
    setProjects(prev => prev.map(p => p.id === id ? { ...p, ...updates } : p));
  };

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
    if (selectedProjectId === id) {
      setSelectedProjectId(null);
    }
  };

  const addTower = (tData: Omit<Tower, 'id' | 'created_at'>) => {
    const newTower: Tower = {
      ...tData,
      id: `tower_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`,
      created_at: new Date().toISOString()
    };
    setTowers(prev => [...prev, newTower]);
    return newTower;
  };

  const updateTower = (id: string, updates: Partial<Tower>) => {
    setTowers(prev => prev.map(t => t.id === id ? { ...t, ...updates } : t));
  };

  const deleteTower = (id: string) => {
    setTowers(prev => prev.filter(t => t.id !== id));
    setFloors(prev => prev.filter(f => f.tower_id !== id));
    setUnits(prev => prev.filter(u => u.tower_id !== id));
  };

  const addFloor = (fData: Omit<Floor, 'id'>) => {
    const newFloor: Floor = {
      ...fData,
      id: `floor_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`
    };
    setFloors(prev => [...prev, newFloor]);
    return newFloor;
  };

  const bulkGenerateFloors = (towerId: string, totalFloors: number, unitsPerFloor: number, floorType = 'Residential') => {
    const newFloorsList: Floor[] = [];
    for (let i = 1; i <= totalFloors; i++) {
      newFloorsList.push({
        id: `floor_${Date.now()}_${i}`,
        tower_id: towerId,
        floor_number: i,
        floor_name: `Floor ${i}`,
        floor_type: floorType as any,
        units_count: unitsPerFloor,
        construction_progress: 0
      });
    }
    setFloors(prev => [...prev.filter(f => f.tower_id !== towerId), ...newFloorsList]);
  };

  const addUnit = (uData: Omit<Unit, 'id' | 'created_at'>) => {
    const newUnit: Unit = {
      ...uData,
      id: `unit_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`,
      created_at: new Date().toISOString()
    };
    setUnits(prev => [...prev, newUnit]);
    return newUnit;
  };

  const bulkGenerateUnits = (options: {
    projectId: string;
    towerId: string;
    startFloor: number;
    endFloor: number;
    flatsPerFloor: number;
    bhk: string;
    carpetArea: number;
    basePrice: number;
    otherCharges: number;
  }) => {
    const tower = towers.find(t => t.id === options.towerId);
    const towerPrefix = tower?.name ? tower.name.replace(/[^A-Za-z0-9]/g, '').substring(0, 3).toUpperCase() : 'U';
    const newUnits: Unit[] = [];

    for (let f = options.startFloor; f <= options.endFloor; f++) {
      for (let flatIndex = 1; flatIndex <= options.flatsPerFloor; flatIndex++) {
        const flatNo = `${towerPrefix}-${f}${flatIndex.toString().padStart(2, '0')}`;
        newUnits.push({
          id: `unit_${Date.now()}_${f}_${flatIndex}`,
          project_id: options.projectId,
          tower_id: options.towerId,
          flat_no: flatNo,
          floor_number: f,
          bhk: options.bhk,
          carpet_area: options.carpetArea,
          built_up_area: Math.round(options.carpetArea * 1.25),
          super_built_up_area: Math.round(options.carpetArea * 1.45),
          facing: flatIndex % 2 === 0 ? 'East' : 'North',
          parking: '1 Covered',
          base_price: options.basePrice,
          other_charges: options.otherCharges,
          total_price: options.basePrice + options.otherCharges,
          status: 'available',
          created_at: new Date().toISOString()
        });
      }
    }
    setUnits(prev => [...prev, ...newUnits]);
  };

  const updateUnitStatus = (id: string, status: UnitStatus, customerId?: string) => {
    setUnits(prev => prev.map(u => u.id === id ? { ...u, status, customer_id: customerId } : u));
  };

  const deleteUnit = (id: string) => {
    setUnits(prev => prev.filter(u => u.id !== id));
  };

  const addCustomer = (cData: Omit<Customer, 'id' | 'created_at'>) => {
    const newCustomer: Customer = {
      ...cData,
      id: `cust_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`,
      created_at: new Date().toISOString()
    };
    setCustomers(prev => [...prev, newCustomer]);
    
    // Auto update unit status
    if (newCustomer.unit_id) {
      updateUnitStatus(newCustomer.unit_id, 'booked', newCustomer.id);
    }
    
    // Auto record initial booking payment if provided
    if (newCustomer.booking_amount > 0) {
      addPayment({
        customer_id: newCustomer.id,
        unit_id: newCustomer.unit_id,
        amount: newCustomer.booking_amount,
        date: newCustomer.booking_date || new Date().toISOString().split('T')[0],
        payment_method: 'Bank Transfer',
        notes: 'Initial Booking Deposit Token',
        receipt_no: `RCP-${Date.now().toString().slice(-4)}`
      });
    }
    return newCustomer;
  };

  const updateCustomer = (id: string, updates: Partial<Customer>) => {
    setCustomers(prev => prev.map(c => c.id === id ? { ...c, ...updates } : c));
  };

  const deleteCustomer = (id: string) => {
    const customer = customers.find(c => c.id === id);
    if (customer?.unit_id) {
      updateUnitStatus(customer.unit_id, 'available');
    }
    setCustomers(prev => prev.filter(c => c.id !== id));
    setPayments(prev => prev.filter(p => p.customer_id !== id));
  };

  const addPayment = (pData: Omit<PaymentRecord, 'id' | 'created_at'>) => {
    const newPayment: PaymentRecord = {
      ...pData,
      id: `pay_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`,
      created_at: new Date().toISOString()
    };
    setPayments(prev => [...prev, newPayment]);
    return newPayment;
  };

  const addTask = (tData: Omit<Task, 'id' | 'created_at'>) => {
    const newTask: Task = {
      ...tData,
      id: `task_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`,
      created_at: new Date().toISOString()
    };
    setTasks(prev => [...prev, newTask]);
    return newTask;
  };

  const updateTask = (id: string, updates: Partial<Task>) => {
    setTasks(prev => prev.map(t => t.id === id ? { ...t, ...updates } : t));
  };

  const deleteTask = (id: string) => {
    setTasks(prev => prev.filter(t => t.id !== id));
  };

  const addMilestone = (mData: Omit<Milestone, 'id'>) => {
    const newMilestone: Milestone = {
      ...mData,
      id: `ms_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`
    };
    setMilestones(prev => [...prev, newMilestone]);
    return newMilestone;
  };

  const updateMilestone = (id: string, updates: Partial<Milestone>) => {
    setMilestones(prev => prev.map(m => m.id === id ? { ...m, ...updates } : m));
  };

  const deleteMilestone = (id: string) => {
    setMilestones(prev => prev.filter(m => m.id !== id));
  };

  const addMaterial = (mData: Omit<Material, 'id' | 'created_at'>) => {
    const newMaterial: Material = {
      ...mData,
      id: `mat_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`,
      created_at: new Date().toISOString()
    };
    setMaterials(prev => [...prev, newMaterial]);
    return newMaterial;
  };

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

  const deleteMaterial = (id: string) => {
    setMaterials(prev => prev.filter(m => m.id !== id));
  };

  const addWorker = (wData: Omit<Worker, 'id'>) => {
    const newWorker: Worker = {
      ...wData,
      id: `wrk_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`
    };
    setWorkers(prev => [...prev, newWorker]);
    return newWorker;
  };

  const toggleWorkerPresence = (id: string) => {
    setWorkers(prev => prev.map(w => w.id === id ? { ...w, is_currently_on_site: !w.is_currently_on_site } : w));
  };

  const deleteWorker = (id: string) => {
    setWorkers(prev => prev.filter(w => w.id !== id));
  };

  const addContractor = (cData: Omit<Contractor, 'id'>) => {
    const newContractor: Contractor = {
      ...cData,
      id: `cnt_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`
    };
    setContractors(prev => [...prev, newContractor]);
    return newContractor;
  };

  const deleteContractor = (id: string) => {
    setContractors(prev => prev.filter(c => c.id !== id));
  };

  const addVendor = (vData: Omit<Vendor, 'id'>) => {
    const newVendor: Vendor = {
      ...vData,
      id: `vnd_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`
    };
    setVendors(prev => [...prev, newVendor]);
    return newVendor;
  };

  const deleteVendor = (id: string) => {
    setVendors(prev => prev.filter(v => v.id !== id));
  };

  const addExpense = (eData: Omit<Expense, 'id' | 'created_at'>) => {
    const newExpense: Expense = {
      ...eData,
      id: `exp_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`,
      created_at: new Date().toISOString()
    };
    setExpenses(prev => [...prev, newExpense]);
    
    setProjects(prev => prev.map(p => {
      if (p.id === newExpense.project_id) {
        return { ...p, spent: (p.spent || 0) + newExpense.amount };
      }
      return p;
    }));
    return newExpense;
  };

  const deleteExpense = (id: string) => {
    const exp = expenses.find(e => e.id === id);
    if (exp) {
      setProjects(prev => prev.map(p => {
        if (p.id === exp.project_id) {
          return { ...p, spent: Math.max(0, (p.spent || 0) - exp.amount) };
        }
        return p;
      }));
    }
    setExpenses(prev => prev.filter(e => e.id !== id));
  };

  const addDailyReport = (rData: Omit<DailyReport, 'id' | 'created_at'>) => {
    const newReport: DailyReport = {
      ...rData,
      id: `rep_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`,
      created_at: new Date().toISOString()
    };
    setDailyReports(prev => [newReport, ...prev]);
    return newReport;
  };

  const addDocument = (dData: Omit<DocumentItem, 'id' | 'created_at'>) => {
    const newDoc: DocumentItem = {
      ...dData,
      id: `doc_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`,
      created_at: new Date().toISOString()
    };
    setDocuments(prev => [...prev, newDoc]);
    return newDoc;
  };

  const deleteDocument = (id: string) => {
    setDocuments(prev => prev.filter(d => d.id !== id));
  };

  const addCamera = (cData: Omit<Camera, 'id' | 'created_at'>) => {
    const newCam: Camera = {
      ...cData,
      id: `cam_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`,
      created_at: new Date().toISOString()
    };
    setCameras(prev => [...prev, newCam]);
    return newCam;
  };

  const deleteCamera = (id: string) => {
    setCameras(prev => prev.filter(c => c.id !== id));
  };

  const addIncident = (iData: Omit<Incident, 'id' | 'created_at'>) => {
    const newIncident: Incident = {
      ...iData,
      id: `inc_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`,
      created_at: new Date().toISOString()
    };
    setIncidents(prev => [newIncident, ...prev]);
    return newIncident;
  };

  const updateIncidentStatus = (id: string, status: 'new' | 'acknowledged' | 'resolved') => {
    setIncidents(prev => prev.map(i => i.id === id ? { ...i, status } : i));
  };

  // Real-time calculated metrics across selected project or whole portfolio
  const filteredUnits = selectedProjectId ? units.filter(u => u.project_id === selectedProjectId) : units;
  const filteredCustomers = selectedProjectId ? customers.filter(c => c.project_id === selectedProjectId) : customers;
  const filteredPayments = selectedProjectId 
    ? payments.filter(p => {
        const cust = customers.find(c => c.id === p.customer_id);
        return cust?.project_id === selectedProjectId;
      })
    : payments;
  const filteredExpenses = selectedProjectId ? expenses.filter(e => e.project_id === selectedProjectId) : expenses;
  const filteredWorkers = selectedProjectId ? workers.filter(w => w.project_id === selectedProjectId) : workers;
  const filteredIncidents = selectedProjectId ? incidents.filter(i => i.project_id === selectedProjectId) : incidents;

  const totalAgreementValue = filteredCustomers.reduce((sum, c) => sum + (c.agreement_value || 0), 0);
  const totalCollected = filteredPayments.reduce((sum, p) => sum + (p.amount || 0), 0);
  const totalOutstanding = Math.max(0, totalAgreementValue - totalCollected);

  const totalBudget = selectedProject ? selectedProject.budget : projects.reduce((s, p) => s + (p.budget || 0), 0);
  const totalSpent = filteredExpenses.reduce((s, e) => s + (e.amount || 0), 0);
  const remainingBudget = Math.max(0, totalBudget - totalSpent);

  const relevantTasks = selectedProjectId ? tasks.filter(t => t.project_id === selectedProjectId) : tasks;
  const overallProgressPct = relevantTasks.length > 0
    ? Math.round(relevantTasks.reduce((sum, t) => sum + (t.progress_pct || 0), 0) / relevantTasks.length)
    : (towers.length > 0 ? Math.round(towers.reduce((sum, t) => sum + (t.current_progress || 0), 0) / towers.length) : 0);

  const metrics = {
    totalProjects: projects.length,
    totalTowers: (selectedProjectId ? towers.filter(t => t.project_id === selectedProjectId) : towers).length,
    totalUnits: filteredUnits.length,
    availableUnits: filteredUnits.filter(u => u.status === 'available').length,
    holdUnits: filteredUnits.filter(u => u.status === 'hold').length,
    bookedUnits: filteredUnits.filter(u => u.status === 'booked').length,
    soldUnits: filteredUnits.filter(u => u.status === 'sold').length,
    agreementValue: totalAgreementValue,
    collectedAmount: totalCollected,
    outstandingAmount: totalOutstanding,
    totalBudget: totalBudget,
    totalSpent: totalSpent,
    remainingBudget: remainingBudget,
    activeWorkersCount: filteredWorkers.filter(w => w.is_currently_on_site).length,
    totalWorkersCount: filteredWorkers.length,
    openIncidentsCount: filteredIncidents.filter(i => i.status !== 'resolved').length,
    overallProgressPct: overallProgressPct
  };

  return (
    <BuilderDataContext.Provider value={{
      currentUser,
      setCurrentUser,
      logout,
      company,
      saveCompanyProfile,
      budgetCategories,
      addBudgetCategory,
      removeBudgetCategory,
      teamMembers,
      inviteTeamMember,
      removeTeamMember,
      projects,
      selectedProject,
      setSelectedProject: (p) => setSelectedProjectId(p ? p.id : null),
      addProject,
      updateProject,
      deleteProject,
      towers,
      addTower,
      updateTower,
      deleteTower,
      floors,
      addFloor,
      bulkGenerateFloors,
      units,
      addUnit,
      bulkGenerateUnits,
      updateUnitStatus,
      deleteUnit,
      customers,
      addCustomer,
      updateCustomer,
      deleteCustomer,
      payments,
      addPayment,
      tasks,
      addTask,
      updateTask,
      deleteTask,
      milestones,
      addMilestone,
      updateMilestone,
      deleteMilestone,
      materials,
      addMaterial,
      recordMaterialTransaction,
      deleteMaterial,
      workers,
      addWorker,
      toggleWorkerPresence,
      deleteWorker,
      contractors,
      addContractor,
      deleteContractor,
      vendors,
      addVendor,
      deleteVendor,
      expenses,
      addExpense,
      deleteExpense,
      dailyReports,
      addDailyReport,
      documents,
      addDocument,
      deleteDocument,
      cameras,
      addCamera,
      deleteCamera,
      incidents,
      addIncident,
      updateIncidentStatus,
      customProjectFields,
      customUnitFields,
      customCustomerFields,
      addCustomField,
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
'''

with open("frontend/src/context/BuilderDataContext.tsx", "w") as f:
    f.write(code)

print("Updated BuilderDataContext.tsx with team, auth, and budget/custom field methods.")
