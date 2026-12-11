# API

Base address: `/api`. Requests and answers are JSON unless noted. Interactive docs are at `/docs` in development and switched off in production.

- **Sign-in:** send `Authorization: Bearer <token>`. 401 means the session ended.
- **Scope:** a project you are not a member of answers 404, so ids cannot be probed. 403 means your role does not allow it.
- **Errors:** `{"detail": "text a person can read"}`. 409 is a conflict, 413 too large, 415 wrong file type, 422 invalid input, 429 too many requests, 503 database unreachable.
- **Time zone:** send `X-Time-Zone: Asia/Kolkata` so that dates and reports follow the user's day. Stored times are UTC.
- **Files:** links under `/api/media/` are signed, name one file, and expire.

## Accounts

| Method | Path | What it does |
|---|---|---|
| POST | `/api/auth/send-signup-otp` | Email a 6-digit code to a new address. |
| POST | `/api/auth/resend-signup-otp` | Same; the earlier code stops working. |
| POST | `/api/auth/verify-signup-otp` | Check the code and create the account. Returns a session. |
| POST | `/api/auth/register` | Retired: it created verified accounts without proving email ownership and let the caller choose any role (including admin). Use /send-signup-otp + /verify-signup-otp. |
| POST | `/api/auth/login` | Returns a session token (7 days). |
| GET | `/api/auth/me` | The signed-in user. |
| PATCH | `/api/auth/me` | Change name and phone. |
| POST | `/api/auth/change-password` | Ends every other session and returns a new token for this one. |
| POST | `/api/auth/logout-all` | End every other session. |
| POST | `/api/auth/forgot-password` | The answer is the same whether or not the account exists, and mail is sent after responding so timing does not tell either. |
| POST | `/api/auth/reset-password` | Set a new password with the emailed code. |
| POST | `/api/auth/logout` | End this session on the server. |
| GET | `/api/auth/email-status` | Whether email works right now, and `method`: `code` or `link`. |
| POST | `/api/auth/signup-link`, `/api/auth/resend-link` | Only with `AUTH_PROVIDER=firebase`, like all rows below. Firebase emails a link. The answer is the same for every address. |
| POST | `/api/auth/check-back`, `/api/auth/finish-link` | Back from Firebase's page with the secret from the email. Finishing also takes the password. Returns a session. |
| POST | `/api/auth/check-link`, `/api/auth/confirm-link`, `/api/auth/reset-link` | The same for links that open our own page, should Firebase ever allow that. |

## Projects, team and invitations

