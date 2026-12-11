# Final report: SafeSite 360 platform

11 December 2026. Released: branch `main`, commit `c4d6be7`, live on Vercel and Render.

## Status at a glance

| | |
|---|---|
| **Built and tested** | Accounts, organisations, roles, all business areas, safety, dashboards, new design, photo, video and browser camera analysis |
| **Built, proven only with stand-ins** | Live camera (recorded video), HTTP camera (local stream), Supabase storage (stand-in server) |
| **Partly working** | Gloves (more than half of the cases are not reported) and eye protection (one alert in five is wrong), dark scenes, continuous CCTV on the free server |
| **Needs you** | Permanent storage, a real camera, a check of the live site after signing in |
| **Not built** | ONVIF discovery, boots alerts, harness, fall, fire and vehicle detection, SMS, payment and bank links |

## 1. Audit
The earlier version had a sound safety part, but construction records lived in one private JSON file per user: no sharing, no roles, last save wins.
Old-looking pages sat beside new ones. Both problems needed new foundations rather than repairs.

## 2. AI architecture
A detector (YOLO11n, ONNX Runtime) finds people and equipment. A second network trained for this project looks at each person again, helmet and goggles from the head alone.
A calibrated rule decides: present, missing or uncertain. Live cameras, photos and videos use the same code. In video and live view an item must be missing in
several frames in a row before a violation is confirmed. Every finding waits for a person to review it.

## 3. Training
Two new trainings of the detector (25 and 24 epochs) did not beat it and were rejected. Five trainings of the second network followed on 11 December. The fourth is in use as `ppe-5`.

## 4. Data sources and licences
Construction-PPE (AGPL-3.0) and three Roboflow sets (CC BY 4.0). **One of them, `vg-ppe`, contains watermarked stock photos**, so its licence may not hold. It was
used for the rejected `ppe-3`, for calibration and for tests, not for a network in use. The Ultralytics library and Construction-PPE are AGPL-3.0: get legal advice or a commercial licence before selling a closed product.

## 5. Independent measurements (`ppe-5`, before in brackets)

| Missing item | Precision | Recall | F1 |
|---|---|---|---|
| Helmet | .95 (.87) | .75 (.85) | .83 (.86) |
| Vest | 1.0 (1.0) | .71 (.70) | .83 (.82) |
| Gloves | .96 (.62) | .41 (.76) | .58 (.68) |
| Eye protection | .79 (.44) | .73 (.95) | .76 (.61) |
| Boots | no alerts | | |

141 pictures, 236 people. Far fewer false alarms, but more real cases are left as "uncertain". Second test set, CCTV frames, difficult light, confusion matrix and mistakes: [AI_MODEL_DOCUMENTATION.md](AI_MODEL_DOCUMENTATION.md).

## 6. Cameras
Live cameras, photos and videos are the three tabs of Safety Monitoring. With a recorded video in place of the webcam, boxes followed the people and repeated detections became one record.
**No physical webcam, phone or CCTV camera has been tried.**

## 7. Authentication
New sign-in, guided sign-up with optional questions, password reset, invitations. Sessions can be ended everywhere.

## 8. Email verification
Since 11 December the live site uses Firebase for sign-up and password reset emails, which reach any address ([FIREBASE_MIGRATION.md](FIREBASE_MIGRATION.md)). Invitations still go through Resend.
With `AUTH_PROVIDER=local` sign-up and reset return to Resend, as described here:
Sending goes through Resend. Codes, wrong codes, expiry, new codes, resets and refusals were tested against a stand-in that answers like Resend,
and the live site now sends through the real service. The owner has completed a live sign-up and a live password reset with emailed codes. **No outside recipient has received one yet:** that needs Brevo or a verified domain ([EMAIL_SETUP.md](EMAIL_SETUP.md)). Until a domain is verified, only the owner's Resend address can receive one: [EMAIL_SETUP.md](EMAIL_SETUP.md).

## 9. Modules
Projects, tasks with dependencies, board, timeline and milestones, calendar, site diary, materials and purchasing, finance, sales, customers, contractors, workforce
and attendance, audits, inspections, violations, cameras, documents, reports, people and roles, activity log, notifications, search.

## 10. Finance
Quotation to invoice to part payment, and expense to approval to payment, were followed through and the figures matched. Overpayment is refused. The app records payments; it never moves money.

## 11. Customers and contractors
Winning a lead creates customer and project. Clients see only shared progress, documents and their own invoices. Contractors see only their own work and payments.

## 12. Workforce and audits
Employees, certificates with expiry, assignments, one-page attendance. Audits with findings, fixes and verification by someone allowed to verify.

## 13. Business logic
Totals are always computed from records. Stock cannot go below zero. Work goes only to people who can open it. Steps out of order are refused.

## 14. Security
Every route was called without sign-in and by a stranger from another organisation: nothing was returned or changed. Every role was tried against every record type.
No known vulnerabilities in the packages, no secrets in new files. An outside penetration test has not been done.

## 15. Design
One design language on every page, ten role dashboards, checked at phone, tablet and desktop width. Not checked in Safari or Firefox, or with a screen reader.

## 16. Performance
Main script 107 kB instead of 287 kB. With thousands of records, pages need at most 9 queries and 25 ms locally. Live, the distance between server (Ohio) and database (Asia) will dominate.

## 17. Bugs fixed
Comments and attachments never saved; work could go to people without access; selection boxes could not be searched by keyboard; invoices did not take over quotation lines;
finished tasks shown as late; amounts cut off on phones. The full list is in [TESTING_REPORT.md](TESTING_REPORT.md).

## 18. Limitations
The detector makes mistakes and must be reviewed by people. The API runs as one process, so it is not ready for heavy load. Continuous CCTV needs a stronger server that is always on. Sign-up tells a visitor when an address already has an account; password recovery does not.

## 19. Settings
Names and meaning: [ENVIRONMENT_VARIABLES.md](ENVIRONMENT_VARIABLES.md). Email needs `RESEND_API_KEY`, `EMAIL_FROM_ADDRESS` and `EMAIL_PROVIDER=resend`.

## 20. Dependencies and model files
`requirements.txt`, `frontend/package.json` (the unused chart library was removed). Model: `ppe.onnx`, `checker.onnx` and `ppe.json` in `backend/app/models/weights/`. Rejected models: `ml/candidates/`.

## 21. Run it locally
[SETUP.md](SETUP.md). `scripts/sample_data.py` creates an invented company with one account per role.

## 22. Still to do
1. Sign in on the live site and try a photo, a video and a real webcam.
2. Set the Supabase service key with `STORAGE_PROVIDER`, or evidence is lost when Render restarts. Set `CAMERA_CREDENTIALS_KEY`.
3. Try one real CCTV camera, and measure the model on pictures from your own site.
4. Verify a domain at Resend, so that invitations reach everyone.
5. Decide on the Ultralytics licence.
6. Consider moving the API to Singapore, next to the database.
