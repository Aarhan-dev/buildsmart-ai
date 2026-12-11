"""
Firebase Authentication, seen from the server.

Passwords are checked by Firebase, addresses are confirmed by Firebase, and Firebase sends those two
kinds of email. Who someone is here, and what they may do, stays in our own database.

  Admin SDK (service account): create and change accounts, check the signature of ID tokens.
  REST (web API key): check a password, send an email, use the code from a link.
                      https://firebase.google.com/docs/reference/rest/auth
"""
import json
import logging
import os
import threading
import urllib.error
import urllib.request

from backend.app.core.config import settings
from backend.app.services.email_service import TLS

logger = logging.getLogger("buildsmart.firebase")

TRY_LATER = "Accounts are temporarily unavailable. Please try again in a few minutes."
BUSY = "Too many attempts. Please wait a while and try again."
NOT_SET_UP = "Accounts can't be used right now because this site isn't set up correctly. Please contact the site's administrator."
LIMIT = "This site has reached its email limit for today. Please try again tomorrow."

# Firebase's code -> the kind of problem. Anything not listed is a fault of the service.
KINDS = {
    "INVALID_LOGIN_CREDENTIALS": "credentials", "INVALID_PASSWORD": "credentials", "EMAIL_NOT_FOUND": "credentials",
    "USER_DISABLED": "credentials", "USER_NOT_FOUND": "credentials", "INVALID_EMAIL": "credentials",
    "EXPIRED_OOB_CODE": "expired", "INVALID_OOB_CODE": "used",
    "WEAK_PASSWORD": "weak", "PASSWORD_DOES_NOT_MEET_REQUIREMENTS": "weak",
    "TOO_MANY_ATTEMPTS_TRY_LATER": "busy",
    "QUOTA_EXCEEDED": "limit", "RESET_PASSWORD_EXCEED_LIMIT": "busy", "EMAIL_EXCEED_LIMIT": "limit",
    "OPERATION_NOT_ALLOWED": "setup", "PASSWORD_LOGIN_DISABLED": "setup", "CONFIGURATION_NOT_FOUND": "setup",
    "PROJECT_NOT_FOUND": "setup", "UNAUTHORIZED_DOMAIN": "setup", "INVALID_CONTINUE_URI": "setup", "ADMIN_ONLY_OPERATION": "setup", "API": "setup",  # "API key not valid…"
}
PUBLIC = {"busy": BUSY, "limit": LIMIT, "setup": NOT_SET_UP}


class FirebaseError(Exception):
    """`code` is safe to log: it never holds an address, a password or a token. `public` is for the person."""

    def __init__(self, code: str, kind: str | None = None):
        super().__init__(code)
        self.code, self.kind = code, kind or KINDS.get(code, "unavailable")
        self.public = PUBLIC.get(self.kind, TRY_LATER)
        self.status = 429 if self.kind == "busy" else 503


def enabled() -> bool:
    return settings.AUTH_PROVIDER == "firebase"


# ---------------------------------------------------------------- state shown to people before they try
_fault: str | None = None


def current_fault() -> str | None:
    """Why no link can go out at the moment. Says nothing about any address."""
    return _fault


def _note(error: FirebaseError | None) -> None:
    global _fault
    _fault = error.public if error and error.kind in ("setup", "limit") else None


# ---------------------------------------------------------------- connections
_app = None
_lock = threading.Lock()


def _admin():
    """Loaded on first use, so the library costs nothing while Firebase is switched off."""
    global _app
    with _lock:
        if _app is None:
            import firebase_admin
            from firebase_admin import credentials
            _app = firebase_admin.initialize_app(credentials.Certificate(settings.firebase_account()),
                                                 {"httpTimeout": 15}, name="safesite")
    return _app


