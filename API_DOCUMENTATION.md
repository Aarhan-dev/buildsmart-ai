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
| GET | `/api/auth/email-status` | `notice`: why codes cannot reach everyone at the moment, or null. |
| POST | `/api/auth/send-signup-otp` | Email a 6-digit code to a new address. Answers with an error when the provider refuses it. |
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
| GET | `/api/uploads` | Jobs. `kind=image` or `kind=video` for one of the two. |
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

## Documents

| Method | Path | What it does |
|---|---|---|
| GET | `/api/site-data/documents` | Documents you may see. |
| POST | `/api/site-data/documents/upload` | Add one. |
| PATCH | `/api/site-data/documents/{doc_id}` | Rename it or share it with the client. |
| DELETE | `/api/site-data/documents/{doc_id}` | Delete one for good. |

## Organisations, people and business records

Everything under `/api/orgs/{org_id}` needs an active membership there; otherwise the answer is 404.

| Method | Path | What it does |
|---|---|---|
| POST | `/api/auth/join` | The link was sent to the invited address only, so opening it proves the inbox belongs to this person. |
| GET | `/api/orgs` | Organisations you belong to, with your role and permissions in each. |
| POST | `/api/orgs` | Create one. You become its owner. |
| GET | `/api/orgs/permissions` | The permission catalogue. |
| PATCH | `/api/orgs/{org_id}` | Change profile, currency, formats and areas in use. |
| PATCH | `/api/orgs/{org_id}/me` | Your own preferences in this organisation. |
| GET | `/api/orgs/{org_id}/onboarding` | Steps are ticked by what exists, not by what was clicked. |
| PUT | `/api/orgs/{org_id}/onboarding` | Skip a step, hide or show the setup list. |
| POST | `/api/orgs/{org_id}/import-earlier` | Brings the creator's records from the earlier version into the organisation, once. |
| GET | `/api/orgs/{org_id}/people` | People, roles, projects and invitations. |
| PATCH | `/api/orgs/{org_id}/people/{user_id}` | Change role, projects, single permissions, or suspend and restore. The last owner is protected. |
| DELETE | `/api/orgs/{org_id}/people/{user_id}` | Removes access. Records the person made stay, with their name. |
| GET | `/api/orgs/{org_id}/roles` | Built-in and own roles. |
| POST | `/api/orgs/{org_id}/roles` | Create a role from chosen permissions. You cannot hand out a sensitive permission you do not hold. |
| PUT | `/api/orgs/{org_id}/roles/{role_id}` | Change an own role. |
| DELETE | `/api/orgs/{org_id}/roles/{role_id}` | Delete one that nobody holds. |
| POST | `/api/orgs/{org_id}/invites` | Invite by email. The link works once, for that address, until it expires. |
| POST | `/api/orgs/{org_id}/invites/{invite_id}/resend` | New link; the earlier one stops working. |
| DELETE | `/api/orgs/{org_id}/invites/{invite_id}` | Withdraw an invitation. |
| GET | `/api/org-invites/{token}` | What the person sees before signing in. Only someone holding the link gets here. |
| POST | `/api/org-invites/{token}/accept` | Join with the signed-in account, if the address matches. |
| GET | `/api/my-invites` | Invitations to the signed-in, verified address. They can be accepted here without the email. |
| POST | `/api/my-invites/{invite_id}/{answer}` | `accept` or `decline`. |
| GET | `/api/orgs/{org_id}/activity` | Organisation-wide for those who may see it, otherwise the projects where the person may, and always one's own actions. |
| GET | `/api/orgs/{org_id}/records/{kind}` | List: `page`, `size`, `q`, `state`, `sort`, `project_id`, dates and filters of that type. |
| POST | `/api/orgs/{org_id}/records/{kind}` | Create. |
| GET | `/api/orgs/{org_id}/export/{kind}.csv` | The same list as CSV, for those with export permission. |
| GET | `/api/orgs/{org_id}/records/{kind}/{row_id}` | One record with what you may do to it. |
| PATCH | `/api/orgs/{org_id}/records/{kind}/{row_id}` | Change. |
| DELETE | `/api/orgs/{org_id}/records/{kind}/{row_id}` | Delete or archive. Records with money or history behind them are refused. |
| POST | `/api/orgs/{org_id}/records/{kind}/{row_id}/comments` | Add a comment, a file, or both (form data). |
| GET | `/api/orgs/{org_id}/records/{kind}/{row_id}/comments` | Conversation and evidence. |
| POST | `/api/orgs/{org_id}/records/{kind}/{row_id}/{action}` | Next step, such as `approve`, `reject`, `issue`, `order`, `pay`, `accept`, `verify`, `close`. Refused when the state or role does not allow it. |
| POST | `/api/orgs/{org_id}/stock` | Move, use or correct stock. It can never go below zero. |
| POST | `/api/orgs/{org_id}/orders/{order_id}/requests` | Marks approved requests as covered by a purchase order. |
| POST | `/api/orgs/{org_id}/units/generate` | Numbers units floor by floor (101, 102, 201, ...). Numbers that already exist are left alone. |
| GET | `/api/orgs/{org_id}/crew` | Everyone assigned to a project on a day, with the attendance recorded so far. |
| PUT | `/api/orgs/{org_id}/crew` | Save a day's attendance for the whole crew. |
| GET | `/api/orgs/{org_id}/overview` | What needs attention now. A count is present only when the person may act on or see what it counts. |
| GET | `/api/orgs/{org_id}/finance` | Costs are approved expenses. Invoiced is issued invoices. Received and paid are payment records. |
| GET | `/api/orgs/{org_id}/sales` | Pipeline, win rate, sources and units. |
| GET | `/api/orgs/{org_id}/calendar` | Dated work of all kinds in one list. |
| GET | `/api/orgs/{org_id}/search` | Search in everything you may see. |