| Method | Path | What it does |
|---|---|---|
| GET | `/api/meta` | Roles, categories, limits and model information. |
| GET | `/api/projects` | Projects you belong to, with your role and capabilities. |
| POST | `/api/projects` | Register a project. |
| GET | `/api/projects/draft` | Unfinished registration. |
| PUT | `/api/projects/draft` | Save it. |
| DELETE | `/api/projects/draft` | Discard it. |
| POST | `/api/projects/import` | Links projects made in earlier versions (stored only in the user's workspace). Safe to repeat. |
| GET | `/api/projects/{project_id}` | One project. |
| PATCH | `/api/projects/{project_id}` | Edit it. |
| DELETE | `/api/projects/{project_id}` | Archives: the project disappears for everyone, its safety records are kept. |
| GET | `/api/projects/{project_id}/members` | Team and open invitations. |
| POST | `/api/projects/{project_id}/invites` | Invite by email with a role. |
| DELETE | `/api/projects/{project_id}/invites/{invite_id}` | Withdraw an invitation. |
| PATCH | `/api/projects/{project_id}/members/{user_id}` | Change role or work zones. |
| DELETE | `/api/projects/{project_id}/members/{user_id}` | Remove, or leave yourself. |
| GET | `/api/invites` | Invitations waiting for you. |
| POST | `/api/invites/{invite_id}/accept` | Join. |
| POST | `/api/invites/{invite_id}/decline` | Decline. |

## Cameras

| Method | Path | What it does |
|---|---|---|
| GET | `/api/cameras` | Cameras with their real state. |
| POST | `/api/cameras` | Add one. |
| POST | `/api/cameras/test` | Try an address before saving it (also used while registering a project). |
| PATCH | `/api/cameras/{camera_id}` | Edit, including zones. |
| DELETE | `/api/cameras/{camera_id}` | Remove one. |
| POST | `/api/cameras/{camera_id}/test` | Open the saved address and decode a frame. |
| POST | `/api/cameras/{camera_id}/monitoring` | Start or stop server-side monitoring. |
| GET | `/api/cameras/{camera_id}/live` | Latest picture and findings. |
| POST | `/api/cameras/{camera_id}/frames` | One JPEG from the browser's own camera. The client waits for each answer before sending the next. |
| POST | `/api/cameras/{camera_id}/stop` | End a browser monitoring session. |

## Photos, videos and files

| Method | Path | What it does |
|---|---|---|
| POST | `/api/uploads` | Photo or video; returns a job to follow. |
| GET | `/api/uploads` | Jobs. |
| GET | `/api/uploads/{job_id}` | Progress and result. |
| DELETE | `/api/uploads/{job_id}` | Removes the original file. Violations found in it keep their own evidence image. |
| GET | `/api/media/{token}` | The signed token is the authorisation: it names one file and expires. |

## Violations

| Method | Path | What it does |
|---|---|---|
| GET | `/api/violations` | Filter by status, severity, type, source, camera, zone, person, dates. |
| POST | `/api/violations` | Report something a person saw. It starts as confirmed if the reporter may review, otherwise it needs review. |
| GET | `/api/violations/{violation_id}` | One violation with evidence and history. |
| POST | `/api/violations/{violation_id}/actions` | confirm, reject, inspect, assign, resolve, close, reopen. |
| POST | `/api/violations/{violation_id}/comments` | Add a comment. |
| POST | `/api/violations/{violation_id}/escalate` | Raise severity and notify managers. |

## Inspections, notifications, dashboard

| Method | Path | What it does |
|---|---|---|
| GET | `/api/inspections` | Inspections. |
| POST | `/api/inspections` | Plan one with a checklist. |
| POST | `/api/inspections/{inspection_id}/complete` | Record results. |
| POST | `/api/inspections/{inspection_id}/cancel` | Cancel it. |
| GET | `/api/notifications` | Your notifications. |
| POST | `/api/notifications/read` | Mark some or all as read. |
| GET | `/api/dashboard` | Everything the dashboard shows. |

## Reports

| Method | Path | What it does |
|---|---|---|
| GET | `/api/reports/summary` | Figures for a period. |
| GET | `/api/reports/violations.csv` | Violations as CSV. |
| GET | `/api/reports/safety.pdf` | Safety report as PDF. |
| GET | `/api/reports/uploads/{job_id}.pdf` | Report for one photo or video. |
| GET | `/api/reports/review-feedback` | Reviewer verdicts on AI findings, for the next training round (see AI_MODEL_DOCUMENTATION.md). |

## Documents, construction records, activity

| Method | Path | What it does |
|---|---|---|
| GET | `/api/site-data/documents` | Documents you may see. |
| POST | `/api/site-data/documents/upload` | Add one. |
| DELETE | `/api/site-data/documents/{doc_id}` | Delete one for good. |
| GET | `/api/workspace` | Construction records of the signed-in owner. |
| PUT | `/api/workspace` | Save them. |
| GET | `/api/audit-logs` | Activity log. |
| POST | `/api/audit-logs` | Record an action on construction records. |
| GET | `/api/audit-logs/stats` | Counts. |

## Health

| Method | Path | What it does |
|---|---|---|
| GET | `/health` | Liveness: no database access, answers as soon as the process is up (use as Render health check). |
| GET | `/health/ready` | Readiness: confirms the database is reachable. |

## Roles

What each role may do. The server checks every request; the web app only hides what would be refused.

| Capability | Roles |
|---|---|
| `project.edit` | Project owner, Administrator, Project manager |
| `project.delete` | Project owner |
| `members.manage` | Project owner, Administrator |
| `cameras.view` | Project owner, Administrator, Builder / developer, Project manager, Site engineer, Safety officer, Site supervisor, Inspection personnel, Viewer |
| `cameras.manage` | Project owner, Administrator, Project manager, Site engineer, Safety officer |
| `monitoring.run` | Project owner, Administrator, Project manager, Site engineer, Safety officer, Site supervisor, Inspection personnel |
| `violations.report` | Project owner, Administrator, Builder / developer, Project manager, Site engineer, Safety officer, Site supervisor, Contractor, Inspection personnel |
| `violations.comment` | Project owner, Administrator, Builder / developer, Project manager, Site engineer, Safety officer, Site supervisor, Contractor, Inspection personnel |
| `violations.review` | Project owner, Administrator, Project manager, Site engineer, Safety officer |
| `violations.assign` | Project owner, Administrator, Project manager, Site engineer, Safety officer |
| `violations.resolve` | Project owner, Administrator, Project manager, Site engineer, Safety officer, Site supervisor, Contractor |
| `violations.verify` | Project owner, Administrator, Safety officer |
| `inspections.manage` | Project owner, Administrator, Project manager, Site engineer, Safety officer |
| `inspections.perform` | Project owner, Administrator, Project manager, Site engineer, Safety officer, Site supervisor, Inspection personnel |
| `reports.view` | Project owner, Administrator, Builder / developer, Project manager, Site engineer, Safety officer, Contractor, Inspection personnel, Viewer |
| `audit.view` | Project owner, Administrator, Project manager |

Contractors see only violations assigned to them or in their work zones. Commercial documents (contracts, invoices, bills) are limited to owner, administrator, project manager and builder.
