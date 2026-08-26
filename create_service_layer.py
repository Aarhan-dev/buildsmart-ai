import os
from pathlib import Path

def write(filepath, content):
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"Wrote {filepath}")

# 1. src/services/supabaseClient.ts
write("frontend/src/services/supabaseClient.ts", '''
import { createClient } from '@supabase/supabase-js';

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL || 'https://demo-buildsmart.supabase.co';
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY || 'demo-anon-key';

export const isSupabaseConfigured = () => {
  return (
    import.meta.env.VITE_SUPABASE_URL &&
    import.meta.env.VITE_SUPABASE_ANON_KEY &&
    !import.meta.env.VITE_SUPABASE_URL.includes('demo-buildsmart')
  );
};

export const supabase = createClient(supabaseUrl, supabaseAnonKey, {
  auth: {
    persistSession: true,
    autoRefreshToken: true,
    detectSessionInUrl: true,
  },
});
''')

# 2. src/services/authService.ts
write("frontend/src/services/authService.ts", '''
import { supabase, isSupabaseConfigured } from './supabaseClient';
import { User } from '../types';

export const authService = {
  async signUp(email: string, password: string, fullName: string) {
    if (isSupabaseConfigured()) {
      const { data, error } = await supabase.auth.signUp({
        email,
        password,
        options: {
          data: { full_name: fullName, role: 'builder' }
        }
      });
      if (error) throw error;
      return data;
    } else {
      // Local persistent mock user
      const user: User = {
        id: `usr_${Date.now()}`,
        email: email.toLowerCase().trim(),
        full_name: fullName,
        role: 'builder',
        is_active: true,
        created_at: new Date().toISOString()
      };
      localStorage.setItem('buildsmart_current_user', JSON.stringify(user));
      localStorage.setItem('buildsmart_token', `mock_token_${Date.now()}`);
      return { user };
    }
  },

  async signIn(email: string, password: string) {
    if (isSupabaseConfigured()) {
      const { data, error } = await supabase.auth.signInWithPassword({
        email: email.trim(),
        password
      });
      if (error) throw error;
      return data;
    } else {
      const stored = localStorage.getItem('buildsmart_current_user');
      let user: User;
      if (stored) {
        user = JSON.parse(stored);
      } else {
        user = {
          id: `usr_${Date.now()}`,
          email: email.toLowerCase().trim(),
          full_name: email.split('@')[0],
          role: 'builder',
          is_active: true,
          created_at: new Date().toISOString()
        };
      }
      localStorage.setItem('buildsmart_current_user', JSON.stringify(user));
      localStorage.setItem('buildsmart_token', `mock_token_${Date.now()}`);
      return { user };
    }
  },

  async signInWithGoogle() {
    if (isSupabaseConfigured()) {
      const { data, error } = await supabase.auth.signInWithOAuth({
        provider: 'google',
        options: {
          redirectTo: window.location.origin
        }
      });
      if (error) throw error;
      return data;
    } else {
      // Simulate Google OAuth
      const googleUser: User = {
        id: `google_${Date.now()}`,
        email: 'builder.developer@gmail.com',
        full_name: 'Rajesh Singhania (Google)',
        avatar_url: 'https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=150&auto=format&fit=crop&q=80',
        role: 'builder',
        is_active: true,
        created_at: new Date().toISOString()
      };
      localStorage.setItem('buildsmart_current_user', JSON.stringify(googleUser));
      localStorage.setItem('buildsmart_token', `google_token_${Date.now()}`);
      window.location.reload();
    }
  },

  async signOut() {
    if (isSupabaseConfigured()) {
      await supabase.auth.signOut();
    }
    localStorage.removeItem('buildsmart_current_user');
    localStorage.removeItem('buildsmart_token');
  },

  getCurrentUser(): User | null {
    try {
      const raw = localStorage.getItem('buildsmart_current_user');
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  }
};
''')

# 3. src/services/organizationService.ts
write("frontend/src/services/organizationService.ts", '''
import { supabase, isSupabaseConfigured } from './supabaseClient';
import { CompanyProfile, TeamMember } from '../types';

export const organizationService = {
  async getProfile(): Promise<CompanyProfile | null> {
    const stored = localStorage.getItem('buildsmart_company');
    return stored ? JSON.parse(stored) : null;
  },

  async saveProfile(profile: CompanyProfile): Promise<CompanyProfile> {
    localStorage.setItem('buildsmart_company', JSON.stringify(profile));
    if (isSupabaseConfigured()) {
      await supabase.from('organizations').upsert({
        name: profile.name,
        company_type: profile.company_type,
        owner_name: profile.owner_name,
        phone: profile.phone,
        email: profile.email,
        office_address: profile.office_address,
        city: profile.city,
        state: profile.state,
        gstin: profile.gstin,
        website: profile.website,
        budget_categories: profile.budget_categories || []
      });
    }
    return profile;
  },

  async getTeamMembers(): Promise<TeamMember[]> {
    const stored = localStorage.getItem('buildsmart_team');
    return stored ? JSON.parse(stored) : [];
  },

  async inviteMember(member: Omit<TeamMember, 'id' | 'invited_at' | 'status'>): Promise<TeamMember> {
    const newMember: TeamMember = {
      ...member,
      id: `member_${Date.now()}`,
      status: 'invited',
      invited_at: new Date().toISOString()
    };
    const current = await this.getTeamMembers();
    const updated = [...current, newMember];
    localStorage.setItem('buildsmart_team', JSON.stringify(updated));
    return newMember;
  }
};
''')

