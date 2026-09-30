export interface CompanyProfile {
  name: string;
  logo?: string;
  company_type: string; // Private Limited, Partnership, LLP, Proprietorship
  owner_name: string;
  phone: string;
  email: string;
  office_address: string;
  city: string;
  state: string;
  gstin?: string;
  website?: string;
  budget_categories?: string[];
  created_at: string;
}

export type ProjectType = 
  | 'Residential' 
  | 'Commercial' 
  | 'Mixed Use' 
  | 'Industrial' 
  | 'Villa' 
  | 'Township' 
  | 'Redevelopment';

export interface Project {
  status?: 'planning' | 'in_progress' | 'on_hold' | 'completed' | 'delayed';
  original_budget?: number;
  original_start_date?: string;
  original_end_date?: string;
  possession_date?: string;
  rera_completion_date?: string;
  category_budgets?: Record<string, number>;
  id: string;
  backend_project_id?: number;
  project_code: string;
  name: string;
  project_type: ProjectType;
  location: string;
  address?: string;
  city?: string;
  state?: string;
  rera_number?: string;
  start_date: string;
  expected_end_date: string;
  budget: number;
  spent: number;
  project_manager?: string;
  description?: string;
  cover_image?: string;
  setup_completed_steps: number;
  custom_fields?: Record<string, string>; // 0 to 9
  created_at: string;
}

export interface Tower {
  basement_floors?: number;
  podium_floors?: number;
  ground_floor?: boolean;
  parking_capacity?: number;
  description?: string;
  notes?: string;
  id: string;
  project_id: string;
  name: string; // e.g. "Tower A", "Building 1", "Wing B"
  floors_count: number;
  units_count: number;
  tower_type: string; // Residential, Commercial, Mixed
  start_date?: string;
  expected_end_date?: string;
  current_progress: number; // 0 - 100
  created_at: string;
}

export interface Floor {
  notes?: string;
  id: string;
  tower_id: string;
  floor_number: number; // e.g. -2, -1, 0, 1, 2, 3...
  floor_name?: string; // e.g. "Basement 2", "Ground Floor", "Podium 1", "Floor 1", "Penthouse Level"
  floor_type: string; // 'Residential' | 'Commercial' | 'Parking' | 'Amenity' | 'Refuge' | 'Service' | 'Penthouse' | 'Terrace' | 'Basement' | 'Podium' | 'Ground' | 'Custom';
  pricing_rate_per_sqft?: number;
  units_count: number;
  construction_progress: number; // 0 - 100
}

export type UnitStatus = 'available' | 'hold' | 'booked' | 'sold' | 'cancelled';

export interface Unit {
  unit_type?: string;
  custom_notes?: string;
  id: string;
  project_id: string;
  tower_id: string;
  floor_id?: string;
  flat_no: string; // e.g. "A-101", "102"
  floor_number: number;
  bhk: string; // Studio, 1 BHK, 2 BHK, 3 BHK, 4 BHK, 5 BHK, 6 BHK, Penthouse, Duplex, Triplex, Villa, Commercial, Shop, Office, Custom
  carpet_area: number; // in sq.ft
  built_up_area: number;
  super_built_up_area: number;
  rate_per_sqft?: number;
  pricing_area_basis?: 'carpet' | 'super_built_up' | 'custom';
  is_manual_price?: boolean;
  facing?: string; // North, East, North-East, West, South, etc.
  parking?: string; // 1 Covered, 2 Covered, Open, None, etc.
  base_price: number;
  other_charges: number; // PLC, Clubhouse, Parking, GST
  total_price: number;
  status: UnitStatus;
  customer_id?: string;
  custom_fields?: Record<string, string>;
  created_at: string;
}

export type PaymentMethod = 'Bank Transfer' | 'UPI' | 'Cheque' | 'Cash' | 'Other';

export interface PaymentRecord {
  id: string;
  customer_id: string;
  unit_id: string;
  amount: number;
  date: string;
  payment_method: PaymentMethod;
  transaction_ref?: string;
  notes?: string;
  custom_fields?: Record<string, string>;
  receipt_no?: string;
  created_at: string;
}

export type LeadStage = 'new_enquiry' | 'contacted' | 'site_visit' | 'negotiation' | 'booked' | 'sold' | 'lost';
export type LeadSource = 'Website' | 'Walk-in' | 'Channel Partner' | 'Referral' | 'Digital Ads' | 'Direct Call' | 'Other';

export interface SiteVisitLog {
  id: string;
  date: string;
  time?: string;
  conducted_by?: string;
  notes: string;
  feedback_rating?: number; // 1 - 5
  status?: 'scheduled' | 'completed' | 'cancelled';
}

