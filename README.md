# BuildSmart AI – Production-Ready Construction Management & Real-Estate SaaS

**BuildSmart AI** is a complete, persistent, multi-tenant SaaS application built for Indian real estate builders, general contractors, project heads, site engineers, and property developers.

It bridges what the builder **PLANS** with what is **ACTUALLY HAPPENING** on the construction site.

---

## 🏗️ Production Architecture

```text
                                  [ User / Client Browser ]
                                              │
                                   [ React 18 + TypeScript ]
                                              │
                  ┌───────────────────────────┴───────────────────────────┐
                  ▼                                                       ▼
       [ Supabase Auth (JWT) ]                                   [ Modular API Services ]
   (Email / Password & Google OAuth)                         (14 Domain-Specific Services)
                  │                                                       │
                  ▼                                                       ▼
  [ Row Level Security (RLS) ]                                  [ Supabase PostgreSQL ]
  (Multi-Tenant `org_id` Isolation)                        (20+ Normalized Relational Tables)
                  │                                                       │
                  └───────────────────────────┬───────────────────────────┘
                                              ▼
                                   [ Supabase Storage ]
                            (CAD Plans, Permits, Site Photos)
```

---

## 🚀 Key Modules & Capabilities

1. **Production Authentication & Multi-Tenancy**:
   - Clean landing page with **Sign Up**, **Sign In**, and **Continue with Google** (OAuth 2.0).
   - Multi-tenant organization isolation (`organizations` table with `owner_id` and Row Level Security).
   - Session persistence across page refreshes and re-logins.

2. **Builder Onboarding & 9-Step Project Wizard**:
   - **Step 1 — Company Profile Setup**: Captures Builder Name, Legal Entity (Pvt Ltd, LLP), Owner Name, GSTIN, Phone, Email, Office Address, City, State, and Website.
   - **Step 2 & 3 — 9-Step Project Wizard**: Guides builders through Project Info, Towers, Floors, Flat Inventory Matrix, Team Members, Contractors, Vendors, Budget Allocation, and Milestones.

3. **Tower & Flat Unit Inventory Matrix**:
   - Configure multiple towers and wings with custom floor counts.
   - **Bulk Flat Generator**: Automatically generates units (e.g. *Tower A*, *20 Floors*, *4 flats/floor* -> 80 flats like `A-101`, `A-102`...) with BHK presets, carpet area, base price, and other charges.
   - Visual status tracking (`Available`, `Hold`, `Booked`, `Sold`, `Cancelled`).

4. **Sales, CRM & Payment Collections Ledger**:
   - Books customer agreements linked to inventory units with PAN details and booking tokens.
   - Records installment payments (**Bank Transfer**, **UPI**, **Cheque**, **Cash**) with transaction UTR references.
   - Automatically computes: $\text{Outstanding Balance} = \text{Agreement Value} - \text{Total Collected}$.

5. **Flexible Budget & Custom Fields**:
   - Completely customizable budget categories (*Land, Civil Construction, Labour, Materials, Contractors, Equipment, Marketing, Legal, Contingency*).
   - Custom fields on Projects, Units, and Customers (e.g. *Vaastu Score*, *Balcony View*, *Aadhaar Number*).

6. **Team Member Invitation & Role-Based Access Control (RBAC)**:
   - 6 granular roles: **Builder / Owner**, **Project Manager**, **Site Engineer**, **Contractor**, **Worker**, and **System Admin**.
   - Email-based team invitations with project-specific permissions.

7. **Site Surveillance & AI PPE Monitoring**:
   - Connect webcams, uploaded videos, or CCTV streams.
   - Interactive polygon hazard zone editor with point-in-polygon raycasting.
   - Automated safety incident generator.

---

## 🛠️ The 14 Modular API Services (`src/services/`)

The application architecture isolates UI components from backend implementation details:

| Service | File Path | Purpose |
| :--- | :--- | :--- |
| `authService` | `src/services/authService.ts` | Email sign up/in, Google OAuth, session token refresh |
| `organizationService`| `src/services/organizationService.ts` | Company profile and team member invites |
| `projectService` | `src/services/projectService.ts` | Project baseline CRUD and custom fields |
| `inventoryService` | `src/services/inventoryService.ts` | Towers, floors, bulk flat generator, status updates |
| `customerService` | `src/services/customerService.ts` | Customer CRM and flat booking agreements |
| `paymentService` | `src/services/paymentService.ts` | Payment collections (UPI/Bank/Cheque) & ledger |
| `financeService` | `src/services/financeService.ts` | Budget categories, expense tracking, and GST |
| `workerService` | `src/services/workerService.ts` | Workforce roster and live site presence toggle |
| `materialService` | `src/services/materialService.ts` | Raw materials, consumption, purchase logs, low stock |
| `contractorService`| `src/services/contractorService.ts` | Trade contractor agreements and performance |
| `vendorService` | `src/services/vendorService.ts` | Supplier accounts and purchase orders |
| `safetyService` | `src/services/safetyService.ts` | Safety incidents and camera monitoring feeds |
| `reportService` | `src/services/reportService.ts` | Daily site engineering reports and weather logs |
| `documentService` | `src/services/documentService.ts` | Blueprints, RERA permits, and CAD drawing uploads |

---

## 📦 Database Setup (Supabase PostgreSQL)

