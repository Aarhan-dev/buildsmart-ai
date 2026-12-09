# PROJECT_CONTEXT — SafeSite 360 / BuildSmart AI

> Long-term handover document. Last updated: 2026-12-09.
> Contains environment variable **names only**, never values.

## 1. Overview

BuildSmart AI (browser tab title: "SafeSite 360") is a construction-management and real-estate SaaS for Indian builders and contractors:
company onboarding, projects, towers/floors/flat inventory, sales/CRM and payment ledger, tasks and milestones,
materials, workforce, contractors/vendors, finance, documents, daily site reports, AI PPE/safety camera monitoring,
audit log, and an AI assistant.

- **Directory:** `/Users/deep/.gemini/antigravity/scratch/buildsmart-ai`
- **Repo:** `github.com/Aarhan-dev/buildsmart-ai` (branch `main`)
- The README describes an older pure-Supabase design (RLS, `organizations` table). **The running app does not work that way**. See section 3.

## 2. Technology stack (verified from code)

| Layer | Tech |
|---|---|
| Frontend | React 19, TypeScript 6, Vite 8, Tailwind 4, axios, recharts, lucide-react. Single page, tab-state navigation (no router). |
| Backend | FastAPI, SQLAlchemy 2 (sync), PyJWT (HS256), bcrypt, Uvicorn. Python 3.12. |
| AI | Ultralytics YOLO (`backend/app/models/weights/best.pt`, fallback `yolo11n.pt`), loaded lazily on first AI call. |
| Database | PostgreSQL via Supabase **session pooler** (`*.pooler.supabase.com:5432`); SQLite fallback for local dev. **Not MongoDB.** |
| Storage | Supabase Storage (documents) via service-role key on the backend; local `backend/uploads/` for snapshots. |
| Email | `backend/app/services/email_service.py`: Brevo / Resend (HTTPS), SMTP, or dev-only console. |
| Hosting | Frontend: Vercel (per README). Backend: Render, `https://buildsmart-ai-miu0.onrender.com` (hardcoded fallback in `frontend/src/services/api.ts`). |

## 3. Architecture

```
Browser (React SPA) ──axios (Bearer JWT)──> FastAPI on Render ──SQLAlchemy──> Supabase Postgres (pooler)
                                                    └──> Supabase Storage (documents)
```

- **Data model in practice:** nearly all UI state lives in `frontend/src/context/BuilderDataContext.tsx` and is persisted as
  **one JSON blob per user** in table `user_workspaces` (`GET/PUT /api/workspace`, debounced 700 ms after every change).
  The relational tables (`projects`, `tasks`, `materials` and others in `backend/app/models/models.py`) and their CRUD routes exist,
  but the main UI mostly does not use them. The dashboard metrics are computed client-side (`dashboardMetrics.ts`).
- **Local cache:** after a successful sync, the workspace is also written to `localStorage` under `buildsmart_<userId>_<key>`.
  The next visit renders from it immediately while the cloud copy refreshes. It is cleared on logout and on session expiry.
- Schema management: `Base.metadata.create_all` only, via `ensure_schema()` (startup plus lazy retry). **No migrations (Alembic)**.
  New *tables* appear automatically. New *columns* on existing tables need manual SQL.

## 4. Authentication and email OTP workflow

1. Sign up: `POST /api/auth/send-signup-otp {email, full_name}`. The backend checks that the email is not already verified,
   enforces a 60 s cooldown, 5 sends per hour per email and 20 per hour per IP, generates a 6-digit code with `secrets`,
   **emails it**, and stores only an HMAC-SHA256 (keyed by `SECRET_KEY`, bound to the email) in `email_verifications`.
   The response never contains the code.
2. `POST /api/auth/verify-signup-otp {email, otp, password, full_name}` checks expiry (10 min) and attempts (5 per code; a wrong
   code shows the remaining attempts, and the code is invalidated at zero). It compares in constant time and locks the row
   (`SELECT … FOR UPDATE` on Postgres). On success it consumes the code in the same transaction that creates the user
   (`is_verified=true`, role forced to `builder`) and returns a JWT.
3. `POST /api/auth/resend-signup-otp` is the same as step 1. A new code always invalidates the previous one.
4. `POST /api/auth/login` returns a JWT (7-day expiry) and refuses unverified users (403). The UI then auto-sends a fresh code.
5. `GET /api/auth/me` returns the current user. `get_current_user` rejects inactive and unverified users.
6. `POST /api/auth/register` is **retired (410)**. It created verified accounts without email proof and allowed `role=admin`.
7. Frontend: the token is in `localStorage.buildsmart_token`. Any 401 on a non-auth call clears the session, shows
   "Your session has expired", and returns to sign-in (`SESSION_EXPIRED_EVENT` in `api.ts`).
8. Forgot/reset password: **not implemented** (forgot returns a generic message; reset returns 501).

## 5. API endpoints (prefix `/api`)

- Health: `GET /health` (no DB, use as the Render health check), `GET /health/ready` (DB check), `GET /`
- auth: `send-signup-otp`, `resend-signup-otp`, `verify-signup-otp`, `login`, `me`, `forgot-password`, `reset-password`, `register` (410)
- workspace: `GET`/`PUT /workspace`
- projects: CRUD on `/projects`, `/projects/{id}/summary`
- tasks: CRUD on `/tasks`, `/tasks/milestones`
- materials: CRUD on `/materials`, `/materials/transactions`
- workers: CRUD on `/workers`, `/{id}/toggle-presence`, `/workers/attendance`
- stakeholders: `/stakeholders/contractors`, `/stakeholders/vendors`
- finance: `/finance/expenses`, `/finance/summary`
- site-data: document upload/list/delete, daily reports (`documents_reports.py`)
- ai-monitoring: cameras, zones, `process-stream/{camera_id}`, `analyze-image/{camera_id}`, incidents, safety-dashboard
- intelligence: insights, assistant, notifications, progress
- dashboard: `/dashboard/stats`, `/dashboard/search`
- audit-logs: list, stats, create