export interface Customer {
  id: string;
  name: string;
  phone: string;
  email: string;
  address?: string;
  pan?: string;
  project_id: string;
  tower_id: string;
  unit_id: string;
  agreement_value: number;
  booking_date: string;
  booking_amount: number;
  stage?: LeadStage;
  lead_source?: LeadSource;
  assigned_salesperson?: string;
  bhk_preference?: string;
  budget_range?: string;
  site_visits?: SiteVisitLog[];
  payment_plan?: string; // Construction Linked Plan, Down Payment, Time Linked
  notes?: string;
  custom_fields?: Record<string, string>;
  created_at: string;
}

export interface Task {
  id: string;
  project_id: string;
  tower_id?: string;
  floor_number?: number;
  name: string;
  description?: string;
  assigned_person?: string;
  contractor_id?: string;
  start_date: string;
  deadline: string;
  priority: 'low' | 'medium' | 'high' | 'urgent';
  status: 'not_started' | 'in_progress' | 'completed' | 'delayed';
  progress_pct: number;
  created_at: string;
}

export interface Milestone {
  id: string;
  project_id: string;
  tower_id?: string;
  name: string;
  start_date?: string;
  target_date: string;
  progress_pct: number;
  status: 'pending' | 'in_progress' | 'completed';
  order_index: number;
}

export interface Material {
  id: string;
  project_id: string;
  name: string;
  category: string; // Cement, Steel, Sand, Bricks, Electrical, Plumbing, Tiles, Paint, Other
  unit: string; // Bags, Tonnes, Cu.m, Blocks, Liters, Meters, Pieces
  current_stock: number;
  min_stock_level: number;
  supplier?: string;
  purchase_rate: number;
  storage_location?: string;
  created_at: string;
}

export interface InventoryTransaction {
  id: string;
  material_id: string;
  project_id: string;
  type: 'purchase' | 'consumption' | 'adjustment';
  quantity: number;
  rate: number;
  date: string;
  notes?: string;
  custom_fields?: Record<string, string>;
  created_at: string;
}

export interface Worker {
  id: string;
  project_id: string;
  tower_id?: string;
  worker_code: string;
  name: string;
  photo?: string;
  role: string;
  contractor_id?: string;
  phone?: string;
  joining_date: string;
  status: 'active' | 'on_leave' | 'inactive';
  is_currently_on_site: boolean;
  safety_violations_count: number;
}

export interface Contractor {
  id: string;
  name: string;
  company: string;
  contact_person?: string;
  phone: string;
  email?: string;
  gstin?: string;
  category: string; // Civil, RCC, Electrical, Plumbing, Painting, Glazing, Waterproofing, HVAC
  contract_value: number;
  assigned_project_id: string;
  assigned_tower_ids?: string[];
  assigned_floors?: string;
  start_date?: string;
  end_date?: string;
  status?: 'active' | 'completed' | 'on_hold' | 'terminated';
  documents_count?: number;
  amount_paid: number;
  performance_rating?: number; // 1 to 5
  notes?: string;
}

export interface Vendor {
  purchase_value?: number;
  amount_paid?: number;
  pending_payment?: number;
  materials_supplied?: string;
  status?: 'active' | 'preferred' | 'inactive';
  notes?: string;
  id: string;
  name: string;
  company: string;
  contact_person?: string;
  phone: string;
  email?: string;
  gstin?: string;
  address?: string;
  category: string; // Cement, Rebar Steel, Aggregates, Sanitary, Electricals, Safety Gear
}

export type ExpenseCategory = 
  | 'Materials' 
  | 'Labour' 
  | 'Contractor' 
  | 'Equipment' 
  | 'Transportation' 
  | 'Marketing' 
  | 'Administrative' 
  | 'Other';

export interface Expense {
  id: string;
  project_id: string;
  amount: number;
  category: ExpenseCategory;
  date: string;
  vendor_id?: string;
  contractor_id?: string;
  description: string;
  gst_amount?: number;
  invoice_ref?: string;
  payment_status: 'paid' | 'pending' | 'overdue';
  created_at: string;
}

export interface DailyReport {
  id: string;
  project_id: string;
  tower_id?: string;
  date: string;
  weather: string;
  workers_count: number;
  work_completed: string;
  materials_used?: string;
  equipment_used?: string;
  problems?: string;
  safety_incidents?: string;
  notes?: string;
  custom_fields?: Record<string, string>;
  photos?: string[];
  videos?: string[];
  created_at: string;
}

export interface Camera {
  id: string;
  project_id: string;
  tower_id?: string;
  camera_code: string;
  name: string;
  location: string;
  camera_type: 'Webcam' | 'Uploaded Video' | 'Simulated Feed' | 'RTSP Stream';
  stream_url?: string;
  status: 'online' | 'offline' | 'error';
  connection_status?: 'disconnected' | 'connecting' | 'live';
  stream_type?: string;
  fps?: number;
  resolution?: string;
  created_at: string;
}

export interface RestrictedZone {
  id: string;
  camera_id: string;
  zone_name: string;
  polygon_coords: string; // JSON array [[x,y],...]
  severity: 'medium' | 'high' | 'critical';
}