def _rest(method: str, body: dict) -> dict:
    emulator = os.getenv("FIREBASE_AUTH_EMULATOR_HOST")
    base = f"http://{emulator}/identitytoolkit.googleapis.com" if emulator else "https://identitytoolkit.googleapis.com"
    request = urllib.request.Request(f"{base}/v1/accounts:{method}", json.dumps(body).encode(), {
        "Content-Type": "application/json", "X-Goog-Api-Key": settings.FIREBASE_WEB_API_KEY, "User-Agent": "SafeSite360/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=15, context=None if emulator else TLS) as answer:
            return json.load(answer)
    except urllib.error.HTTPError as e:
        try:
            message = str(json.load(e)["error"]["message"])
        except (ValueError, KeyError, TypeError):
            message = f"HTTP_{e.code}"
        raise FirebaseError(message.split()[0][:60] if message else f"HTTP_{e.code}") from None
    except (OSError, ValueError) as e:
        raise FirebaseError(type(e).__name__) from None


def _sdk(call, *args, **kwargs):
    from firebase_admin import auth, exceptions
    try:
        return getattr(auth, call)(*args, app=_admin(), **kwargs)
    except auth.UserNotFoundError:
        raise FirebaseError("USER_NOT_FOUND") from None
    except auth.EmailAlreadyExistsError:
        raise FirebaseError("EMAIL_EXISTS", "exists") from None
    except exceptions.FirebaseError as e:
        refused = e.code in ("PERMISSION_DENIED", "UNAUTHENTICATED", "NOT_FOUND")
        weak = "PASSWORD" in str(e).upper() and e.code == "INVALID_ARGUMENT"
        raise FirebaseError(str(e.code), "weak" if weak else "setup" if refused else None) from None
    except Exception as e:  # noqa: BLE001  the key is refused, or Google cannot be reached
        raise FirebaseError(type(e).__name__, "setup" if type(e).__name__ == "RefreshError" else None) from None


# ---------------------------------------------------------------- what the rest of the app uses
def verify_token(id_token: str) -> dict:
    """Signature, project, issuer and expiry are checked by Google's library. Returns the claims."""
    from firebase_admin import auth
    try:
        return auth.verify_id_token(id_token, app=_admin(), clock_skew_seconds=10)
    except auth.CertificateFetchError:
        raise FirebaseError("CERTIFICATES_UNREACHABLE") from None
    except (auth.InvalidIdTokenError, auth.UserDisabledError, ValueError):
        raise FirebaseError("INVALID_ID_TOKEN", "credentials") from None


def check_password(email: str, password: str) -> dict | None:
    """The verified claims of the account, or None if the address or the password is wrong."""
    try:
        answer = _rest("signInWithPassword", {"email": email, "password": password, "returnSecureToken": True})
    except FirebaseError as e:
        if e.kind == "credentials":
            return None
        raise
    return verify_token(answer["idToken"])


def find(email: str) -> str | None:
    try:
        return _sdk("get_user_by_email", email).uid
    except FirebaseError as e:
        if e.code == "USER_NOT_FOUND":
            return None
        raise


def create(email: str, password: str, name: str, confirmed: bool) -> str:
    return _sdk("create_user", email=email, password=password, display_name=(name or "")[:120] or None, email_verified=confirmed).uid


def change(uid: str, **fields) -> None:
    """password, email_verified, disabled. Changing the password ends Firebase's own sessions."""
    _sdk("update_user", uid, **fields)


def look(uid: str) -> tuple[bool, int]:
    """Whether Firebase has confirmed the address, and a mark that moves when the password changes."""
    user = _sdk("get_user", uid)
    return bool(user.email_verified), int(user.tokens_valid_after_timestamp or 0)


def delete(uid: str) -> None:
    _sdk("delete_user", uid)


# Firebase does not let newer projects change where the links lead (EMAIL_TEMPLATE_UPDATE_NOT_ALLOWED), so they open
# Firebase's page. `back` is where its "Continue" button goes. Its domain must be on the list of authorized domains.
def send_confirmation(uid: str, back: str) -> None:
    try:
        token = _sdk("create_custom_token", uid).decode()
        id_token = _rest("signInWithCustomToken", {"token": token, "returnSecureToken": True})["idToken"]
        _rest("sendOobCode", {"requestType": "VERIFY_EMAIL", "idToken": id_token, "continueUrl": back})
    except FirebaseError as e:
        _note(e)
        raise
    _note(None)


def send_reset(email: str, back: str) -> None:
    try:
        _rest("sendOobCode", {"requestType": "PASSWORD_RESET", "email": email, "continueUrl": back})
    except FirebaseError as e:
        _note(e)
        raise
    _note(None)


def read_code(code: str) -> tuple[str, str]:
    """What a link is for and whose it is, without using it up: ("VERIFY_EMAIL" or "PASSWORD_RESET", address)."""
    answer = _rest("resetPassword", {"oobCode": code})
    return answer["requestType"], answer["email"].lower()


def use_confirmation(code: str) -> str:
    return _rest("update", {"oobCode": code})["localId"]


def use_reset(code: str, new_password: str) -> None:
    _rest("resetPassword", {"oobCode": code, "newPassword": new_password})
