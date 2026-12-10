# PROJECT_CONTEXT: SafeSite 360

For whoever works on this next. Updated 2026-12-10. Variable **names only**, never values.
Detail lives in the files listed in [README.md](README.md); this one holds architecture, decisions and status.

## Architecture

```
Browser (React, Vercel) --Bearer token--> FastAPI (Render, one process) --> PostgreSQL (Supabase pooler)
                                              |-- ONNX Runtime (detection)    |-- private bucket (evidence, uploads, documents)
                                              |-- camera gateway threads <--- RTSP / HTTP cameras
```

Two kinds of data, stored differently on purpose:

1. **Safety data** (projects, members, cameras, violations, inspections, uploads, notifications, documents, activity) is relational,
   shared by a project's members and checked by role on the server. Tables: `backend/app/models/safety.py`, rules: `backend/app/core/permissions.py`.
2. **Construction records** (tasks, workforce, materials, towers, units, sales, finance) stay in one JSON record per user
   (`/api/workspace`, `BuilderDataContext.tsx`), as in earlier versions. Only the project owner sees them. Two devices editing at once: the last save wins.

`SafetyContext.tsx` links them: an owner's project exists on the server and in their workspace (`client_ref`). Projects made before this version are linked on first sign-in.

## Decisions worth knowing

- **Schema:** `create_all` only adds missing tables, so nothing was changed in existing ones. A new column on an existing table needs manual SQL or Alembic.
- **Detection runs on ONNX Runtime, not PyTorch:** 215 MB peak memory instead of a server that cannot start on 512 MB.
- **A frame never raises a violation alone** from video or a camera: people are tracked and an item must be missing in several judged frames (`vision/monitor.py`). Photos are judged once and say so.
- **AI findings start as "Needs review".** False positives are excluded from every figure.
- **Days follow the user's time zone** (`X-Time-Zone` header, `core/clock.py`). Stored times are UTC.
- **File links are signed and expire** (`services/storage.py`). They are masked in the access log.
- **Camera addresses** are encrypted, and private network addresses refused unless `ALLOW_PRIVATE_CAMERA_HOSTS=true`.
- **One process only:** jobs, camera threads, webcam sessions and the per-address rate limit are in memory.
- Old in-app cameras and incidents from the workspace remain stored but are not shown in the new register: their detections were not verified.

## Where things are

| Path | Content |
|---|---|
| `frontend/src/screens/` | Safety screens |
| `frontend/src/pages/` | Construction records (older pages, restyled through `.records` in `index.css`) |
| `frontend/src/ui/`, `lib/`, `app/` | Components, data and formatting, shell and sign-in |
| `backend/app/api/`, `services/` | Routes, logic |
| `backend/app/models/weights/ppe.onnx`, `ppe.json` | Model in use and its card (thresholds, calibration). `best.pt` is the original checkpoint, kept for training |
| `ml/` | Training, calibration, evaluation, reports |
| `backend/tests/` | `venv/bin/python -m pytest` |
| Root `build_*.py`, `create_*.py`, `fix_*.py`, `update_*.py` | One-off generators from the first version. **Do not run them: they overwrite source files.** Safe to delete |
| `supabase_schema.sql`, `BuildSmart_AI_Master_Document.pdf` | Older design, not used |

## Status, 10 December 2026

Live test results are in [TESTING_REPORT.md](TESTING_REPORT.md).

**Completed and tested locally**

- [x] Sign-up with email code, sign-in, password reset and change, sessions
- [x] 7-step project registration, invitations, 10 roles enforced by the API
- [x] Photo and video analysis, webcam monitoring (simulated stream), HTTP camera gateway (local test stream)
- [x] Violation lifecycle with history, inspections, documents, notifications, reports (screen, CSV, PDF)
- [x] Construction records without invented figures
- [x] Detector evaluated on separate test images; a fine-tuned version was trained and rejected because it did not win
- [x] Upgrade of the live database structure (`backend/app/core/migrate.py`)

**Built, not fully verified**

- [ ] RTSP cameras (never run against a device), physical webcams and phones
- [ ] Email delivery through Brevo, Resend or SMTP (needs an account)

**Partial**

- [ ] Gloves and eye protection detection: many false alarms. Boots: no alerts, too little training data
- [ ] Night footage: very dark frames are refused rather than judged
- [ ] Continuous CCTV monitoring needs an always-on server with more CPU than Render's free plan

**Not started**

- [ ] ONVIF discovery, SMS or WhatsApp alerts, harness / fall / fire / vehicle detection

