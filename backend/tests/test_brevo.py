"""Sending to anyone through Brevo without a domain, over real HTTP against a stand-in that answers like Brevo."""
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from backend.app.core.config import settings
from backend.app.services import email_service
from backend.app.services.otp_service import ip_verify_limiter
from backend.tests.helpers import PASSWORD, REAL_SEND

KEY, SENDER = "xkeysib-test-key", "site.owner@gmail.example"


class FakeBrevo:
    def __init__(self):
        self.senders, self.domains, self.error, self.accepted, self.paths = [{"email": SENDER, "active": True}], [], None, [], []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_): pass

            def reply(self, status, answer):
                data = json.dumps(answer).encode()
                self.send_response(status)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                fake.paths.append(self.path)
                if self.headers.get("api-key") != KEY:
                    return self.reply(401, {"message": "Key not found", "code": "unauthorized"})
                self.reply(200, {"/senders": {"senders": fake.senders}, "/senders/domains": {"domains": fake.domains}}[self.path])

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if fake.error:
                    return self.reply(*fake.error)
                fake.accepted.append(body)
                self.reply(201, {"messageId": "<202612111200.1@relay.example>"})
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


@pytest.fixture
def brevo(monkeypatch):
    fake = FakeBrevo()
    for name, value in dict(EMAIL_PROVIDER="brevo", BREVO_API_KEY=KEY, BREVO_API_URL=f"http://127.0.0.1:{fake.server.server_port}", EMAIL_FROM_ADDRESS=SENDER).items():
        monkeypatch.setattr(settings, name, value)
    for name, value in dict(send_email=REAL_SEND, _fault=None, _brevo_sender_ok=None).items():
        monkeypatch.setattr(email_service, name, value)
    ip_verify_limiter._hits.clear()
    yield fake
    fake.server.shutdown()
    ip_verify_limiter._hits.clear()


def ask(client, email, path="send-signup-otp"):
    return client.post(f"/api/auth/{path}", json={"email": email, "full_name": "Any One"})


def code(fake):
    return re.search(r"\b\d{6}\b", fake.accepted[-1]["textContent"]).group()


def test_anyone_can_sign_up_and_reset_without_a_domain(client, brevo):
    assert client.get("/api/auth/email-status").json() == {"notice": None}
    for email in ("first@gmail.example", "second@outlook.example", "third@company.example"):
        assert ask(client, email).status_code == 200
        assert brevo.accepted[-1]["to"] == [{"email": email}] and brevo.accepted[-1]["sender"]["email"] == SENDER
        body = {"email": email, "otp": code(brevo), "full_name": "Any One", "password": PASSWORD}
        assert client.post("/api/auth/verify-signup-otp", json=body).status_code == 201
        answer = ask(client, email, "forgot-password")
        assert "on its way" in answer.text and "testing" not in answer.text
        body = {"email": email, "otp": code(brevo), "new_password": "Another-pass-7"}
        assert client.post("/api/auth/reset-password", json=body).status_code == 200
    assert brevo.paths == ["/senders"]  # checked once, not for every email


def test_unverified_sender_is_not_reported_as_sent(client, brevo):
    for senders in ([], [{"email": SENDER, "active": False}], [{"email": "other@gmail.example", "active": True}]):
        brevo.senders = senders
        r = ask(client, "waiting@company.example")
        assert r.status_code == 503 and "isn't set up correctly" in r.json()["detail"] and not brevo.accepted
    brevo.domains = [{"domain_name": "gmail.example", "authenticated": True}]  # any address on an authenticated domain may send
    assert ask(client, "waiting@company.example").status_code == 200


@pytest.mark.parametrize("error, status, words", [
    ((401, {"code": "unauthorized", "message": "We have detected you are using an unrecognised IP address"}), 503, "isn't set up correctly"),
    ((403, {"code": "account_under_validation", "message": "Your account is pending validation"}), 503, "isn't set up correctly"),
    ((402, {"code": "not_enough_credits", "message": "Not enough credits"}), 503, "email limit"),
    ((429, {"message": "Too many requests"}), 503, "busy"),
    ((400, {"code": "invalid_parameter", "message": "email is not valid in to"}), 400, "address was refused"),
    ((400, {"code": "invalid_parameter", "message": "valid sender email required"}), 503, "isn't set up correctly"),
    ((500, {"message": "oops"}), 503, "try again in a few minutes"),
    ((201, {}), 503, "try again in a few minutes")])
def test_every_refusal_is_an_error(client, brevo, error, status, words):
    brevo.error = error
    r = ask(client, "refusals@company.example")
    assert r.status_code == status and words in r.json()["detail"] and "success" not in r.json()


@pytest.mark.parametrize("key", ["xkeysib-LEAK\nSECRET", "xkeysib-LEAKSECRET"])
def test_the_key_stays_out_of_answers_and_logs(client, brevo, monkeypatch, caplog, key):
    caplog.set_level("DEBUG")
    monkeypatch.setattr(settings, "BREVO_API_KEY", key)
    r = ask(client, "leak@company.example")
    assert r.status_code == 503 and "delivery failed" in caplog.text
    assert "LEAK" not in r.text + caplog.text and "SECRET" not in r.text + caplog.text
