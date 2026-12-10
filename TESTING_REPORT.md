# Testing report

10 December 2026, on an Apple M1 with Chrome's engine. Detection accuracy is in [AI_MODEL_DOCUMENTATION.md](AI_MODEL_DOCUMENTATION.md).

## Automated backend tests: 42 passed

Run on SQLite and on PostgreSQL, in a clean environment with only `requirements-dev.txt`. They cover:

- Sign-up codes, sign-in, password reset and change, ending other sessions, rate limits
- Roles: what each may do, outsiders get 404, contractors see only their work
- Registration, drafts, invitations, member changes, archiving
- Violation lifecycle with history, filters, dashboard and report figures agreeing with each other
- Photo, video and webcam analysis with the real model, duplicate suppression, broken and disguised files
- Network camera gateway against a local MJPEG stream, encrypted addresses, refused private addresses
- File storage through the real Supabase client against a stand-in server: private bucket, large file streaming, signed links

- Upgrade of older tables without losing rows

The whole suite was also run on a copy of the live database's structure (30 tables, no data), after the upgrade.

## In the browser, against the local API

| Area | Result |
|---|---|
| Sign-up with code, sign-in, forgotten password, change password, sign-out | Passed |
| 7-step registration: validation, saved draft, confirmation | Passed |
| Photo and video upload, results, timeline, PDF | Passed |
| Confirm, change severity, assign, resolve, close by three different people | Passed |
| False positive removed from figures | Passed |
| Owner, safety officer, site engineer, viewer: each sees only what their role allows | Passed |
| Inspections, documents (a fake PDF is refused), team, notifications, activity log, profile | Passed |
| Reports on screen, CSV and PDF agree | Passed |
| Webcam: permission denied | Passed |
| Webcam: live detection, switching device, disconnect | Passed with a **simulated** video stream |
| HTTP camera: wrong password, test, live, restricted zone, lost connection | Passed with a **local test stream** |
| All 29 screens of the production build: no script errors | Passed |
| 375, 768 and 1280 px wide: nothing scrolls sideways | Passed after fixes |

## Measured

| | |
|---|---|
| API memory, at peak with model, photos and video | 215 MB |
| Analysis of one 1280×720 frame | 110 ms median, 130 ms at the 95th percentile |
| First page: main script | 79 KB compressed; other screens load on demand |
| Known vulnerabilities (npm audit, pip-audit) | None |

## Not tested

- A physical webcam, phone camera, CCTV camera or recorder. RTSP has never been run against a device.
- The API under many simultaneous users, or monitoring for days without a restart.
- Safari and Firefox.
- Contractor, builder, project manager, supervisor and inspector accounts in the browser (their permissions are covered by automated tests).
- Screen readers. Labels, keyboard focus and contrast were considered, not audited.

## Live site, 10 December 2026

| Check | Result |
|---|---|
| Web app loads and points to the live API | Passed |
| Home and sign-in pages on desktop, home page at 375 px | Passed |
| API health, database connection | Passed |
| Upgrade of the live database: same number of accounts, workspaces, projects and documents before and after | Passed |
| Row level security on every table | Passed |
| Wrong password refused, repeated attempts blocked, requests without sign-in refused | Passed |
| Other websites refused by the API, interactive API docs off | Passed |
| API start after a deploy | 26 s (55 s before the speed fix) |
| Sign-up code by email | Waiting for an email provider: the app says the email could not be sent |
| Permanent file storage | Waiting for the Supabase key |
| Anything behind sign-in | Not tested yet |
