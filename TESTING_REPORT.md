# Testing report

10 December 2026, on an Apple M1 with Chrome's engine. Detection accuracy is in [AI_MODEL_DOCUMENTATION.md](AI_MODEL_DOCUMENTATION.md).
The first part describes the new platform (branch `feat/construction-platform`, local only). The live site runs the earlier version; see the end.

## Automated backend tests: 112 passed on SQLite

The first 94 also passed on PostgreSQL. The 18 for Resend were added later and have only run on SQLite.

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
| Photo analysis: 3 people, 1 possible violation, 61% sure and waiting for review | Works as designed |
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

API memory at peak with model, photos and video: 215 MB (measured on the earlier version, same model code).

## Security

- No known vulnerabilities in the Node and Python packages (`npm audit`, `pip-audit`).
- No secrets in new or changed files; no raw HTML rendering; no SQL built from text.
- Exported cells that a spreadsheet would run as a formula are neutralised.

## Not tested

- **Real email delivery.** Needs a Resend key, then a verified domain for anyone but the owner. See [EMAIL_SETUP.md](EMAIL_SETUP.md).
- A physical webcam, phone camera, CCTV camera or recorder. RTSP has never been run against a device. ONVIF is not built.
- Many simultaneous users, or monitoring for days without a restart.
- Safari and Firefox. Screen readers.
- Permanent storage on Supabase with the real key.

## Live site (earlier version), 10 December 2026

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
