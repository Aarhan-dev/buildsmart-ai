# Testing report

11 December 2026, on an Apple M1 with Chrome's engine. Detection accuracy is in [AI_MODEL_DOCUMENTATION.md](AI_MODEL_DOCUMENTATION.md).

## Release of 11 December 2026 (`c4d6be7`)

| Check | Result |
|---|---|
| Backend tests with local sign-in, including the Firebase tests against Google's emulator | 180 passed |
| Backend tests with `AUTH_PROVIDER=firebase` | 133 passed, 47 that only concern the other mode skipped |
| TypeScript check and production build | Passed |
| Secret scan of all changes and of the pushed history | Nothing found |
| **Photo Analysis**, local browser: upload, boxes, answer per person and item, confirm a finding | Passed |
| **Video Analysis**, local browser: upload, boxes during playback, timeline, jump to the finding, one record for one incident (9 frames) | Passed |
| **Live Cameras**, local browser with a recorded video in place of the webcam: possible, then confirmed after three frames, one record, stop and start again, too dark, 375 px width | Passed |
| Old addresses (`#/media`, `#/cameras`) lead to the new section | Passed |
| Render: start, database, accounts in Firebase mode | Live, no errors in the log |
| Vercel: production build of the same commit | Ready |
| Live API: 42 read routes without sign-in | 40 refuse; the other 2 are public on purpose (email status, invitation link: 404) |
| Live API: wrong password, foreign website, interactive docs | Refused, refused, off |
| Live pages: home, sign-in, password reset | Load |
| **Live site after signing in: dashboards, Safety Monitoring with a real photo, video and webcam** | **Not tested yet** |

## Backend tests in detail

They run on SQLite. The first 94 also passed on PostgreSQL on 10 December; later ones have not been run there.

Resend was tested over HTTP against `backend/tests/fake_resend.py`, which answers with the documented statuses: code sent, wrong, replaced, expired,
used twice, waiting time, refused recipient, bad key, unverified domain, limits, outage, password reset and invitations, whose emailed link opened an account.
The key appears in no answer, page or log, even when it was pasted with a line break. The main path was also clicked through in the browser.
On the live site (`3fa354a`, 11 December) Resend accepted a code for its own test mailbox `delivered@resend.dev`, and an outside address was refused with the testing message. The same day the owner completed a live sign-up and a live password reset with codes received at their Resend address. No outside recipient has received one yet. Sending through Brevo is tested only against a stand-in (`backend/tests/test_brevo.py`); the real Brevo has only been seen refusing an invalid key.
One harmless call with an invalid key went to the real Resend: it answered "API key is invalid" once requests named the program, and blocked them before (error 1010).

| Area | What is proven |
|---|---|
| Accounts | Codes, wrong and expired codes, sign-in, reset, ending other sessions, rate limits, sign-up that creates an organisation |
| Invitations | Single use, expiry, resend and withdraw, wrong address refused, joining with and without an account |
| Roles | Every role against every record type; own roles; single permissions; last owner protected; nobody can give away what they lack |
| Isolation | **A signed-in stranger calls every route** (over 280 requests with real ids and valid bodies): nothing is returned, nothing changes, nothing is named. Without signing in, every route answers 401 |
| Money | Quotation to invoice to part payments, overpayment refused, expense approval and payment, budgets, margins |
| Stock | Order, part delivery, transfer, use, never below zero |
| Work | Dependencies, blocked work, submit and accept; work only goes to people who can open it |
| Safety | Violation life cycle, duplicates, photo, video and webcam analysis with the real model, camera gateway with a local stream |
| Data | Upgrade of the live database structure without losing rows, moving earlier records into an organisation |

## In the browser, against the local API

| Area | Result |
|---|---|
| Dashboards of owner, project manager, safety officer, engineer, supervisor, finance, sales, contractor, employee, client | Passed |
| Full sign-up with wrong and right code, skipped questions, onboarding: skip, hide, bring back | Passed |
| Invitation, joining, used link refused | Passed. Emails were read from the local log, **not delivered** |
| Own role created and given to a person; suspended: the open session lost access at once | Passed |
| Two organisations for one owner, switching, nothing shared | Passed |
| Project in seven steps, missing date refused, saved draft | Passed |
| Task to acceptance, dependency message, comment with the file control | Passed |
| Expense and purchase order to payment and delivery; quotation to customer, project, invoice, payment, printed invoice | Passed |
| Lead moved on the board, sales figures | Passed (drag events simulated) |
| Attendance for a crew, daily report that takes its head count from it, material request | Passed |
| Document upload, program file refused | Passed |
| Violation from finding to closing by different people, audit finding verified | Passed |
| Photo analysis (model `ppe-1`): 3 people, 1 possible violation | Passed |
| Video analysis of 8 seconds: 15 frames checked in 5 s, one violation, each person counted once | Passed |
| Live webcam page: start, boxes, one record for repeated detections, stop | Passed with a **simulated** video stream |
| CSV export of all 24 record types, safety report as PDF and CSV | Passed |
| Client tries staff pages and other people's data | Refused: 403 or 404 |
| 30 pages at 390 px, main pages at 820 and 1280 px: nothing scrolls sideways, no script errors | Passed |

## Bugs found by these tests and fixed

- Comments and evidence on business records always failed: a more general route answered first.
- Work could be given to people who could not open it.
- The search inside selection boxes could not be used from the keyboard.
- Invoices did not take over customer and lines from the quotation.
- A finished task still counted as late; amounts cut off on phones; a replaced file kept the old title; daily reports started with zero workers.

## Performance

With 5,000 tasks, 5,000 expenses, 3,000 invoices and 5,000 stock movements in the local database:

| | Queries | Time |
|---|---|---|
| Any list page | 5 to 8 | 3 to 15 ms |
| Dashboard figures | 7 | 25 ms |
| Finance figures | 9 | 24 ms |
| Search in everything | 4 | 16 ms |

Live, each query costs about 0.2 s because the API (Ohio) and the database (Asia) are far apart. The number of queries does not grow with the data.

| First visit, compressed | Live version | New version |
|---|---|---|
| Main script | 287 kB | 107 kB |
| Style sheet | 11 kB | 12 kB |

API memory at peak with model, photos and video: 215 MB with one network; about 340 MB since the second network (measured on this Mac).

## Security

- No known vulnerabilities in the Node and Python packages (`npm audit`, `pip-audit`).
- No secrets in new or changed files; no raw HTML rendering; no SQL built from text.
- Exported cells that a spreadsheet would run as a formula are neutralised.

## Not tested

- Password reset by email on the live site since Firebase was switched on (a live sign-up by email link worked). Addresses outside Google.
- Accuracy on labelled continuous video, and on any footage of a real site of yours.
- A physical webcam, phone camera, CCTV camera or recorder. RTSP has never been run against a device. ONVIF is not built.
- Many simultaneous users, or monitoring for days without a restart.
- Safari and Firefox. Screen readers.
- Permanent storage on Supabase with the real key.

## Live site before this release, 10 December 2026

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
| Sign-up code by email | Resend accepts messages; only the owner's Resend address can be reached until a domain is verified |
| Permanent file storage | Waiting for the Supabase key |
| Anything behind sign-in | Not tested yet |