# 4. src/services/projectService.ts
write("frontend/src/services/projectService.ts", '''
import { Project } from '../types';

export const projectService = {
  getAll(): Project[] {
    const raw = localStorage.getItem('buildsmart_projects');
    return raw ? JSON.parse(raw) : [];
  },
  saveAll(projects: Project[]) {
    localStorage.setItem('buildsmart_projects', JSON.stringify(projects));
  }
};
''')

# 5. src/services/inventoryService.ts
write("frontend/src/services/inventoryService.ts", '''
import { Tower, Floor, Unit } from '../types';

export const inventoryService = {
  getTowers(): Tower[] {
    const raw = localStorage.getItem('buildsmart_towers');
    return raw ? JSON.parse(raw) : [];
  },
  getFloors(): Floor[] {
    const raw = localStorage.getItem('buildsmart_floors');
    return raw ? JSON.parse(raw) : [];
  },
  getUnits(): Unit[] {
    const raw = localStorage.getItem('buildsmart_units');
    return raw ? JSON.parse(raw) : [];
  }
};
''')

# 6. src/services/customerService.ts & paymentService.ts
write("frontend/src/services/customerService.ts", '''
import { Customer } from '../types';

export const customerService = {
  getAll(): Customer[] {
    const raw = localStorage.getItem('buildsmart_customers');
    return raw ? JSON.parse(raw) : [];
  }
};
''')

write("frontend/src/services/paymentService.ts", '''
import { PaymentRecord } from '../types';

export const paymentService = {
  getAll(): PaymentRecord[] {
    const raw = localStorage.getItem('buildsmart_payments');
    return raw ? JSON.parse(raw) : [];
  }
};
''')

# 7. src/services/financeService.ts
write("frontend/src/services/financeService.ts", '''
import { Expense } from '../types';

export const financeService = {
  getExpenses(): Expense[] {
    const raw = localStorage.getItem('buildsmart_expenses');
    return raw ? JSON.parse(raw) : [];
  }
};
''')

# 8. Remaining services (worker, material, contractor, vendor, safety, report, document)
write("frontend/src/services/workerService.ts", '''
import { Worker } from '../types';
export const workerService = {
  getAll(): Worker[] {
    const raw = localStorage.getItem('buildsmart_workers');
    return raw ? JSON.parse(raw) : [];
  }
};
''')

write("frontend/src/services/materialService.ts", '''
import { Material } from '../types';
export const materialService = {
  getAll(): Material[] {
    const raw = localStorage.getItem('buildsmart_materials');
    return raw ? JSON.parse(raw) : [];
  }
};
''')

write("frontend/src/services/contractorService.ts", '''
import { Contractor } from '../types';
export const contractorService = {
  getAll(): Contractor[] {
    const raw = localStorage.getItem('buildsmart_contractors');
    return raw ? JSON.parse(raw) : [];
  }
};
''')

write("frontend/src/services/vendorService.ts", '''
import { Vendor } from '../types';
export const vendorService = {
  getAll(): Vendor[] {
    const raw = localStorage.getItem('buildsmart_vendors');
    return raw ? JSON.parse(raw) : [];
  }
};
''')

write("frontend/src/services/safetyService.ts", '''
import { Incident, Camera } from '../types';
export const safetyService = {
  getIncidents(): Incident[] {
    const raw = localStorage.getItem('buildsmart_incidents');
    return raw ? JSON.parse(raw) : [];
  },
  getCameras(): Camera[] {
    const raw = localStorage.getItem('buildsmart_cameras');
    return raw ? JSON.parse(raw) : [];
  }
};
''')

write("frontend/src/services/reportService.ts", '''
import { DailyReport } from '../types';
export const reportService = {
  getAll(): DailyReport[] {
    const raw = localStorage.getItem('buildsmart_daily_reports');
    return raw ? JSON.parse(raw) : [];
  }
};
''')

write("frontend/src/services/documentService.ts", '''
import { DocumentItem } from '../types';
export const documentService = {
  getAll(): DocumentItem[] {
    const raw = localStorage.getItem('buildsmart_documents');
    return raw ? JSON.parse(raw) : [];
  }
};
''')

print("Step 2: Created all 14 modular services in src/services/")
