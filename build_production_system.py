import os
from pathlib import Path

def write(filepath, content):
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"Wrote {filepath}")

# 1. supabase_schema.sql
write("supabase_schema.sql", '''-- ============================================================================
-- BuildSmart AI — Complete Multi-Tenant PostgreSQL Schema with Row Level Security (RLS)
-- Optimized for Supabase & Indian Construction & Real Estate Management
-- ============================================================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Organizations / Builder Companies
CREATE TABLE IF NOT EXISTS public.organizations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    logo_url TEXT,
    company_type VARCHAR(100) DEFAULT 'Private Limited',
    owner_name VARCHAR(255) NOT NULL,
    owner_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    phone VARCHAR(50) NOT NULL,
    email VARCHAR(255) NOT NULL,
    office_address TEXT,
    city VARCHAR(100),
    state VARCHAR(100),
    gstin VARCHAR(50),
    website TEXT,
    budget_categories JSONB DEFAULT '["Land", "Civil Construction", "Labour", "Materials", "Contractors", "Equipment & Machinery", "Transportation", "Marketing & Sales", "Legal & Approvals", "Administrative", "Contingency"]'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 2. User Profiles
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    phone VARCHAR(50),
    avatar_url TEXT,
    current_organization_id UUID REFERENCES public.organizations(id) ON DELETE SET NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 3. Organization Members & RBAC Roles
CREATE TABLE IF NOT EXISTS public.organization_members (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    user_id UUID REFERENCES public.profiles(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL,
    phone VARCHAR(50),
    role VARCHAR(50) NOT NULL CHECK (role IN ('builder', 'pm', 'site_engineer', 'contractor', 'worker', 'admin')),
    status VARCHAR(50) DEFAULT 'active' CHECK (status IN ('active', 'invited', 'suspended')),
    assigned_project_ids JSONB DEFAULT '[]'::jsonb,
    invited_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()),
    joined_at TIMESTAMP WITH TIME ZONE,
    UNIQUE (organization_id, email)
);

-- 4. Projects
CREATE TABLE IF NOT EXISTS public.projects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    project_code VARCHAR(50) NOT NULL,
    name VARCHAR(255) NOT NULL,
    project_type VARCHAR(100) DEFAULT 'Residential',
    location VARCHAR(255) NOT NULL,
    address TEXT,
    city VARCHAR(100),
    state VARCHAR(100),
    rera_number VARCHAR(100),
    start_date DATE,
    expected_end_date DATE,
    budget NUMERIC(15, 2) DEFAULT 0.00,
    spent NUMERIC(15, 2) DEFAULT 0.00,
    project_manager VARCHAR(255),
    description TEXT,
    cover_image TEXT,
    custom_fields JSONB DEFAULT '{}'::jsonb,
    setup_completed_steps INT DEFAULT 1,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 5. Towers / Buildings
CREATE TABLE IF NOT EXISTS public.towers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    floors_count INT DEFAULT 1,
    units_count INT DEFAULT 1,
    tower_type VARCHAR(100) DEFAULT 'Residential',
    current_progress INT DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 6. Floors
CREATE TABLE IF NOT EXISTS public.floors (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    tower_id UUID NOT NULL REFERENCES public.towers(id) ON DELETE CASCADE,
    floor_number INT NOT NULL,
    floor_name VARCHAR(100),
    floor_type VARCHAR(50) DEFAULT 'Residential',
    units_count INT DEFAULT 4,
    construction_progress INT DEFAULT 0
);

-- 7. Flats / Units Inventory
CREATE TABLE IF NOT EXISTS public.units (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    tower_id UUID NOT NULL REFERENCES public.towers(id) ON DELETE CASCADE,
    floor_id UUID REFERENCES public.floors(id) ON DELETE SET NULL,
    flat_no VARCHAR(50) NOT NULL,
    floor_number INT NOT NULL,
    bhk VARCHAR(50) DEFAULT '2 BHK',
    carpet_area NUMERIC(10, 2) DEFAULT 0.00,
    built_up_area NUMERIC(10, 2) DEFAULT 0.00,
    super_built_up_area NUMERIC(10, 2) DEFAULT 0.00,
    facing VARCHAR(50) DEFAULT 'East',
    parking VARCHAR(100) DEFAULT '1 Covered',
    base_price NUMERIC(15, 2) DEFAULT 0.00,
    other_charges NUMERIC(15, 2) DEFAULT 0.00,
    total_price NUMERIC(15, 2) DEFAULT 0.00,
    status VARCHAR(50) DEFAULT 'available' CHECK (status IN ('available', 'hold', 'booked', 'sold', 'cancelled')),
    customer_id UUID,
    custom_fields JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 8. Customers & Bookings CRM
CREATE TABLE IF NOT EXISTS public.customers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    tower_id UUID REFERENCES public.towers(id) ON DELETE SET NULL,
    unit_id UUID REFERENCES public.units(id) ON DELETE SET NULL,
    name VARCHAR(255) NOT NULL,
    phone VARCHAR(50) NOT NULL,
    email VARCHAR(255),
    address TEXT,
    pan VARCHAR(50),
    agreement_value NUMERIC(15, 2) DEFAULT 0.00,
    booking_date DATE DEFAULT CURRENT_DATE,
    booking_amount NUMERIC(15, 2) DEFAULT 0.00,
    payment_plan VARCHAR(100) DEFAULT 'Construction Linked Plan (CLP)',
    custom_fields JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 9. Payment Records & Collections
CREATE TABLE IF NOT EXISTS public.payments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    customer_id UUID NOT NULL REFERENCES public.customers(id) ON DELETE CASCADE,
    unit_id UUID REFERENCES public.units(id) ON DELETE SET NULL,
    amount NUMERIC(15, 2) NOT NULL,
    date DATE DEFAULT CURRENT_DATE,
    payment_method VARCHAR(50) DEFAULT 'Bank Transfer',
    transaction_ref VARCHAR(100),
    receipt_no VARCHAR(100),
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 10. Construction Tasks & Milestones
CREATE TABLE IF NOT EXISTS public.tasks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    tower_id UUID REFERENCES public.towers(id) ON DELETE SET NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    assigned_person VARCHAR(255),
    contractor_id UUID,
    start_date DATE,
    deadline DATE,
    priority VARCHAR(50) DEFAULT 'medium',
    status VARCHAR(50) DEFAULT 'in_progress',
    progress_pct INT DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

CREATE TABLE IF NOT EXISTS public.milestones (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    target_date DATE,
    progress_pct INT DEFAULT 0,
    status VARCHAR(50) DEFAULT 'pending',
    order_index INT DEFAULT 1
);

-- 11. Materials & Inventory
CREATE TABLE IF NOT EXISTS public.materials (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(100) DEFAULT 'Cement',
    unit VARCHAR(50) DEFAULT 'Bags',
    current_stock NUMERIC(12, 2) DEFAULT 0.00,
    min_stock_level NUMERIC(12, 2) DEFAULT 100.00,
    purchase_rate NUMERIC(12, 2) DEFAULT 0.00,
    storage_location VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

CREATE TABLE IF NOT EXISTS public.inventory_transactions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    material_id UUID NOT NULL REFERENCES public.materials(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    type VARCHAR(50) NOT NULL CHECK (type IN ('purchase', 'consumption', 'adjustment')),
    quantity NUMERIC(12, 2) NOT NULL,
    rate NUMERIC(12, 2) DEFAULT 0.00,
    date DATE DEFAULT CURRENT_DATE,
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 12. Workforce & Site Attendance
CREATE TABLE IF NOT EXISTS public.workers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    worker_code VARCHAR(50) NOT NULL,
    name VARCHAR(255) NOT NULL,
    role VARCHAR(100) DEFAULT 'Mason',
    phone VARCHAR(50),
    joining_date DATE DEFAULT CURRENT_DATE,
    status VARCHAR(50) DEFAULT 'active',
    is_currently_on_site BOOLEAN DEFAULT true,
    safety_violations_count INT DEFAULT 0
);

-- 13. Contractors & Vendors
CREATE TABLE IF NOT EXISTS public.contractors (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    assigned_project_id UUID REFERENCES public.projects(id) ON DELETE SET NULL,
    name VARCHAR(255) NOT NULL,
    company VARCHAR(255) NOT NULL,
    phone VARCHAR(50),
    email VARCHAR(255),
    gstin VARCHAR(50),
    category VARCHAR(100) DEFAULT 'Civil & RCC Structural',
    contract_value NUMERIC(15, 2) DEFAULT 0.00,
    amount_paid NUMERIC(15, 2) DEFAULT 0.00
);

CREATE TABLE IF NOT EXISTS public.vendors (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    company VARCHAR(255) NOT NULL,
    phone VARCHAR(50),
    email VARCHAR(255),
    gstin VARCHAR(50),
    category VARCHAR(100) DEFAULT 'Ready-Mix Concrete & Cement'
);

-- 14. Expenses & Finance
CREATE TABLE IF NOT EXISTS public.expenses (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    amount NUMERIC(15, 2) NOT NULL,
    category VARCHAR(100) NOT NULL,
    date DATE DEFAULT CURRENT_DATE,
    description TEXT NOT NULL,
    payment_status VARCHAR(50) DEFAULT 'paid',
    invoice_ref VARCHAR(100),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 15. Daily Site Reports & Documents
CREATE TABLE IF NOT EXISTS public.daily_reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    date DATE DEFAULT CURRENT_DATE,
    weather VARCHAR(100),
    workers_count INT DEFAULT 0,
    work_completed TEXT NOT NULL,
    materials_used TEXT,
    equipment_used TEXT,
    problems TEXT,
    safety_incidents TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

CREATE TABLE IF NOT EXISTS public.documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    category VARCHAR(50) DEFAULT 'plans',
    file_url TEXT NOT NULL,
    file_type VARCHAR(50) DEFAULT 'PDF',
    file_size VARCHAR(50) DEFAULT '2.4 MB',
    uploaded_by VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 16. Site Cameras & Safety Incidents
CREATE TABLE IF NOT EXISTS public.cameras (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    camera_code VARCHAR(50) NOT NULL,
    name VARCHAR(255) NOT NULL,
    location VARCHAR(255),
    camera_type VARCHAR(50) DEFAULT 'Webcam',
    stream_url TEXT,
    status VARCHAR(50) DEFAULT 'online',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

CREATE TABLE IF NOT EXISTS public.incidents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    incident_code VARCHAR(50) NOT NULL,
    type VARCHAR(100) NOT NULL,
    severity VARCHAR(50) DEFAULT 'high',
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()),
    location VARCHAR(255),
    description TEXT NOT NULL,
    assigned_person VARCHAR(255),
    status VARCHAR(50) DEFAULT 'new',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- ============================================================================
-- Row Level Security (RLS) Policies
-- Ensures complete multi-tenant data isolation across organizations
-- ============================================================================

ALTER TABLE public.organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.organization_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.towers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.floors ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.units ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.customers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.milestones ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.materials ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.inventory_transactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.workers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.contractors ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.vendors ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.expenses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.daily_reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.cameras ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.incidents ENABLE ROW LEVEL SECURITY;

-- Helper function to check organization membership
CREATE OR REPLACE FUNCTION public.is_member_of_org(org_id UUID)
RETURNS BOOLEAN AS $$
BEGIN
    RETURN EXISTS (
        SELECT 1 FROM public.organization_members
        WHERE organization_id = org_id AND user_id = auth.uid()
    ) OR EXISTS (
        SELECT 1 FROM public.organizations
        WHERE id = org_id AND owner_id = auth.uid()
    );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- RLS Policy: Users can view & manage organizations they belong to
CREATE POLICY "Users can access their organizations" ON public.organizations
    FOR ALL USING (owner_id = auth.uid() OR id IN (
        SELECT organization_id FROM public.organization_members WHERE user_id = auth.uid()
    ));

-- RLS Policy: User Profile management
CREATE POLICY "Users can access their own profile" ON public.profiles
    FOR ALL USING (id = auth.uid());

-- Generic Organization Isolation Policy for all entities
CREATE POLICY "Org members can access projects" ON public.projects FOR ALL USING (public.is_member_of_org(organization_id));
CREATE POLICY "Org members can access towers" ON public.towers FOR ALL USING (public.is_member_of_org(organization_id));
CREATE POLICY "Org members can access floors" ON public.floors FOR ALL USING (public.is_member_of_org(organization_id));
CREATE POLICY "Org members can access units" ON public.units FOR ALL USING (public.is_member_of_org(organization_id));
CREATE POLICY "Org members can access customers" ON public.customers FOR ALL USING (public.is_member_of_org(organization_id));
CREATE POLICY "Org members can access payments" ON public.payments FOR ALL USING (public.is_member_of_org(organization_id));
CREATE POLICY "Org members can access tasks" ON public.tasks FOR ALL USING (public.is_member_of_org(organization_id));
CREATE POLICY "Org members can access milestones" ON public.milestones FOR ALL USING (public.is_member_of_org(organization_id));
CREATE POLICY "Org members can access materials" ON public.materials FOR ALL USING (public.is_member_of_org(organization_id));
CREATE POLICY "Org members can access inventory tx" ON public.inventory_transactions FOR ALL USING (public.is_member_of_org(organization_id));
CREATE POLICY "Org members can access workers" ON public.workers FOR ALL USING (public.is_member_of_org(organization_id));
CREATE POLICY "Org members can access contractors" ON public.contractors FOR ALL USING (public.is_member_of_org(organization_id));
CREATE POLICY "Org members can access vendors" ON public.vendors FOR ALL USING (public.is_member_of_org(organization_id));
CREATE POLICY "Org members can access expenses" ON public.expenses FOR ALL USING (public.is_member_of_org(organization_id));
CREATE POLICY "Org members can access daily reports" ON public.daily_reports FOR ALL USING (public.is_member_of_org(organization_id));
CREATE POLICY "Org members can access documents" ON public.documents FOR ALL USING (public.is_member_of_org(organization_id));
CREATE POLICY "Org members can access cameras" ON public.cameras FOR ALL USING (public.is_member_of_org(organization_id));
CREATE POLICY "Org members can access incidents" ON public.incidents FOR ALL USING (public.is_member_of_org(organization_id));

-- ============================================================================
-- Supabase Storage Buckets
-- ============================================================================
INSERT INTO storage.buckets (id, name, public) 
VALUES ('buildsmart-files', 'buildsmart-files', true)
ON CONFLICT (id) DO NOTHING;
''')

# 2. frontend/.env.example
write("frontend/.env.example", '''
# Supabase Configuration
VITE_SUPABASE_URL=https://your-project-ref.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-public-key

# Optional Custom Backend API URL (Default connects to localhost:8000)
VITE_API_URL=http://localhost:8000/api
''')

# 3. frontend/.env.local
write("frontend/.env.local", '''
# BuildSmart AI Local Environment
VITE_SUPABASE_URL=https://demo-buildsmart.supabase.co
VITE_SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.e30.demo-anon-key
VITE_API_URL=http://localhost:8000/api
''')

print("Step 1: Created supabase_schema.sql and environment templates.")
