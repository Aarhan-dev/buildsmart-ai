# Moving accounts to Firebase Authentication

Status: **live since 11 December 2026, 13:23 UTC**, with version `d721e75`; part of the complete platform since `c4d6be7`. Going back: section 10.
To keep someone out, disable them under Authentication > Users in the Firebase console, do not delete them: someone who was deleted there gets their account back with a password reset.

## 1. How accounts work today

| Topic | Today | Where |
|---|---|---|
| Sign-up | Name, email and password are held in the browser. A 6-digit code is emailed. The account is created when the code is right. | `backend/app/api/auth.py` |
| Codes | Random, stored only as a keyed hash, valid 10 minutes, 5 guesses, 1 a minute, 5 an hour per address, 20 an hour per network. | `otp_service.py`, table `email_verifications` |
| Sign-in | Email and password, checked against a bcrypt hash in `users.password_hash`. Limits: 10 tries per address and 60 per network in 15 minutes. | `auth.py` |
| Session | One signed token (HS256), valid 7 days, kept in the browser's local storage. It holds the user number; the role inside it is never used for a decision. **There are no refresh tokens.** | `security.py` |
| Ending sessions | A password change, a reset or "Sign out other devices" refuses every older token. **Plain "Sign out" only removed the token from the browser**: a copied token stayed valid for up to 7 days. | table `user_security` |
| Password reset | A code by email, same limits. The answer is the same for every address. | table `password_resets` |
| Invitations | A row per project with address, role, work zones and a 14-day limit. It is matched to the person by their *confirmed* address, used once, and can be withdrawn. The email is only a notice and holds no secret. | `projects.py`, table `project_invites` |
| Roles | Per project, in `project_members`. Every route asks the server what the person may do. | `permissions.py` |
| Browser and server | The Vercel site calls the Render API with the token in a header. No cookies. | `frontend/src/services/api.ts` |

Two things matter for the move:

- Everything a person owns or did (projects, roles, violations, inspections, activity) points at the number in `users.id`. Nothing points at the password or at the way someone signs in.
- Organisations, and the employee, engineer and client roles, exist only in the redesigned version on `feat/construction-platform`, which is not live. The live site has projects and project roles.

## 2. The new design

Firebase takes over three things: **checking passwords, confirming addresses and sending those two kinds of email**. SafeSite 360 keeps accounts, roles, permissions, invitations, activity and sessions.

```
Browser ──> SafeSite API ──> Firebase: is this password right?
                         <── signed ID token
             the Admin SDK checks the token's signature, project and expiry
             Firebase UID ──> user_identities ──> the existing users.id
Browser <── the same SafeSite session as today ──> roles are checked as today
```

| Decision | Why |
|---|---|
| The browser talks only to our API, not to Firebase | No Firebase settings, library or key in the web app. Our own limits stay in force. An account cannot be made around them. |
| After Firebase says yes, the API hands out today's session | Every route, role and "sign out everywhere" works unchanged. Suspending someone works at once, not after Firebase's hour. |
| The link between a Firebase UID and an account is its own table | `users` is not changed. No existing table is altered. |
| The emails open Firebase's page, and its **Continue** button opens SafeSite 360 with a secret that only the email held | Firebase refuses to change where the links lead (section 5). This is its [documented way back](https://firebase.google.com/docs/auth/admin/email-action-links). |
| Confirming an address needs the link **and** the password chosen at sign-up | Otherwise someone could sign up with your address and their password, and wait for you to click. |
| Only the server makes a link between accounts | A Firebase account that the server did not create is never adopted, whatever address it carries. |
| The page asks the server which method is on | Going live and going back are one setting on Render. Vercel needs no new build. |

### What changes and what stays

| Changes | Stays as it is |
|---|---|
| Sign-up, confirming an address, sign-in, password reset and password change, only while `AUTH_PROVIDER=firebase` | `users` and every number in it |
| "Sign out" now also ends the session on the server, with either method | Project members, roles, permissions, work zones |
| Three new tables | Invitations: role, time limit, single use |
| An invitation can be copied as a message and sent by hand | Activity log, projects, violations, files, cameras, reports |
| | Resend, Brevo and the code-based sign-up: all still there |

## 3. Accounts that already exist

