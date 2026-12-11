"""Isolated test environment: temporary files, no outgoing email, and a temporary SQLite database.

Set TEST_DATABASE_URL to an EMPTY Postgres database to run the same tests there."""
import os
import re
import tempfile
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix="safesite-tests-"))
# Set before the app is imported: values here win over backend/.env.
os.environ.update(
    DATABASE_URL=os.getenv("TEST_DATABASE_URL") or f"sqlite:///{TMP}/test.db", UPLOAD_DIR=str(TMP / "uploads"), STORAGE_PROVIDER="local", APP_ENV="test",
    EMAIL_PROVIDER="console", SECRET_KEY="test-secret-key-that-is-long-enough-1234567890", ALLOW_PRIVATE_CAMERA_HOSTS="true",
    SUPABASE_URL="", SUPABASE_SERVICE_ROLE_KEY="", APP_URL="https://site.example", CORS_ORIGINS="https://site.example",
    CORS_ORIGIN_REGEX=r"https://site-[a-z0-9-]+-team\.vercel\.app", OTP_MAX_SENDS_PER_IP_PER_HOUR="1000")

WITH_FIREBASE = os.getenv("TEST_AUTH") == "firebase"
if WITH_FIREBASE:
    from backend.tests.fake_firebase import use_test_tool  # before the settings are read
    use_test_tool()

from backend.app.services import email_service  # noqa: E402

OUTBOX: list[dict] = []
REAL_SEND = email_service.send_email
email_service.send_email = lambda to, subject, text, html: OUTBOX.append({"to": to, "subject": subject, "text": text})

from backend.main import app  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PASSWORD = "Correct-horse-9"


class Api:
    """A signed-in user."""

    def __init__(self, client, token, user):
        self.c, self.user, self.h = client, user, {"Authorization": f"Bearer {token}"}

    def __getattr__(self, method):
        def call(path, expect=200, **kw):
            r = getattr(self.c, method)(f"/api{path}", headers=self.h, **kw)
            assert r.status_code == expect, f"{method} {path}: {r.status_code} {r.text[:400]}"
            return r.json() if r.headers.get("content-type", "").startswith("application/json") else r
        return call


def code_for(email):
    mail = next(m for m in reversed(OUTBOX) if m["to"] == email and re.search(r"\b\d{6}\b", m["text"]))
    return re.search(r"\b\d{6}\b", mail["text"]).group()


def project_payload(**over):
    return {"name": "Harbour Towers", "project_type": "Residential", "start_date": "2026-01-05", "expected_end_date": "2028-06-30",
            "organisation": {"client_name": "Harbour Dev"}, "address": {"line": "12 Dock Rd", "city": "Pune"},
            "work_zones": ["Tower A", "Basement"], "safety": {"required_ppe": ["helmet", "vest"]}, **over}