export interface Incident {
  id: string;
  incident_code: string;
  project_id: string;
  tower_id?: string;
  type: string; // Missing Helmet, Missing Vest, Restricted Zone, Fall Hazard, Fire/Smoke
  severity: 'low' | 'medium' | 'high' | 'critical';
  timestamp: string;
  location: string;
  description: string;
  snapshot_url?: string;
  image_url?: string;
  confidence?: number;
  assigned_person?: string;
  status: 'new' | 'acknowledged' | 'resolved';
  created_at: string;
}

export interface DocumentItem {
  id: string;
  project_id: string;
  title: string;
  category: 'plans' | 'contracts' | 'invoices' | 'permits' | 'certificates' | 'inspection_reports';
  file_url: string;
  file_type: string;
  file_size: string;
  uploaded_by: string;
  created_at: string;
}

export interface User {
  id: number | string;
  email: string;
  full_name: string;
  role: string;
  phone?: string;
  avatar_url?: string;
  is_active: boolean;
  is_verified?: boolean;
  email_confirmed_at?: string;
  created_at: string;
}

export interface CustomField {
  id: string;
  name: string;
  field_type: 'text' | 'number' | 'date' | 'select';
  options?: string[];
}

export type RoleType = 'builder' | 'pm' | 'site_engineer' | 'contractor' | 'worker' | 'admin';

export interface TeamMember {
  assigned_tower_id?: string;
  assigned_floor_or_package?: string;
  specialization?: string;
  department?: string;
  id: string;
  name: string;
  username?: string;
  email: string;
  phone?: string;
  role: RoleType;
  assigned_project_ids: string[];
  status: 'active' | 'invited' | 'suspended';
  invited_at: string;
  joined_at?: string;
}


export interface BudgetRevision {
  id: string;
  project_id: string;
  previous_amount: number;
  new_amount: number;
  reason: string;
  date: string;
  user_name: string;
}

export interface TimelineRevision {
  id: string;
  project_id: string;
  previous_target_date: string;
  new_target_date: string;
  previous_start_date?: string;
  new_start_date?: string;
  reason: string;
  date: string;
  user_name: string;
}

export interface ProjectActivityLog {
  id: string;
  project_id: string;
  action: string;
  previous_value?: string;
  new_value?: string;
  details?: string;
  date: string;
  user_name: string;
}

export interface WorkforceLog {
  id: string;
  project_id: string;
  contractor_id?: string;
  category: string; // Skilled, Semi-skilled, Unskilled, Civil, Electrical, Plumbing, Carpentry, Painting, Custom
  skill_type?: string;
  workers_count: number;
  tower_id?: string;
  floor?: string;
  shift: 'Day' | 'Night';
  date: string;
  labour_cost?: number;
  status: 'present' | 'absent' | 'half_day';
  notes?: string;
}

export type AuthStatus = 'AUTH_LOADING' | 'AUTHENTICATED' | 'UNAUTHENTICATED';
export type WorkspaceStatus = 'WORKSPACE_LOADING' | 'WORKSPACE_READY' | 'WORKSPACE_EMPTY' | 'WORKSPACE_ERROR';

export interface AuditLogEntry {
  id: string | number;
  timestamp?: string;
  created_at: string;
  user_id?: string | number | null;
  user_name: string;
  action: string;
  module?: 'Projects' | 'Towers & Units' | 'Sales' | 'Finance' | 'Construction' | 'Documents' | 'Workforce' | 'AI Safety' | 'Admin' | 'General' | string;
  project_id?: string | number | null;
  project_name?: string;
  entity_type?: string;
  entity_id?: string | null;
  description: string;
  old_value?: string | null;
  new_value?: string | null;
  status?: 'success' | 'warning' | 'failed' | string;
  ip_address?: string | null;
  details?: string | Record<string, any>;
}

export interface AuditStats {
  total_activities?: number;
  total_logs?: number;
  today_activities?: number;
  critical_actions?: number;
  failed_actions?: number;
}

export interface CashflowPoint {
  month: string;
  agreements: number;
  collections: number;
  expenses: number;
}

export interface TowerProgressPoint {
  id: string;
  name: string;
  progress: number;
  units: number;
  floors: number;
}

export interface DashboardMetrics {
  totalProjects: number;
  activeProjects: number;
  totalTowers: number;
  totalUnits: number;
  availableUnits: number;
  holdUnits: number;
  bookedUnits: number;
  soldUnits: number;
  agreementValue: number;
  collectedAmount: number;
  outstandingAmount: number;
  collectionPercentage: number;
  totalBudget: number;
  totalSpent: number;
  remainingBudget: number;
  budgetUtilizationPct: number;
  activeWorkersCount: number;
  totalWorkersCount: number;
  openIncidentsCount: number;
  totalIncidentsCount: number;
  overallProgressPct: number;
  totalDocumentsCount: number;
  cashflowTrend: CashflowPoint[];
  towerProgressList: TowerProgressPoint[];
}
