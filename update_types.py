with open("frontend/src/types/index.ts", "r") as f:
    content = f.read()

# Add TeamMember interface and CustomField interface
extra_types = '''
export interface CustomField {
  id: string;
  name: string;
  field_type: 'text' | 'number' | 'date' | 'select';
  options?: string[];
}

export type RoleType = 'builder' | 'pm' | 'site_engineer' | 'contractor' | 'worker' | 'admin';

export interface TeamMember {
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
'''

if 'budget_categories?:' not in content:
    content = content.replace('website?: string;', 'website?: string;\n  budget_categories?: string[];')

if 'custom_fields?:' not in content:
    content = content.replace('setup_completed_steps: number;', 'setup_completed_steps: number;\n  custom_fields?: Record<string, string>;')
    content = content.replace('customer_id?: string;', 'customer_id?: string;\n  custom_fields?: Record<string, string>;')
    content = content.replace('notes?: string;', 'notes?: string;\n  custom_fields?: Record<string, string>;')

if 'TeamMember' not in content:
    content += extra_types

with open("frontend/src/types/index.ts", "w") as f:
    f.write(content)

print("Updated types/index.ts with TeamMember, CustomFields, and budget_categories.")
