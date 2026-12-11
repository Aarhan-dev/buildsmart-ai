# SafeSite 360

Construction safety monitoring by BuildSmart. Cameras, photos and videos from site are checked for missing protective
equipment and people in restricted zones. Every finding is reviewed by a person, assigned, fixed and signed off, and the
whole trail is kept. The same app runs the rest of the
construction company: projects, tasks and schedule, site diary, materials, finance, sales, customers, contractors, workforce and audits.
Each person sees what their role in their organisation allows.

Automatic findings are indications, not verdicts. The model misses some violations and flags some wrongly; its measured
error rates are in [AI_MODEL_DOCUMENTATION.md](AI_MODEL_DOCUMENTATION.md).

| Part | Technology | Where |
|---|---|---|
| Web app | React 19, TypeScript, Vite, Tailwind | `frontend/` |
| API | FastAPI, SQLAlchemy, Python 3.12 | `backend/` |
| Detection | YOLO11n exported to ONNX, ONNX Runtime on CPU | `backend/app/services/vision/` |
| Training and evaluation | Ultralytics (not needed to run the app) | `ml/` |
| Database | PostgreSQL in production, SQLite locally | |
| Files | Supabase Storage (private bucket) or local disk | |

## Start here

- [SETUP.md](SETUP.md): run it on your computer
- [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md): Render, Vercel, database, email
- [ENVIRONMENT_VARIABLES.md](ENVIRONMENT_VARIABLES.md): every setting
- [CAMERA_INTEGRATION.md](CAMERA_INTEGRATION.md): webcams, RTSP and HTTP cameras
- [API_DOCUMENTATION.md](API_DOCUMENTATION.md): endpoints, roles, errors
- [TESTING_REPORT.md](TESTING_REPORT.md): what was tested, and what was not
- [FINAL_REPORT.md](FINAL_REPORT.md): what the new platform does, what is proven and what is left
- [EMAIL_SETUP.md](EMAIL_SETUP.md): Resend, testing without a domain, connecting your own
- [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md): architecture, decisions and status, for whoever works on this next