1. Create a free project at [supabase.com](https://supabase.com/).
2. Open the **SQL Editor** in your Supabase dashboard.
3. Copy and run the entire contents of [`supabase_schema.sql`](./supabase_schema.sql).
4. Go to **Project Settings → API** and copy your **Project URL** and **Anon Public Key**.
5. Create `frontend/.env.local`:
   ```bash
   VITE_SUPABASE_URL=https://your-project-ref.supabase.co
   VITE_SUPABASE_ANON_KEY=your-anon-public-key
   ```

---

## 🌐 Google OAuth Configuration

1. In Supabase Dashboard, go to **Authentication → Providers → Google**.
2. Create OAuth 2.0 Client Credentials in Google Cloud Console with authorized redirect URI:
   `https://your-project-ref.supabase.co/auth/v1/callback`
3. Enter the Client ID and Secret in Supabase and toggle **Enable Google provider**.

---

## 🚀 Free Production Deployment (Vercel + Supabase)

### 1. Deploy Frontend on Vercel (100% Free)
1. Push your code to GitHub.
2. Go to [vercel.com](https://vercel.com/) and click **Add New Project**.
3. Select your repository and configure:
   - **Root Directory**: `frontend`
   - **Framework Preset**: `Vite`
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
4. Add Environment Variables:
   - `VITE_SUPABASE_URL` = `https://your-project-ref.supabase.co`
   - `VITE_SUPABASE_ANON_KEY` = `your-anon-public-key`
5. Click **Deploy**.

---

## 📋 Comprehensive Technical Answers (Section 29)

### 1. Where is the frontend code?
Inside `/frontend/src/`:
- `src/pages/`: All page views (`AuthLandingPage`, `Dashboard`, `TowersPage`, `UnitInventoryPage`, `SalesCustomersPage`, `Tasks`, `Materials`, `Workforce`, `Finance`, `DailyReports`, `CameraHub`, `SafetyDashboard`, `AIInsightsPage`, `ReportsExport`, `TeamManagementPage`, `CompanyProfileSettingsPage`).
- `src/components/`: Reusable layout, onboarding modals (`CompanySetupModal`, `CreateFirstProjectModal`, `ProjectWizardModal`), AI tools, and search.
- `src/context/`: `BuilderDataContext.tsx` (state store with multi-tenant persistence).
- `src/services/`: 14 modular TypeScript API service clients.

### 2. Where is the backend code?
- **Supabase Cloud Backend**: PostgreSQL database, Supabase Auth, Row Level Security, and Storage.
- **FastAPI Python Backend**: Inside `/backend/` (`backend/main.py`, `backend/app/api/`, `backend/app/services/ai_vision.py` for computer vision raycasting and PPE inference).

### 3. Where is the database?
- In production: Managed **PostgreSQL** on Supabase.
- In local development: SQLite database located at `backend/buildsmart.db` combined with browser localStorage cache.

### 4. Where is authentication handled?
- Supabase Auth handles email/password and Google OAuth 2.0 with JWT tokens.
- Frontend interface is in `frontend/src/services/authService.ts` and `frontend/src/pages/AuthLandingPage.tsx`.

### 5. Where is user data stored?
- User profiles are stored in the `profiles` table and organization memberships in `organization_members`.
- All business records (projects, units, sales, expenses) are tagged with `organization_id`.

### 6. Where are uploaded images/files stored?
- In production: In the Supabase Storage bucket **`buildsmart-files`**.
- In local development: Inside the `backend/uploads/` directory.

### 7. Which APIs are being used?
- **Supabase Auth API**: User authentication and OAuth.
- **Supabase PostgREST API**: PostgreSQL database operations.
- **Supabase Storage API**: File and blueprint uploads.
- **BuildSmart AI FastAPI**: Custom AI computer-vision inference endpoints (`/api/ai-monitoring/process-stream`).
- *No paid third-party APIs are required for core operations.*

### 8. Which environment variables are required?
- `VITE_SUPABASE_URL`: Your Supabase Project URL.
- `VITE_SUPABASE_ANON_KEY`: Your Supabase Public Anon Key.
- `VITE_API_URL` (Optional): Custom backend API URL (defaults to `http://localhost:8000/api`).

### 9. How does data flow through the application?
```text
User Interaction (e.g. Add Flat, Book Customer)
       │
       ▼
React Component (e.g. UnitInventoryPage.tsx)
       │
       ▼
BuilderDataContext / Service Layer (e.g. inventoryService.ts)
       │
       ▼
Supabase Client (with JWT Auth Token)
       │
       ▼
PostgreSQL Database (Evaluates Row Level Security on organization_id)
       │
       ▼
Persisted in Database -> Re-renders Dynamic Dashboard in Real Time
```

### 10. How do I download the complete project?
The entire project is self-contained in `/Users/deep/.gemini/antigravity/scratch/buildsmart-ai`. You can zip or copy this directory directly.

### 11. How do I open it in VS Code?
```bash
cd /Users/deep/.gemini/antigravity/scratch/buildsmart-ai
code .
```

### 12. How do I run it locally?
```bash
# Terminal 1: Frontend
cd frontend
npm install
npm run dev
# Open http://localhost:3000

# Terminal 2: Backend (Optional for AI stream inference)
source venv/bin/activate
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

### 13. How do I connect Supabase?
1. Execute `supabase_schema.sql` in Supabase SQL Editor.
2. Put `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` in `frontend/.env.local`.

### 14. How do I configure Google Authentication?
1. Enable Google provider in Supabase Authentication settings.
2. Add Google OAuth Client ID & Secret from Google Cloud Console.

### 15. How do I deploy it for free?
- **Database + Auth + Storage**: Supabase Free Tier (500MB DB, 1GB Storage, 50,000 monthly active users).
- **Frontend**: Vercel Free Tier (unlimited deployments, global CDN).

### 16. How do I update the website after deployment?
Push your changes to your GitHub `main` branch. Vercel will automatically rebuild and deploy your updates within seconds.
