#!/bin/sh
# Local backend on an isolated SQLite database. Verification codes are printed in this
# terminal instead of being emailed, unless scripts/use-resend.sh has set up real email.
# backend/.env is ignored for every value set here.
cd "$(dirname "$0")/.." || exit 1
mkdir -p .local
export APP_ENV=development
export DATABASE_URL="${DEV_DATABASE_URL:-sqlite:///$PWD/.local/dev.db}"
export UPLOAD_DIR="$PWD/.local/uploads" STORAGE_PROVIDER=local
export EMAIL_PROVIDER=console APP_URL=http://localhost:3000 CORS_ORIGINS=http://localhost:3000,http://localhost:4173
if [ -f .local/email.env ]; then set -a; . ./.local/email.env; set +a; fi
export SUPABASE_URL= SUPABASE_SERVICE_ROLE_KEY=
export SECRET_KEY="${DEV_SECRET_KEY:-local-development-only-not-a-secret-0123456789}"
export ALLOW_PRIVATE_CAMERA_HOSTS=true   # cameras on your own network, and the test stream
exec venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
