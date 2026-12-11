# PROJECT_CONTEXT: SafeSite 360

For whoever works on this next. Updated 2026-12-11. Variable **names only**, never values.
Detail lives in the files listed in [README.md](README.md); this one holds architecture, decisions and status.

## State

One version, on `main`: the complete platform with Firebase sign-in, released on 11 December 2026 to Vercel (web) and Render (API). Both deploy on every push to `main`.

## Architecture

```
Browser (React, Vercel) --Bearer token--> FastAPI (Render, one process) --> PostgreSQL (Supabase pooler)
                                              |-- ONNX Runtime (detection)    |-- private bucket (evidence, uploads, documents)
                                              |-- camera gateway threads <--- RTSP / HTTP cameras
```

- **Organisation** is the outer wall. Every project and record belongs to one. A person can belong to several, with a different role in each.
- **Roles are sets of permissions** (`core/roles.py`). Code checks permissions, never role names, so roles that an organisation makes itself work everywhere.
  Some roles act in all projects, the others only where the person is assigned. `core/permissions.py` answers every "may they?" question.
- **Business records** (tasks, invoices, stock, people on site and so on, 24 types) share one engine: `services/records.py` describes each type
  (fields, permissions, search, who sees which rows) and `api/business.py` serves them. Steps such as approve, pay or deliver have their own checked functions there.
- **Safety data** (cameras, violations, inspections, uploads) has its own tables and routes, under the same permissions.
- The frontend mirrors this: `records/kinds.tsx` describes each type once, and list, form and detail views are built from it.

## Decisions worth knowing

- **Money is recorded, never moved.** A payment is a note that money changed hands. Received and paid come only from payment records; costs only from approved expenses.
- **Figures are computed on request** from the records. No totals are stored, so they cannot drift.
- **Stock is the sum of movements** and can never go below zero. Corrections are new movements; nothing is overwritten.
- **Work can only be given to people who can open it.** The server refuses to make someone responsible whose role cannot see the record.
- **Invitations** are single-use, expire, are stored hashed and tied to one address. Nobody joins because of their email domain.
- **The last owner** cannot be removed, suspended or demoted, and nobody can hand out a sensitive permission they lack.
- **Schema changes** are additive only: new tables by `create_all`, new columns by `core/migrate.py` at start. Nothing is dropped.
- **Earlier records** of a user (the old `/api/workspace`) are not deleted. The owner can bring them into the organisation once, from the dashboard.
- **Detection runs on ONNX Runtime, not PyTorch:** about 340 MB peak memory with both networks; the server has 512 MB.
- **One section, Safety Monitoring**, holds live cameras, photo analysis and video analysis. All three use `analyse()` in `services/vision/monitor.py`: the detector, then a second look at each person (`checker.py`), then present, missing or uncertain (`ppe.py`).
- **A frame never raises a violation alone** from video or a camera: people are tracked and an item must be missing in several judged frames. Photos are judged once and say so.
- **AI findings start as "Needs review".** False positives are excluded from every figure.
- **Days follow the user's time zone** (`X-Time-Zone` header, `core/clock.py`). Stored times are UTC.
- **File links are signed and expire** and are masked in the access log. **Camera addresses** are encrypted.
- **One process only:** jobs, camera threads, webcam sessions and the per-address rate limit are in memory.
- **Database round trips are expensive** live (Render in Ohio, about 0.2 s each): list routes use 3 to 9 queries whatever the number of rows. A test guards some of them.
- **Route order matters** in `business.py`: the general `/{action}` route comes after the specific ones.

## Where things are

| Path | Content |
|---|---|
| `frontend/src/screens/` | One file per area. `blocks.tsx` holds the dashboard blocks, `Dashboard.tsx` which role sees which |
| `frontend/src/records/` | Business record types, list, form, detail drawer, steps |
| `frontend/src/ui/`, `index.css` | Components, charts, icons; design tokens at the top of `index.css` |
| `frontend/src/app/` | Shell, navigation, search, organisation switcher, sign-in and sign-up |
| `backend/app/api/`, `services/`, `core/`, `models/` | Routes, logic, permissions and settings, tables |
| `backend/app/models/weights/` | `ppe.onnx` (detector), `checker.onnx` (second look at each person), `ppe.json` (limits and weights). `best.pt` is the original checkpoint, kept for training |
| `ml/` | Data preparation, training, calibration, evaluation, reports |
| `backend/tests/` | `venv/bin/python -m pytest` |
| `scripts/sample_data.py` | Fills the local database with an invented company, one account per role |
| Root `build_*.py`, `create_*.py`, `fix_*.py`, `update_*.py` and similar | One-off generators from the first version. **Do not run them: they overwrite source files.** Safe to delete |
| `backend/app/api/ai_monitoring_backup.py`, `supabase_schema.sql`, `BuildSmart_AI_Master_Document.pdf` | Older design, not used |

## Status, 10 December 2026

Test results are in [TESTING_REPORT.md](TESTING_REPORT.md), model results in [AI_MODEL_DOCUMENTATION.md](AI_MODEL_DOCUMENTATION.md).

**Built and tested locally:** accounts, sign-up, invitations, organisations, 15 roles plus own roles, dashboards per role, projects, tasks with
dependencies and timeline, calendar, site diary, materials and purchasing, finance, sales, customers, contractors, workforce and attendance, audits,
inspections, violations, documents, reports and exports, photo and video analysis, live webcam monitoring (with a simulated stream), search, activity log.

**Built, not proven in the real world:** email delivery (Resend is built and tested against a stand-in; needs a key, and a verified domain to reach anyone but the owner: `EMAIL_SETUP.md`), RTSP cameras on a device, physical webcams and phones, permanent file storage on Supabase (needs its key).

**Partial:** gloves and eye protection raise many false alarms; boots raise no alerts; very dark frames are refused; continuous CCTV needs an always-on server with more CPU than Render's free plan.

**Not started:** ONVIF discovery, SMS or WhatsApp alerts, harness, fall, fire or vehicle detection, payment providers, bank or accounting links.

## Before this version goes live

1. Commit, push the branch, check the Vercel preview, merge. Tables and columns are added at the first start; back up the database before that.
2. Set in Render: `EMAIL_PROVIDER=resend`, `RESEND_API_KEY`, `EMAIL_FROM_ADDRESS`, `SUPABASE_SERVICE_ROLE_KEY`, `STORAGE_PROVIDER`, and best also `CAMERA_CREDENTIALS_KEY`. Without email nobody new can sign up or be invited.
3. Sign up with a real address and confirm that the code arrives.
4. Open the app with a real webcam and one real CCTV camera.
5. Consider moving the API next to the database (both in Singapore): the largest speed gain available.
