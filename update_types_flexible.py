with open("frontend/src/types/index.ts", "r") as f:
    code = f.read()

# Add new interfaces
additional_types = '''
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
'''

if 'export interface BudgetRevision' not in code:
    code += "\n" + additional_types

# Extend Project interface
code = code.replace(
    "export interface Project {",
    """export interface Project {
  status?: 'planning' | 'in_progress' | 'on_hold' | 'completed' | 'delayed';
  original_budget?: number;
  original_start_date?: string;
  original_end_date?: string;
  possession_date?: string;
  rera_completion_date?: string;
  category_budgets?: Record<string, number>;"""
)

# Extend Tower interface
code = code.replace(
    "export interface Tower {",
    """export interface Tower {
  basement_floors?: number;
  podium_floors?: number;
  ground_floor?: boolean;
  notes?: string;"""
)

# Extend Floor interface
code = code.replace(
    "export interface Floor {",
    """export interface Floor {
  notes?: string;"""
)

# Extend Unit interface
code = code.replace(
    "export interface Unit {",
    """export interface Unit {
  unit_type?: string;
  custom_notes?: string;"""
)

# Extend Contractor interface
code = code.replace(
    "export interface Contractor {",
    """export interface Contractor {
  assigned_tower_ids?: string[];
  assigned_floors?: string;
  start_date?: string;
  end_date?: string;
  status?: 'active' | 'completed' | 'on_hold' | 'terminated';
  documents_count?: number;
  notes?: string;"""
)

# Extend Vendor interface
code = code.replace(
    "export interface Vendor {",
    """export interface Vendor {
  purchase_value?: number;
  amount_paid?: number;
  pending_payment?: number;
  materials_supplied?: string;
  status?: 'active' | 'preferred' | 'inactive';
  notes?: string;"""
)

# Extend TeamMember interface
code = code.replace(
    "export interface TeamMember {",
    """export interface TeamMember {
  assigned_tower_id?: string;
  assigned_floor_or_package?: string;
  specialization?: string;
  department?: string;"""
)

with open("frontend/src/types/index.ts", "w") as f:
    f.write(code)

print("types/index.ts updated with full flexible schemas.")
