#!/bin/sh
# Try the Firebase version on this computer with a real Firebase project. Nothing is sent to GitHub, Vercel or Render.
#   sh scripts/firebase-local.sh setup   asks for the key file and the web API key, keeps them in .local (never in git)
#   sh scripts/firebase-local.sh check   reads your Firebase settings and says what is missing, changes nothing
#   sh scripts/firebase-local.sh api     starts the API on port 8001
#   sh scripts/firebase-local.sh web     starts the web app on port 3100
#   sh scripts/firebase-local.sh off     deletes the copied keys
set -e
cd "$(dirname "$0")/.."
K=.local/firebase
check() { venv/bin/python scripts/firebase-check.py $K http://localhost:3100/; }
echo "Folder: $PWD"
case "${1:-}" in
setup)
  [ -x venv/bin/python ] || { echo "venv is missing in this folder."; exit 1; }
  mkdir -p $K && chmod 700 $K && umask 077
  printf 'Press Enter to use the newest Firebase key in Downloads, or give the path of the file.\nKey file: '; IFS= read -r file
  file=$(printf '%s' "$file" | sed "s/^ *['\"]*//; s/['\"]* *\$//; s/\\\\//g")
  [ -n "$file" ] || file=$(ls -t "$HOME"/Downloads/*firebase-adminsdk*.json 2>/dev/null | head -1)
  [ -f "$file" ] || { echo "No key file found. In Firebase: Project settings, Service accounts, Generate new private key."; exit 1; }
  echo "Using: $(basename "$file")"
  venv/bin/python -c 'import json,sys
try:
    a = json.load(open(sys.argv[1])); assert a["type"] == "service_account" and "PRIVATE KEY" in a["private_key"]
except Exception: sys.exit("This is not the private key file from Firebase (Project settings, Service accounts).")
print("Project:", a["project_id"])' "$file"
  cp "$file" $K/account.json
  printf 'Web API key (it stays hidden while you paste): '; stty -echo; IFS= read -r key; stty echo; echo
  [ -n "$key" ] || { echo "No key entered."; exit 1; }
  printf '%s' "$key" | tr -d " \"',\r\t" > $K/web-key
  chmod 600 $K/account.json $K/web-key
  echo "Saved in $K on this computer only. You can delete the downloaded file."; echo; check;;
check)
  [ -f $K/web-key ] || { echo "Run setup first."; exit 1; }
  check;;
api)
  [ -f $K/account.json ] || { echo "Run setup first."; exit 1; }
  # This server removes Firebase accounts it does not know. On the live site's project those would be real people.
  [ "${SEPARATE_TEST_PROJECT:-}" = yes ] || { echo "Stopped: never run this with the Firebase project of the live site, it would delete people's accounts."
    echo "With keys of a separate test project: SEPARATE_TEST_PROJECT=yes sh scripts/firebase-local.sh api"; exit 1; }
  [ -f $K/secret ] || (umask 077; venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(48))' > $K/secret)
  export AUTH_PROVIDER=firebase FIREBASE_SERVICE_ACCOUNT_JSON="$(cat $K/account.json)" FIREBASE_WEB_API_KEY="$(cat $K/web-key)" \
    DATABASE_URL="sqlite:///$PWD/$K/app.db" UPLOAD_DIR="$PWD/$K/uploads" STORAGE_PROVIDER=local APP_ENV=development SECRET_KEY="$(cat $K/secret)" \
    APP_URL=http://localhost:3100 CORS_ORIGINS=http://localhost:3100 CORS_ORIGIN_REGEX= EMAIL_PROVIDER= SUPABASE_URL= SUPABASE_SERVICE_ROLE_KEY=
  unset FIREBASE_AUTH_EMULATOR_HOST
  exec venv/bin/python -m uvicorn backend.main:app --port 8001;;
web) cd frontend && VITE_API_URL=http://localhost:8001 exec npx vite --port 3100 --strictPort;;
off) rm -rf $K/account.json $K/web-key; echo "The copied keys were deleted.";;
*) sed -n '2,8p' "$0";;
esac
