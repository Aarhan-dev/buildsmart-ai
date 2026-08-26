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
