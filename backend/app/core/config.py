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


if not Settings.DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is missing. Make sure backend/.env exists."
    )

settings = Settings()
