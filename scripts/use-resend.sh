#!/bin/sh
# Sends real emails from the local app through Resend. The key is typed hidden and stored only
# in .local/email.env, which git ignores. "scripts/use-resend.sh off" goes back to the log.
cd "$(dirname "$0")/.." || exit 1
mkdir -p .local
if [ "$1" = off ]; then rm -f .local/email.env; echo "Real email is off. Restart the backend."; exit; fi
trap 'stty echo 2>/dev/null' EXIT INT TERM
printf "Resend API key (starts with re_, not shown while typing): "
stty -echo; read -r key; stty echo; echo
case "$key" in re_*) ;; *) echo "That is not a Resend key. Nothing was saved."; exit 1 ;; esac
case "$key" in *[!A-Za-z0-9_-]*) echo "The key contains unexpected characters. Nothing was saved."; exit 1 ;; esac
printf "Sender address [onboarding@resend.dev]: "
read -r from; from=${from:-onboarding@resend.dev}
case "$from" in *[!A-Za-z0-9._+@-]*|*@*@*) echo "That is not a plain email address. Nothing was saved."; exit 1 ;; *@*.*) ;; *) echo "That is not an email address. Nothing was saved."; exit 1 ;; esac
umask 077; rm -f .local/email.env
printf 'EMAIL_PROVIDER=resend\nEMAIL_FROM_ADDRESS=%s\nRESEND_API_KEY=%s\n' "$from" "$key" > .local/email.env
echo "Saved on this computer. Restart the backend, then sign up at http://localhost:3000/#/signup"
[ "$from" = onboarding@resend.dev ] && echo "Use the email address of your Resend account: the testing sender reaches no other."
exit 0
