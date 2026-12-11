import json
import logging
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent

load_dotenv(BASE_DIR / ".env")

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR") or BASE_DIR / "uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)



class Settings:
    PROJECT_NAME = "SafeSite 360"
    API_V1_STR = "/api"

    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "buildsmart-ai-local-secret-change-me"
    )

    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7
    DATABASE_URL = os.getenv("DATABASE_URL")

    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    SUPABASE_STORAGE_BUCKET = os.getenv(
        "SUPABASE_STORAGE_BUCKET",
        "buildsmart-documents"
    )

    UPLOAD_PATH = str(UPLOAD_DIR)

    # "production" enables strict checks (no default secret, no console email).
    # Render sets RENDER=true, so a forgotten APP_ENV cannot leave a public server in development mode.
    APP_ENV = os.getenv("APP_ENV", "production" if os.getenv("RENDER") else "development").strip().lower()

    # Comma-separated list of allowed browser origins. "*" keeps the old open behaviour.
    CORS_ORIGINS = [
        o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()
    ]

    # Optional pattern for further allowed addresses, matched against the whole origin. Every Vercel
    # deployment gets its own address, so a fixed list alone locks out all but the main ones.
    CORS_ORIGIN_REGEX = os.getenv("CORS_ORIGIN_REGEX", "").strip() or None

    # --- Accounts ---
    # local: passwords are checked here and codes are sent by the email provider below.
    # firebase: Firebase checks passwords and sends the confirmation and reset links, see FIREBASE_MIGRATION.md.
    AUTH_PROVIDER = os.getenv("AUTH_PROVIDER", "").strip().lower() or "local"
    FIREBASE_SERVICE_ACCOUNT_JSON = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON", "").strip()
    FIREBASE_WEB_API_KEY = os.getenv("FIREBASE_WEB_API_KEY", "").strip()

    # --- Transactional email (signup OTP) ---
    # EMAIL_PROVIDER: brevo | resend | smtp | console (console = dev only, prints to server log)
    EMAIL_PROVIDER = os.getenv("EMAIL_PROVIDER", "").strip().lower()
    EMAIL_FROM_ADDRESS = os.getenv("EMAIL_FROM_ADDRESS", "").strip()
    EMAIL_FROM_NAME = os.getenv("EMAIL_FROM_NAME", "SafeSite 360").strip()
    BREVO_API_KEY = os.getenv("BREVO_API_KEY", "").strip()
    BREVO_API_URL = os.getenv("BREVO_API_URL", "https://api.brevo.com/v3").strip().rstrip("/")  # changed only for tests
    RESEND_API_KEY = os.getenv("RESEND_API_KEY", "").strip()
    RESEND_API_URL = os.getenv("RESEND_API_URL", "https://api.resend.com").strip().rstrip("/")  # changed only for tests
    SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USERNAME = os.getenv("SMTP_USERNAME", "").strip()
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "").strip()
    # starttls (587) | ssl (465) | none
    SMTP_SECURITY = os.getenv("SMTP_SECURITY", "starttls").strip().lower()

    # --- Signup OTP policy ---
    OTP_EXPIRY_SECONDS = int(os.getenv("OTP_EXPIRY_SECONDS", "600"))
    OTP_RESEND_COOLDOWN_SECONDS = int(os.getenv("OTP_RESEND_COOLDOWN_SECONDS", "60"))
    OTP_MAX_ATTEMPTS = int(os.getenv("OTP_MAX_ATTEMPTS", "5"))
    OTP_MAX_SENDS_PER_HOUR = int(os.getenv("OTP_MAX_SENDS_PER_HOUR", "5"))
    OTP_MAX_SENDS_PER_IP_PER_HOUR = int(os.getenv("OTP_MAX_SENDS_PER_IP_PER_HOUR", "20"))

    # Public address of the web app, used in invitation and alert emails.
    APP_URL = os.getenv("APP_URL", "").strip().rstrip("/")

    # --- Private media (evidence frames, uploads, documents) ---
    # local: backend/uploads/private | supabase: a PRIVATE bucket. Render's disk is wiped on
    # every deploy, so use supabase there.
    STORAGE_PROVIDER = os.getenv("STORAGE_PROVIDER", "local").strip().lower()
    SUPABASE_PRIVATE_BUCKET = os.getenv("SUPABASE_PRIVATE_BUCKET", "safesite-private").strip()
    MAX_IMAGE_MB = int(os.getenv("MAX_IMAGE_MB", "15"))
    MAX_VIDEO_MB = int(os.getenv("MAX_VIDEO_MB", "300"))
    MAX_DOCUMENT_MB = int(os.getenv("MAX_DOCUMENT_MB", "50"))
    MAX_VIDEO_MINUTES = int(os.getenv("MAX_VIDEO_MINUTES", "30"))

    # --- Cameras ---
    # Encrypts stored stream URLs. Falls back to a key derived from SECRET_KEY.
    CAMERA_CREDENTIALS_KEY = os.getenv("CAMERA_CREDENTIALS_KEY", "").strip()
    # Allow rtsp/http cameras on private networks. Only enable when the backend runs on site
    # or on a trusted VPN: otherwise users could make the server probe its own network.
    ALLOW_PRIVATE_CAMERA_HOSTS = os.getenv("ALLOW_PRIVATE_CAMERA_HOSTS", "false").lower() == "true"
    MAX_CCTV_WORKERS = int(os.getenv("MAX_CCTV_WORKERS", "4"))

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    def firebase_account(self) -> dict:
        """The service account. Errors name the setting and never repeat its content."""
        try:
            account = json.loads(self.FIREBASE_SERVICE_ACCOUNT_JSON)
            complete = account["type"] == "service_account" and account["project_id"] and account["client_email"] and \
                "PRIVATE KEY" in account["private_key"]
        except (ValueError, KeyError, TypeError):
            complete = False
        if not complete:
            raise RuntimeError("FIREBASE_SERVICE_ACCOUNT_JSON must hold the whole content of the private key file from Firebase.") from None
        return account

    def check_accounts(self) -> None:
        if self.AUTH_PROVIDER not in ("local", "firebase"):
            raise RuntimeError("AUTH_PROVIDER must be local or firebase.")
        if self.AUTH_PROVIDER == "firebase":
            self.firebase_account()
            if not self.FIREBASE_WEB_API_KEY:
                raise RuntimeError("FIREBASE_WEB_API_KEY is missing. It is needed when AUTH_PROVIDER is firebase.")
            if self.is_production and os.getenv("FIREBASE_AUTH_EMULATOR_HOST"):
                raise RuntimeError("FIREBASE_AUTH_EMULATOR_HOST is for tests only: the test tool's tokens are not signed.")


if not Settings.DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is missing. Make sure backend/.env exists."
    )

if Settings.APP_ENV == "production" and len(os.getenv("SECRET_KEY", "")) < 24:
    raise RuntimeError(
        "SECRET_KEY must be set to a long random value in production (sign-ins and codes depend on it)."
    )

# The example key stands in the public source code. Signed with it, anybody could write a valid sign-in.
if Settings.APP_ENV == "production" and Settings.SECRET_KEY in "buildsmart-ai-local-secret-change-me":
    logging.getLogger("safesite.config").critical("SECRET_KEY is the example from the public source code. Replace it with a long random value now: sign-ins can be forged.")

settings = Settings()
settings.check_accounts()
