with open("frontend/src/types/index.ts", "r") as f:
    code = f.read()

# Replace duplicate start_date / end_date in Contractor
target = """export interface Contractor {
  assigned_tower_ids?: string[];
  assigned_floors?: string;
  start_date?: string;
  end_date?: string;
  status?: 'active' | 'completed' | 'on_hold' | 'terminated';
  documents_count?: number;
  notes?: string;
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
}"""

replacement = """export interface Contractor {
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
}"""

code = code.replace(target, replacement)

with open("frontend/src/types/index.ts", "w") as f:
    f.write(code)

print("Fixed Contractor interface duplicates.")
