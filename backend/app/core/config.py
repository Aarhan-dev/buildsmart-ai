import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Load backend/.env
load_dotenv(BASE_DIR / ".env")

UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

for sub in ["photos", "documents", "snapshots", "videos"]:
    (UPLOAD_DIR / sub).mkdir(exist_ok=True)


class Settings:
    PROJECT_NAME: str = "BuildSmart AI"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"

    SECRET_KEY: str = os.getenv(
        "SECRET_KEY",
        "buildsmart-ai-production-super-secret-key-2026"
    )

    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{BASE_DIR}/buildsmart.db"
    )

    UPLOAD_PATH: str = str(UPLOAD_DIR)


settings = Settings()
