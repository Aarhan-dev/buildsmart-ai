# Environment variables

Templates: `backend/.env.example`, `frontend/.env.example`. Never commit real values.

## API (Render, or `backend/.env` locally)

| Name | Needed | Meaning |
|---|---|---|
| `DATABASE_URL` | always | PostgreSQL address. With Supabase use the **Session pooler** string. SQLite works locally. |
| `SECRET_KEY` | production | At least 24 random characters. Signs sessions and protects codes. The API refuses to start in production without it. Changing it signs everyone out. |
| `APP_ENV` | production | `production` or `development`. On Render it defaults to `production`. |
| `CORS_ORIGINS` | production | Web app address(es), comma separated, no trailing slash. |
| `CORS_ORIGIN_REGEX` | optional | Pattern for further allowed addresses, matched against the whole address. Vercel gives every deployment its own address; without this only the ones in `CORS_ORIGINS` can sign in. |
| `APP_URL` | production | Web app address used in emails. |
| `EMAIL_PROVIDER` | production | `brevo`, `resend`, `smtp`, or `console` (development only, refused in production). |
| `EMAIL_FROM_ADDRESS` | production | Sender address verified with the provider. With Resend and no domain: `onboarding@resend.dev`, which only reaches your own Resend address. With Brevo any address you confirmed there, and everyone can be reached. See [EMAIL_SETUP.md](EMAIL_SETUP.md). |
| `EMAIL_FROM_NAME` | no | Default `SafeSite 360`. |
| `BREVO_API_KEY` / `RESEND_API_KEY` | with that provider | Server only, never in Vercel. A Resend key needs permission to send, nothing more. |
| `RESEND_API_URL`, `BREVO_API_URL` | no | Only for tests against a stand-in. Leave it unset. |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_SECURITY`, `SMTP_USERNAME`, `SMTP_PASSWORD` | with `smtp` | Security is `starttls`, `ssl` or `none`. Render's free plan blocks SMTP ports: use Brevo or Resend there. |
| `STORAGE_PROVIDER` | production | `supabase` or `local`. Render's disk is wiped on every deploy, so `local` loses evidence there. |
| `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` | with `supabase` | The service key stays on the server. Never put it in the web app. |
| `SUPABASE_PRIVATE_BUCKET` | no | Default `safesite-private`. Must be a private bucket; created on first use if missing. |
| `SUPABASE_STORAGE_BUCKET` | no | Document bucket of earlier versions, only read. |
| `CAMERA_CREDENTIALS_KEY` | recommended | Encrypts stored camera addresses. Without it the key is derived from `SECRET_KEY`, and changing that makes saved cameras unreadable. |
| `ALLOW_PRIVATE_CAMERA_HOSTS` | no | `true` lets the API open cameras on private addresses. Only when it runs on the site network or a trusted VPN. |
| `MAX_CCTV_WORKERS` | no | Network cameras monitored at once, default 4. |
| `MAX_IMAGE_MB`, `MAX_VIDEO_MB`, `MAX_DOCUMENT_MB`, `MAX_VIDEO_MINUTES` | no | Upload limits: 15, 300, 50, 30. |
| `OTP_EXPIRY_SECONDS`, `OTP_RESEND_COOLDOWN_SECONDS`, `OTP_MAX_ATTEMPTS`, `OTP_MAX_SENDS_PER_HOUR`, `OTP_MAX_SENDS_PER_IP_PER_HOUR` | no | Code policy: 600, 60, 5, 5, 20. |
| `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_CONNECT_TIMEOUT` | no | 5, 5, 10 seconds. |
| `UPLOAD_DIR` | no | Folder for local files. |

Create a secret:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

## Web app (Vercel, or `frontend/.env.local`)

| Name | Needed | Meaning |
|---|---|---|
| `VITE_API_URL` | production | API address, with or without `/api`. Built into the page, so redeploy after a change. Leave empty locally. |

`VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` are no longer used and can be removed.

## Accounts with Firebase (optional)

Only on the API. See [FIREBASE_MIGRATION.md](FIREBASE_MIGRATION.md).

| Name | Needed | Meaning |
|---|---|---|
| `AUTH_PROVIDER` | no | `local` (default) or `firebase` |
| `FIREBASE_SERVICE_ACCOUNT_JSON` | with `firebase` | Whole content of the private key file. **Secret** |
| `FIREBASE_WEB_API_KEY` | with `firebase` | The apiKey of the web app in Firebase |