`{kind}` is one of: `customers`, `leads`, `quotes`, `units`, `contractors`, `contracts`, `vendors`, `employees`, `assignments`, `attendance`, `milestones`, `tasks`, `site-reports`, `site-notes`, `budgets`, `expenses`, `invoices`, `payments`, `materials`, `stock-moves`, `material-requests`, `orders`, `audits`, `findings`.

## Health

| Method | Path | What it does |
|---|---|---|
| GET | `/health` | Liveness: no database access, answers as soon as the process is up (use as Render health check). |
| GET | `/health/ready` | Readiness: confirms the database is reachable. |

## Roles

The server checks a permission on every request; the web app only hides what would be refused. Roles marked "all" act in every project, the others
only in projects the person is assigned to. Organisations can add their own roles, and single permissions can be given to or taken from one person.

| Role | Projects | For | Permissions |
|---|---|---|---|
| Owner | all | Everything, including money, people and settings. | 71 |
| Administrator | all | People, projects, settings and all records. Cannot approve expenses or record payments. | 68 |
| Project manager | assigned | Runs assigned projects: team, plan, budget, contractors and site. | 49 |
| Finance manager | all | Budgets, expenses, invoices and payments. | 18 |
| Sales manager | all | Leads, quotations and customers. | 11 |
| Workforce manager | all | Employees, attendance, assignments and contractors. | 12 |
| Safety officer | assigned | Cameras, violations, inspections and audits on assigned projects. | 26 |
| Engineer | assigned | Technical work, drawings and site observations on assigned projects. | 26 |
| Site supervisor | assigned | Daily work, crews and attendance on assigned sites. | 22 |
| Contractor | assigned | Own tasks, contracts and payments on assigned projects. No company finances. | 9 |
| Employee | assigned | Own tasks, schedule, attendance and certificates. | 4 |
| Client | assigned | Progress, shared milestones and documents, own invoices. | 2 |
| Inspector | assigned | Inspections and audits on assigned projects. | 14 |
| Developer | assigned | Follows assigned projects, with their costs. | 12 |
| Viewer | assigned | Read only, without money. | 6 |