Firebase *can* import bcrypt hashes ([documentation](https://firebase.google.com/docs/auth/admin/import-users)), but there is no need to send them anywhere:

1. Someone signs in with the address and password they already have.
2. The API checks the password against the existing hash.
3. If it is right, it creates the Firebase account with that password and stores the link. From then on Firebase checks the password.
4. Someone who has forgotten the password asks for a reset. The API creates the Firebase account at that moment and Firebase sends the link.

Nobody has to do anything, no account is made twice, and the user number, projects and roles stay the same. The old hash is **kept and kept up to date**, so going back locks nobody out.

## 4. Database

Three new tables, created automatically at the first start. Nothing is altered or removed.

| Table | Content |
|---|---|
| `user_identities` | user number, provider, Firebase UID (unique), when linked, whether Firebase still needs the newest password |
| `mail_links` | a fingerprint of the secret in each email, whose it is, confirm or reset, until when (3 days) |
| `ended_sessions` | a fingerprint of each signed-out token until it would have expired |

## 5. What you need to do in the Firebase console

Use a **new project for SafeSite 360 only**: the API removes Firebase accounts that carry the address of one of its people but were not made by it.

1. [console.firebase.google.com](https://console.firebase.google.com) > **Create a project**. Google Analytics is not needed. Leave it on the free **Spark** plan.
2. **Project settings > General**: set **Public-facing name** to `SafeSite 360` and choose a support email. The emails use this name.
3. **Authentication > Get started > Sign-in method**: switch on **Email/Password**. Leave "Email link" off.
4. **Authentication > Settings > User actions**: keep **Email enumeration protection** on. If **Enable create (sign-up)** is shown, switch it off: only the server creates accounts.
5. **Authentication > Settings > Password policy**, if shown: minimum length 8.
6. **Authentication > Templates**: the sender name can be `SafeSite 360`. **Leave the action URL alone.** Google refuses to change it on this project, both in the console and through its API (`EMAIL_TEMPLATE_UPDATE_NOT_ALLOWED`, tried on 11 December 2026). Other developers report the same, also for https addresses ([report](https://github.com/firebase/firebase-tools/issues/10188)). The design does not need it.
7. **Authentication > Settings > Authorized domains**: add `buildsmart-ai-wine.vercel.app` **before going live**. Without it Firebase refuses to send any email. `localhost` is already there.
8. **Project settings > General > Your apps > Web (`</>`)**: register an app without Hosting, then copy **apiKey**.
9. **Project settings > Service accounts > Generate new private key**. This file is a **secret**: do not put it in GitHub, Vercel or a chat.

## 6. Settings

On Render only. Vercel needs none.

| Name | Value | Secret |
|---|---|---|
| `AUTH_PROVIDER` | `firebase`; `local` or empty is today's method | no |
| `FIREBASE_SERVICE_ACCOUNT_JSON` | the whole content of the file from step 9 | **yes** |
| `FIREBASE_WEB_API_KEY` | the apiKey from step 8 | no, but keep it on the server |
| `APP_URL` | already set | no |

The API refuses to start if `AUTH_PROVIDER=firebase` and one of these is missing or damaged. Render then keeps the previous version running. `FIREBASE_AUTH_EMULATOR_HOST` is for tests and is refused in production, because the test tool's tokens are not signed.

## 7. Invitations

**Firebase does not replace invitation emails.** It sends only its own fixed kinds of message. Invitations still go through the email provider (`EMAIL_PROVIDER`), with the same limits as today: Resend's testing sender reaches only your own address.

What works without a domain:

- **Copy invitation**: after inviting, or later from the list, the manager copies a ready message and sends it by WhatsApp or their own email. It holds no secret. The role, the 14 days and the single use are enforced by the server, and only someone who has confirmed the invited address can accept.
- **Brevo**: already in the code. It needs a confirmed sender address and a key, see `EMAIL_SETUP.md`.

## 8. Cost and limits

From [Firebase's limits](https://firebase.google.com/docs/auth/limits) on the free plan, read on 11 December 2026. Google can change them.

| | Free (Spark) | Paid (Blaze) |
|---|---|---|
| Confirmation emails | 1,000 a day | 100,000 a day |
| Password-reset emails | 150 a day | 10,000 a day |

Email and password sign-in costs nothing on the free plan at this size. No card is needed. Google's pages give two different figures for how many people may be active (50,000 a month, or 3,000 a day after the optional Identity Platform upgrade), so check the console if you get near either.

## 9. Known limits

- The emails come from a `firebaseapp.com` address and may land in spam more often than mail from your own domain.
- Firebase lets you edit the subject and sender name of the confirmation email, but not its text.
- All sign-ins reach Firebase from Render's address. If Google ever limits that address, people see "try again later". Our own limits make that unlikely but not impossible.
- Firebase's page does not tell us that a password was changed. While a reset email is open (up to 3 days), the API asks once a minute when that person uses the site, and ends their other sessions. If they were offline, it happens at their next request.
- Firebase's reset page accepts 6 characters unless the password policy (section 5, step 5) is set.
- If a mail scanner opens the confirmation link first, Firebase's page says the link was used. Asking for a password reset then confirms the address as well.
- If Firebase is down, nobody can sign in. People who are signed in are not affected.
- `firebase-admin` brings large libraries: the server installation grows by some 100 MB.

## 10. Going live, and going back

All steps were done on 11 December 2026. In step 4 both addresses were run by Google.

1. You set up Firebase (section 5) and approve.
2. The branch goes to `main` with `AUTH_PROVIDER` not set. Nothing changes for anyone.
3. You add the live address to the authorized domains (section 5, step 7), then the two Firebase settings and `AUTH_PROVIDER=firebase` on Render.
4. Test with two outside addresses at two different providers.

**Going back:** set `AUTH_PROVIDER=local` on Render and deploy. Everyone keeps their account, projects, roles and *current* password, including people who signed up or changed it while Firebase was on. No data has to be restored. Sign-up is then limited to what the email provider can reach.

## 11. Trying it on this computer first

**Only with a Firebase project that no live site uses.** The API removes Firebase accounts it does not know, so a local copy on the live project would delete the accounts of real people. Since 11 December 2026 the live site uses `safesite360-f64a6`, so a new trial needs a project of its own. The steps below were done before that.

1. Do section 5. The live address in step 7 is not needed yet.
2. `sh scripts/firebase-local.sh setup`. It ends with a check of your Firebase settings; repeat it with `check`. Then `api` in one window and `web` in another.
3. Open http://localhost:3100 on this computer and sign up.
4. Open the link in the email **on this computer**. Firebase's page confirms the address. Press **Continue** and enter the sign-up password.
5. Try "Forgot your password?" the same way. Then repeat with an address at another provider.

## 12. Test results (11 December 2026)

"Test tool" is [Google's Authentication emulator](https://firebase.google.com/docs/emulator-suite/connect_auth). It behaves like Firebase but sends no email.

| What | Result |
|---|---|
| All tests of the live version, today's method, plus the Firebase tests | 131 passed |
| The same suite with every account on Firebase: roles, projects, cameras, violations, inspections, files | 86 passed, 45 about emailed codes skipped |
| A copy of the redesigned version, **before** the Continue button was added (organisations, employee, engineer and client roles) | 157 passed with today's method, 110 with Firebase accounts |
| Browser: project, invitation, sign-out, broken link | passed |
| Browser, with the Continue button: sign-up, wrong password, confirmation, reset, sign-in with the new password | passed |
| Browser: back to today's method on the same database | passed; the password chosen while Firebase was on still works |
| Google's real service with an invalid key | refused and reported as a setup fault |

Points from the request: new sign-up, confirmation, confirmed and unconfirmed sign-in, reset, expired and invalid links, duplicate sign-up, existing accounts, roles, projects, organisations, invitations, sign-out and unauthorised requests are covered. Forged, unsigned, expired and foreign-project tokens are refused.

**Real project:** the settings check passes. A real confirmation email reached a Gmail-hosted college address, and its link, the Continue button and the password completed the sign-up. A real reset email to the same address worked as well: the new password signed the person in, and the earlier session was refused. A second sign-up, with a gmail.com address, arrived in the inbox and was completed.

**Live site, 11 December 2026:** the three tables were created on PostgreSQL. An existing account signed in with its old password, moved to Firebase and kept its projects. A new person signed up with the emailed link, pressed Continue and entered the password. The server log shows no errors. A password reset was tested with real emails on the local copy only, not on the live site.

**Not tested, by the owner's decision (11 December 2026):** delivery to a provider other than Google, such as Outlook or Yahoo.

**Not proven yet:** how long real links stay valid. The expired-link message was tested with Firebase's answer put in by hand, because the test tool's links do not expire.

To run them: `npx firebase-tools emulators:start --only auth --project demo-safesite`, then `pytest backend/tests`, and once more with `TEST_AUTH=firebase`.

## 13. Still to do for the redesigned version

The server part fits with three small edits. Before it can use links, its own sign-up page needs the link pages too, and the organisation details entered at sign-up have to be kept until the address is confirmed. Joining by an invitation link already works there without an extra email.
