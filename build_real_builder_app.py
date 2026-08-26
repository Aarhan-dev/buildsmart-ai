import os
from pathlib import Path

def write(filepath, content):
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"Wrote {filepath}")

# 1. src/types/index.ts
write("frontend/src/types/index.ts", '''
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
  id: string;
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
  setup_completed_steps: number; // 0 to 9
  created_at: string;
}

export interface Tower {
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
  id: string;
  tower_id: string;
  floor_number: number; // e.g. 1, 2, 3...
  floor_name?: string; // e.g. "1st Floor", "Podium", "Terrace"
  floor_type: 'Residential' | 'Commercial' | 'Parking' | 'Amenity' | 'Refuge';
  units_count: number;
  construction_progress: number; // 0 - 100
}

export type UnitStatus = 'available' | 'hold' | 'booked' | 'sold' | 'cancelled';

export interface Unit {
  id: string;
  project_id: string;
  tower_id: string;
  floor_id?: string;
  flat_no: string; // e.g. "A-101", "102"
  floor_number: number;
  bhk: string; // 1 BHK, 2 BHK, 3 BHK, 4 BHK, Penthouse, Office, Shop
  carpet_area: number; // in sq.ft
  built_up_area: number;
  super_built_up_area: number;
  facing?: string; // North, East, North-East, West, South
  parking?: string; // 1 Covered, 2 Covered, Open, None
  base_price: number;
  other_charges: number; // PLC, Clubhouse, Parking, GST
  total_price: number;
  status: UnitStatus;
  customer_id?: string;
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
  receipt_no?: string;
  created_at: string;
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
  payment_plan?: string; // Construction Linked Plan, Down Payment, Time Linked
  notes?: string;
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
  start_date?: string;
  end_date?: string;
  amount_paid: number;
  performance_rating?: number; // 1 to 5
}

export interface Vendor {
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
''')

# 2. src/utils/formatters.ts
write("frontend/src/utils/formatters.ts", '''
export const formatINR = (amount: number): string => {
  if (amount === 0) return '₹0';
  if (Math.abs(amount) >= 10000000) {
    return `₹${(amount / 10000000).toFixed(2)} Cr`;
  }
  if (Math.abs(amount) >= 100000) {
    return `₹${(amount / 100000).toFixed(2)} L`;
  }
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0
  }).format(amount);
};

export const formatNumber = (val: number): string => {
  return new Intl.NumberFormat('en-IN').format(val);
};

export const formatDate = (dateStr?: string): string => {
  if (!dateStr) return '-';
  try {
    const d = new Date(dateStr);
    return d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
  } catch {
    return dateStr;
  }
};
''')

print("Step 1: Updated types & formatters.")