## 6. Environment variables (names only)

**Backend (`backend/.env`, template in `backend/.env.example`):** `APP_ENV`, `DATABASE_URL`, `SECRET_KEY`, `CORS_ORIGINS`,
`SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_STORAGE_BUCKET`, `EMAIL_PROVIDER`, `EMAIL_FROM_ADDRESS`, `EMAIL_FROM_NAME`,
`BREVO_API_KEY`, `RESEND_API_KEY`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_SECURITY`, `SMTP_USERNAME`, `SMTP_PASSWORD`,
optional `OTP_*`, `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_CONNECT_TIMEOUT`.

**Frontend (`frontend/.env.local`, template in `frontend/.env.example`):** `VITE_API_URL` (with or without `/api`; it is normalized),
`VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`.

## 7. Hosting and deployment

- **Render (backend):** start command should be `uvicorn backend.main:app --host 0.0.0.0 --port $PORT` from the repo root,
  installing `requirements.txt` (root and backend copies are identical). Set the health check path to `/health`.
  Set `APP_ENV=production`, `SECRET_KEY`, `DATABASE_URL`, `CORS_ORIGINS`, and the email variables.
  **Render free tier blocks outbound SMTP (25/465/587)**, so use `EMAIL_PROVIDER=brevo` (or resend) there.
- **Vercel (frontend):** root `frontend`, build `npm run build`, output `dist`. Set `VITE_API_URL=https://<render-host>/api`.
- No `render.yaml` or `vercel.json` in the repo; the settings live in the dashboards and are not visible from code.

## 8. Status (as of 2026-12-09)

**Verified working locally (SQLite + console email):** signup with OTP (21-case automated test: cooldown, wrong code, attempt
lockout, reuse, cross-email, resend invalidation, hashed storage, role forcing), login, `/me`, workspace save/load, gzip,
session-expiry handling, offline/slow-backend banners, instant reload from cache, mobile OTP layout, production build.

**Blocking for production (external, not code):**
- Both Supabase project hostnames (backend `SUPABASE_URL` and frontend `VITE_SUPABASE_URL`) **do not resolve in DNS**, and the
  pooler rejects `DATABASE_URL` with "tenant/user not found". The Supabase project(s) appear deleted or paused.
  A working Postgres `DATABASE_URL` is required.
- The Render backend accepted TLS but returned nothing within 150 s (twice). This is consistent with crash-looping on the dead
  DB under the old code; Render logs are needed to confirm.
- No email provider is configured yet (no `EMAIL_*` variables exist), so OTP emails cannot be delivered in production.

**Partially complete / tech debt:**
- Relational API routes are largely unused by the UI (workspace-blob architecture). Concurrent edits from two devices: last write wins.
- Edits made while the initial cloud sync is still in flight can be overwritten by the cloud copy (banner warns).
- Password reset is not implemented.
- Dead code: `pages/Login.tsx` and `context/AuthContext.tsx` (contain demo credentials, not rendered),
  `BuilderDataContext.backup.tsx`, `api.ts.save`, about 30 one-off generator scripts in the repo root (`build_*.py`, `create_*.py`, ...).
- Supabase JS client is configured but the anon project is unreachable; the documents flow depends on backend Supabase Storage.
- The JS bundle is 1.14 MB (285 KB gzip) as one chunk. Pages could be code-split with `React.lazy`.
- The per-IP OTP limiter is in-process (per worker). Per-email limits are in the DB.
- Branding mismatch: the tab title says "SafeSite 360", the UI says "BuildSmart AI".
- `SECRET_KEY` has an insecure default outside `APP_ENV=production`.

## 9. Security notes

- No secrets in git history (`.env` files are ignored). The service-role key is backend-only.
- OTPs are hashed, single-use, time-limited, attempt-limited and rate-limited. They are never returned to the browser or written to production logs.
- The `console` email provider is refused when `APP_ENV=production`.
- CORS defaults to `*` (Bearer auth, no cookies). Set `CORS_ORIGINS` to the Vercel origin in production.
- Basic security headers (nosniff, frame, referrer) are set on all responses.
- Account enumeration: `send-signup-otp` returns 409 for existing accounts (kept intentionally for UX).

## 10. Next priorities

1. Restore a working database (new Supabase project or restore), update `DATABASE_URL` on Render and locally, redeploy, confirm `/health/ready`.
2. Configure email delivery (Brevo recommended on Render free) and test a real signup end to end.
3. Set Render health check `/health`, `APP_ENV=production`, `CORS_ORIGINS`. Optionally move off the free tier to remove cold starts.
4. Implement password reset using the same OTP infrastructure.
5. Remove dead code and generator scripts; code-split the frontend; add backend tests to the repo and CI.

## 11. Run locally

```bash
# Backend (from repo root). Uses backend/.env; override DATABASE_URL to use SQLite if Postgres is unavailable.
venv/bin/pip install -r requirements.txt
DATABASE_URL=sqlite:///backend/buildsmart.db EMAIL_PROVIDER=console venv/bin/python -m uvicorn backend.main:app --port 8000 --reload
```
```bash
# Frontend
cd frontend && npm install && npm run dev      # http://localhost:3000
```
```bash
# Production build check
cd frontend && npm run build
```
With `EMAIL_PROVIDER=console` (development only), the OTP email body is printed in the backend log.
