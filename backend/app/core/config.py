import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent

load_dotenv(BASE_DIR / ".env")

UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

for sub in ["photos", "documents", "snapshots", "videos"]:
    (UPLOAD_DIR / sub).mkdir(exist_ok=True)


class Settings:
    PROJECT_NAME = "BuildSmart AI"
    VERSION = "1.0.0"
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
    APP_ENV = os.getenv("APP_ENV", "development").strip().lower()

    # Comma-separated list of allowed browser origins. "*" keeps the old open behaviour.
    CORS_ORIGINS = [
        o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()
    ]

    # --- Transactional email (signup OTP) ---
    # EMAIL_PROVIDER: brevo | resend | smtp | console (console = dev only, prints to server log)
    EMAIL_PROVIDER = os.getenv("EMAIL_PROVIDER", "").strip().lower()
    EMAIL_FROM_ADDRESS = os.getenv("EMAIL_FROM_ADDRESS", "").strip()
    EMAIL_FROM_NAME = os.getenv("EMAIL_FROM_NAME", "BuildSmart AI").strip()
    BREVO_API_KEY = os.getenv("BREVO_API_KEY", "").strip()
    RESEND_API_KEY = os.getenv("RESEND_API_KEY", "").strip()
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

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"


if not Settings.DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is missing. Make sure backend/.env exists."
    )

if Settings.APP_ENV == "production" and not os.getenv("SECRET_KEY"):
    raise RuntimeError(
        "SECRET_KEY must be set when APP_ENV=production (JWTs and OTP hashes depend on it)."
    )

settings = Settings()