| Permission | Meaning | Roles |
|---|---|---|
| `users.view` | See the people in the organisation | Owner, Administrator, Project manager |
| `users.manage` | Invite, change and suspend people | Owner, Administrator |
| `settings.manage` | Change organisation settings and roles | Owner, Administrator |
| `audit.view` | See the activity log | Owner, Administrator, Project manager |
| `project.create` | Create projects | Owner, Administrator |
| `project.edit` | Edit project details | Owner, Administrator, Project manager |
| `project.delete` | Archive projects | Owner |
| `members.manage` | Choose a project's team | Owner, Administrator, Project manager |
| `tasks.view` | See all tasks | Owner, Administrator, Project manager, Finance manager, Workforce manager, Safety officer, Engineer, Site supervisor, Inspector, Developer, Viewer |
| `tasks.create` | Create tasks | Owner, Administrator, Project manager, Safety officer, Engineer, Site supervisor |
| `tasks.edit` | Edit tasks and milestones | Owner, Administrator, Project manager, Engineer, Site supervisor |
| `tasks.assign` | Assign tasks | Owner, Administrator, Project manager, Site supervisor |
| `tasks.approve` | Accept submitted work | Owner, Administrator, Project manager |
| `tasks.delete` | Delete tasks | Owner, Administrator, Project manager |
| `tasks.own` | See and update own tasks | Engineer, Contractor, Employee |
| `site.view` | See daily reports and site notes | Owner, Administrator, Project manager, Workforce manager, Safety officer, Engineer, Site supervisor, Inspector, Developer, Viewer |
| `site.create` | Write daily reports and site notes | Owner, Administrator, Project manager, Safety officer, Engineer, Site supervisor |
| `site.edit` | Edit and close them | Owner, Administrator, Project manager, Safety officer, Engineer, Site supervisor |
| `site.own` | Read instructions and send requests | Contractor, Employee, Client |
| `finance.view` | See budgets, expenses and invoices | Owner, Administrator, Project manager, Finance manager, Developer |
| `finance.create` | Record expenses and draft invoices | Owner, Administrator, Project manager, Finance manager |
| `finance.edit` | Edit and issue invoices | Owner, Administrator, Finance manager |
| `finance.approve` | Approve expenses | Owner, Finance manager |
| `finance.delete` | Void or delete | Owner, Administrator, Finance manager |
| `finance.export` | Export financial data | Owner, Administrator, Finance manager |
| `budget.manage` | Set budgets | Owner, Administrator, Project manager, Finance manager |
| `payments.manage` | Record payments | Owner, Finance manager |
| `finance.own` | See own contracts, invoices and payments | Contractor |
| `sales.view` | See leads and quotations | Owner, Administrator, Sales manager |
| `sales.create` | Add leads and quotations | Owner, Administrator, Sales manager |
| `sales.edit` | Edit and move leads | Owner, Administrator, Sales manager |
| `sales.delete` | Delete leads | Owner, Administrator, Sales manager |
| `sales.export` | Export sales data | Owner, Administrator, Sales manager |
| `customers.view` | See customers | Owner, Administrator, Project manager, Finance manager, Sales manager |
| `customers.create` | Add customers | Owner, Administrator, Finance manager, Sales manager |
| `customers.edit` | Edit customers | Owner, Administrator, Finance manager, Sales manager |
| `customers.delete` | Archive customers | Owner, Administrator, Sales manager |
| `contractors.view` | See contractors | Owner, Administrator, Project manager, Finance manager, Workforce manager |
| `contractors.create` | Add contractors and contracts | Owner, Administrator, Project manager, Workforce manager |
| `contractors.edit` | Edit them | Owner, Administrator, Project manager, Workforce manager |
| `contractors.delete` | Delete them | Owner, Administrator |
| `workforce.view` | See employees | Owner, Administrator, Project manager, Workforce manager, Safety officer, Engineer, Site supervisor |
| `workforce.create` | Add employees | Owner, Administrator, Project manager, Workforce manager |
| `workforce.edit` | Edit and assign them | Owner, Administrator, Project manager, Workforce manager |
| `workforce.delete` | Delete employees | Owner, Administrator, Workforce manager |
| `attendance.manage` | Record attendance | Owner, Administrator, Project manager, Workforce manager, Site supervisor |
| `workforce.own` | See own profile, schedule and attendance | Employee |
| `procurement.view` | See materials, stock and orders | Owner, Administrator, Project manager, Finance manager, Engineer, Site supervisor |
| `procurement.request` | Request materials | Owner, Administrator, Project manager, Engineer, Site supervisor |
| `procurement.create` | Manage materials, vendors and orders | Owner, Administrator, Project manager |
| `procurement.stock` | Receive, move and use stock | Owner, Administrator, Project manager, Site supervisor |
| `procurement.approve` | Approve requests and orders | Owner, Administrator |
| `procurement.delete` | Delete and cancel | Owner, Administrator |
| `audits.view` | See audits | Owner, Administrator, Project manager, Finance manager, Safety officer, Engineer, Site supervisor, Inspector, Developer |
| `audits.create` | Plan audits | Owner, Administrator, Project manager, Safety officer, Inspector |
| `audits.perform` | Record findings | Owner, Administrator, Project manager, Safety officer, Engineer, Inspector |
| `audits.verify` | Verify corrective actions | Owner, Administrator, Project manager, Safety officer |
| `audits.delete` | Cancel audits | Owner, Administrator, Project manager, Safety officer |
| `documents.view` | See project documents | Owner, Administrator, Project manager, Finance manager, Sales manager, Workforce manager, Safety officer, Engineer, Site supervisor, Contractor, Inspector, Developer, Viewer |
| `documents.upload` | Upload documents | Owner, Administrator, Project manager, Finance manager, Sales manager, Workforce manager, Safety officer, Engineer, Site supervisor, Contractor, Inspector, Developer |
| `documents.delete` | Delete documents | Owner, Administrator, Project manager |
| `documents.commercial` | See contracts, invoices and bills | Owner, Administrator, Project manager, Finance manager, Developer |
| `cameras.view` | See cameras and live view | Owner, Administrator, Project manager, Safety officer, Engineer, Site supervisor, Inspector, Developer, Viewer |
| `cameras.manage` | Add and change cameras | Owner, Administrator, Project manager, Safety officer, Engineer |
| `monitoring.run` | Run AI monitoring and analysis | Owner, Administrator, Project manager, Safety officer, Engineer, Site supervisor, Inspector |
| `violations.view` | See violations | Owner, Administrator, Project manager, Safety officer, Engineer, Site supervisor, Contractor, Inspector, Developer, Viewer |
| `violations.report` | Report violations | Owner, Administrator, Project manager, Safety officer, Engineer, Site supervisor, Contractor, Employee, Inspector, Developer |
| `violations.comment` | Comment | Owner, Administrator, Project manager, Safety officer, Engineer, Site supervisor, Contractor, Inspector, Developer |
| `violations.review` | Review AI findings | Owner, Administrator, Project manager, Safety officer, Engineer |
| `violations.assign` | Assign corrective actions | Owner, Administrator, Project manager, Safety officer, Engineer |
| `violations.resolve` | Resolve | Owner, Administrator, Project manager, Safety officer, Engineer, Site supervisor, Contractor |
| `violations.verify` | Verify and close | Owner, Administrator, Safety officer |
| `inspections.manage` | Schedule inspections | Owner, Administrator, Project manager, Safety officer, Engineer |
| `inspections.perform` | Carry out inspections | Owner, Administrator, Project manager, Safety officer, Engineer, Site supervisor, Inspector |
| `reports.view` | See and export safety reports | Owner, Administrator, Project manager, Safety officer, Engineer, Inspector, Developer, Viewer |
| `portal.view` | See progress, shared milestones, shared documents and own invoices | Client |
