"""Reads the settings of your Firebase project and says what is right and what is missing.

Changes nothing and prints no key. Started by scripts/firebase-local.sh.
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

import google.auth.transport.requests
from google.auth.exceptions import GoogleAuthError
from google.oauth2 import service_account

import certifi
import ssl

API = "https://identitytoolkit.googleapis.com"
TLS = ssl.create_default_context(cafile=certifi.where())
problems = 0


def show(ok, text, fix=""):
    """ok: True, False (must be fixed) or None (worth knowing)."""
    global problems
    problems += ok is False
    print(f"  [{'ok' if ok else 'note' if ok is None else 'FIX'}] {text}" + (f"\n        {fix}" if fix and not ok else ""))


def get(path, headers):
    try:
        with urllib.request.urlopen(urllib.request.Request(API + path, headers=headers), timeout=20, context=TLS) as answer:
            return json.load(answer), None
    except urllib.error.HTTPError as e:
        try:
            error = json.load(e)["error"]
            return None, f"{e.code} {error.get('status') or ''} {str(error.get('message', '')).split('.')[0].split(' key=')[0][:120]}"
        except (ValueError, KeyError, TypeError):
            return None, str(e.code)
    except OSError as e:
        return None, f"no connection ({type(e).__name__})"


def report(config, project_number, action_url):
    email = config.get("signIn", {}).get("email", {})
    show(bool(email.get("enabled")), "Email/Password sign-in is on", "Authentication > Sign-in method > Email/Password > Enable > Save")
    if email.get("enabled"):
        show(True if email.get("passwordRequired", False) else None, "A password is always needed (Email link sign-in is off)",
             "Email link sign-in is on. Not used here: switch it off in the same place.")
    number = str(config.get("name", "")).split("/")[1:2]
    if project_number and number and number[0].isdigit():
        show(number[0] == project_number, "The web API key belongs to the same project as the key file",
             "The two keys come from different projects. Run setup again with both from one project.")
    sending = config.get("notification", {}).get("sendEmail", {})
    target = sending.get("callbackUri", "")
    place = urllib.parse.urlsplit(target)
    if not target or place.path == "/__/auth/action":
        show(True, "The emails open Firebase's own page, and its Continue button opens our site")
        host = urllib.parse.urlsplit(action_url).hostname
        show(host in config.get("authorizedDomains", []), f"Firebase may send people back to {host}",
             f"Authentication > Settings > Authorized domains > Add domain: {host}")
    else:
        show(place.netloc == urllib.parse.urlsplit(action_url).netloc or place.scheme == "https", f"The emails link to {target}",
             f"This is neither {action_url} nor an https address.")
    policy = (config.get("passwordPolicyConfig", {}).get("passwordPolicyVersions") or [{}])[0].get("customStrengthOptions", {})
    enforced = config.get("passwordPolicyConfig", {}).get("passwordPolicyEnforcementState") == "ENFORCE"
    show(True if enforced and int(policy.get("minPasswordLength", 6)) >= 8 else None, "New passwords need at least 8 characters",
         "Firebase's reset page accepts 6 characters, SafeSite asks for 8.\n"
         "        Authentication > Settings > Password policy > Require enforcement, minimum length 8.")
    off = config.get("client", {}).get("permissions", {}).get("disabledUserSignup")
    show(True if off else None, "Only our server can create accounts",
         "Anyone with the web API key could create Firebase accounts. SafeSite never accepts those.\n"
         "        If Authentication > Settings > User actions shows 'Enable create (sign-up)', switch it off.")
    privacy = config.get("emailPrivacyConfig", {}).get("enableImprovedEmailPrivacy")
    show(True if privacy else None, "Firebase does not reveal which addresses have an account",
         "Authentication > Settings > User actions > Email enumeration protection: switch it on.")


def main(folder, action_url):
    account = json.load(open(f"{folder}/account.json"))
    key = open(f"{folder}/web-key").read().strip()
    print(f"Firebase project: {account['project_id']}")
    info, error = get("/v1/projects", {"X-Goog-Api-Key": key})
    show(bool(info), "The web API key works", f"Google says: {error}. Copy apiKey again: Project settings > General > Your apps")
    credentials = service_account.Credentials.from_service_account_info(account, scopes=["https://www.googleapis.com/auth/identitytoolkit"])
    try:
        credentials.refresh(google.auth.transport.requests.Request())
    except (GoogleAuthError, ValueError, OSError) as e:
        show(False, "The private key file works",
             f"Google refused it ({type(e).__name__}). Check the connection and the Mac's clock, or make a new one in Project settings > Service accounts.")
    else:
        show(True, "The private key file works")
        config, error = get(f"/admin/v2/projects/{account['project_id']}/config", {"Authorization": f"Bearer {credentials.token}"})
        if config is None:
            show(False, "The project's sign-in settings can be read",
                 f"Google says: {error}. If you have not opened Authentication yet: Authentication > Get started.")
        else:
            report(config, str((info or {}).get("projectId", "")), action_url)
    print("Ready to start." if not problems else f"{problems} thing(s) to fix, then run the check again.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
