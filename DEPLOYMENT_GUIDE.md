# Deployment

Web app on Vercel, API on Render, PostgreSQL and private files on Supabase. Secrets are entered in the dashboards only, never in the repository.

## 1. Database and files (Supabase)

1. Create or restore a project. Under **Connect**, copy the **Session pooler** address: it goes into `DATABASE_URL`.
2. When the API starts it creates missing tables and brings older ones up to date (`backend/app/core/migrate.py`): it adds columns, relaxes unused required ones and switches on row level security. It never deletes a table, column or row. `supabase_schema.sql` belongs to an older design: do not run it.
3. Copy the project URL and the **service role** key for `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`. The API creates the private bucket `safesite-private` itself.
4. The free plan limits files to 50 MB: set `MAX_VIDEO_MB=50` there.
5. If the older `buildsmart-documents` bucket exists and is public, make it private. Anyone with a link can open its files.

## 2. API (Render web service)

| Setting | Value |
|---|---|
| Root directory | empty (repository root) |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn backend.main:app --host 0.0.0.0 --port $PORT` |
| Health check path | `/health` |
| Python | 3.12, from `.python-version` |
| Instances | one |

Run **one process**: camera monitoring, background analysis and rate limits live in memory. Do not add `--workers`.

Required variables: `SECRET_KEY`, `DATABASE_URL`, `CORS_ORIGINS`, `APP_URL`, `EMAIL_PROVIDER`, `EMAIL_FROM_ADDRESS` and the provider's key,
`STORAGE_PROVIDER=supabase`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `CAMERA_CREDENTIALS_KEY`. See [ENVIRONMENT_VARIABLES.md](ENVIRONMENT_VARIABLES.md).

Measured memory is about 215 MB at peak, so 512 MB is enough. On the free plan the service sleeps after 15 minutes: the first
visit then takes up to a minute, and network cameras are not watched while it sleeps. Monitoring around the clock needs a paid instance.

## 3. Email

Render's free plan blocks SMTP, so use Brevo or Resend. Verify the sender address there first, or messages are rejected.
Without email nobody can sign up, because every account needs its code.
Step by step, with and without your own domain: [EMAIL_SETUP.md](EMAIL_SETUP.md).

## 4. Web app (Vercel)

| Setting | Value |
|---|---|
| Root directory | `frontend` |
| Framework | Vite |
| Build command / output | `npm run build` / `dist` |
| Production branch | `main` |
| `VITE_API_URL` | `https://<render service>.onrender.com/api` |

Redeploy after changing `VITE_API_URL`. Pages use `#/` addresses, so no rewrite rules are needed.

## 5. Check the result

1. `https://<api>/health` answers `{"status":"ok"}`, and `/health/ready` confirms the database.
2. Sign up with a real address. The code must arrive by email.
3. Register a project, upload a photo, open the finding and its picture.
4. Redeploy the API and open the same picture again. If it is gone, `STORAGE_PROVIDER` is still `local`.
5. Open the site on a phone and allow the camera.

## If something fails

| Symptom | Cause |
|---|---|
| API stops at start: "SECRET_KEY must be set" | Missing, or shorter than 24 characters |
| `/health` works, `/health/ready` fails | `DATABASE_URL` is wrong or the Supabase project is paused |
| Browser reports CORS, or the page says its address is not allowed | `CORS_ORIGINS` differs from the site's address (check https and no trailing slash). For the separate address of each Vercel deployment set `CORS_ORIGIN_REGEX` |
| "This server isn't set up to send email" | The server log names the missing variables |
| "This site is still testing its email" | `EMAIL_FROM_ADDRESS` is Resend's testing sender. Switch to Brevo or verify a domain: [EMAIL_SETUP.md](EMAIL_SETUP.md) |
| No email arrives | Sender not verified, wrong key, or SMTP on Render's free plan. See the API log |
| "Stored camera credentials cannot be decrypted" | `CAMERA_CREDENTIALS_KEY` or `SECRET_KEY` changed. Enter the camera address again |

## Going back

Both dashboards can redeploy an earlier version with one click. New tables do not affect older versions of the API.
