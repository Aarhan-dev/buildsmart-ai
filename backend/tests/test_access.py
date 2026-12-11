"""Which web addresses may use the API, and what people are told when email is not set up."""
import io
import json
import urllib.error

import pytest

from backend.app.core.config import settings
from backend.app.services import email_service


def preflight(client, origin):
    return client.options("/api/auth/login", headers={
        "Origin": origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type,x-time-zone"})


@pytest.mark.parametrize("origin", ["https://site.example", "https://site-2dr5aaozw-team.vercel.app", "https://site-git-main-team.vercel.app"])
def test_allowed_addresses(client, origin):
    r = preflight(client, origin)
    assert r.status_code == 200 and r.headers["access-control-allow-origin"] == origin
    assert "origin_allowed" not in client.get("/health", headers={"Origin": origin}).json()


@pytest.mark.parametrize("origin", [
    "https://evil.example", "http://site-x-team.vercel.app", "https://site-x-team.vercel.app.evil.example",
    "https://evil.example/?https://site-x-team.vercel.app", "https://site-x-teamXvercel.app"])
def test_refused_address_is_told_where_to_go(client, origin):
    r = preflight(client, origin)
    assert r.status_code == 400 and "access-control-allow-origin" not in r.headers
    r = client.get("/health", headers={"Origin": origin})
    assert r.headers["access-control-allow-origin"] == "*"
    assert r.json() == {"status": "ok", "origin_allowed": False, "app_url": "https://site.example"}


def test_signup_and_reset_say_when_email_is_not_set_up(client, monkeypatch):
    monkeypatch.setattr(settings, "EMAIL_PROVIDER", "brevo")
    monkeypatch.setattr(settings, "BREVO_API_KEY", "")
    monkeypatch.setattr(settings, "EMAIL_FROM_ADDRESS", "")
    assert email_service.missing_settings() == ["BREVO_API_KEY", "EMAIL_FROM_ADDRESS"]
    for path in ("send-signup-otp", "forgot-password"):
        r = client.post(f"/api/auth/{path}", json={"email": "noemail@example.com", "full_name": "No Email"})
        assert r.status_code == 503 and "set up to send email" in r.json()["detail"]


def test_brevo_request_and_refusal(monkeypatch):
    monkeypatch.setattr(settings, "BREVO_API_KEY", "fake-key")
    monkeypatch.setattr(settings, "EMAIL_FROM_ADDRESS", "from@example.com")
    sent = []

    class Accepted:
        status = 201
        def __enter__(self): return self
        def __exit__(self, *_): return False
        def read(self): return b'{"messageId": "1"}'

    monkeypatch.setattr(email_service.urllib.request, "urlopen", lambda req, timeout, context: sent.append(req) or Accepted())
    email_service._send_brevo("to@example.com", "Subject", "text", "<p>html</p>")
    body = json.loads(sent[0].data)
    assert sent[0].full_url == "https://api.brevo.com/v3/smtp/email" and sent[0].get_header("Api-key") == "fake-key"
    assert body["to"] == [{"email": "to@example.com"}] and body["sender"]["email"] == "from@example.com"

    def refuse(req, timeout, context):
        raise urllib.error.HTTPError(req.full_url, 401, "no", {}, io.BytesIO(b'{"message":"Key not found"}'))
    monkeypatch.setattr(email_service.urllib.request, "urlopen", refuse)
    with pytest.raises(email_service.EmailDeliveryError, match="Key not found"):
        email_service._send_brevo("to@example.com", "Subject", "text", "<p>html</p>")
