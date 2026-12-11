"""The code workflow over real HTTP against a stand-in that answers like Resend."""
import re
from datetime import timedelta

import pytest

from backend.app.core.config import settings
from backend.app.core.database import SessionLocal
from backend.app.models.email_verification import EmailVerification
from backend.app.models.safety import PasswordReset
from backend.app.services import email_service
from backend.app.services.otp_service import ip_verify_limiter
from backend.tests.fake_resend import KEY, FakeResend
from backend.tests.helpers import PASSWORD, REAL_SEND, project_payload

OWNER = "resend-owner@example.com"


@pytest.fixture
def resend(monkeypatch):
    fake = FakeResend(OWNER)
    for name, value in dict(EMAIL_PROVIDER="resend", RESEND_API_KEY=KEY, RESEND_API_URL=fake.url, EMAIL_FROM_ADDRESS="onboarding@resend.dev").items():
        monkeypatch.setattr(settings, name, value)
    monkeypatch.setattr(email_service, "send_email", REAL_SEND)
    monkeypatch.setattr(email_service, "_fault", None)
    ip_verify_limiter._hits.clear()  # all tests share one network address
    yield fake
    ip_verify_limiter._hits.clear()
    fake.server.shutdown()


def ask(client, email, path="send-signup-otp"):
    return client.post(f"/api/auth/{path}", json={"email": email, "full_name": "Rhea Owner"})


def verify(client, email, code):
    return client.post("/api/auth/verify-signup-otp", json={"email": email, "otp": code, "full_name": "Rhea Owner", "password": PASSWORD})


def last_code(fake):
    return re.search(r"\b\d{6}\b", fake.accepted[-1]["text"]).group()


def change(model, email, **values):
    with SessionLocal() as db:
        row = db.query(model).filter(model.email == email).one()
        for k, v in values.items():
            setattr(row, k, v(row) if callable(v) else v)
        db.commit()


def cooled_down(email, model=EmailVerification):
    change(model, email, last_sent_at=lambda r: r.last_sent_at - timedelta(seconds=61))


def test_whole_code_workflow(client, resend):
    sent = ask(client, OWNER)
    assert sent.status_code == 200 and resend.accepted[-1]["to"] == [OWNER] and resend.accepted[-1]["from"] == "SafeSite 360 <onboarding@resend.dev>"
    first = last_code(resend)
    assert first not in sent.text
    again = ask(client, OWNER, "resend-signup-otp")
    assert again.status_code == 429 and int(again.headers["retry-after"]) <= 61 and len(resend.accepted) == 1

    cooled_down(OWNER)
    while True:  # one in a million: two equal codes
        assert ask(client, OWNER, "resend-signup-otp").status_code == 200
        if (second := last_code(resend)) != first:
            break
        cooled_down(OWNER)
    assert "Incorrect code" in verify(client, OWNER, first).json()["detail"]  # replaced by the newer one

    change(EmailVerification, OWNER, expires_at=lambda r: r.expires_at - timedelta(minutes=11))
    assert "expired" in verify(client, OWNER, second).json()["detail"]

    cooled_down(OWNER)
    assert ask(client, OWNER).status_code == 200
    third = last_code(resend)
    assert verify(client, OWNER, third).status_code == 201
    assert verify(client, OWNER, third).status_code == 400  # works once
    assert ask(client, OWNER).status_code == 409


def test_other_recipients_are_refused_openly(client, resend, caplog):
    r = ask(client, "someone-else@example.com")
    assert r.status_code == 403 and "No email was sent" in r.json()["detail"] and "testing its email" in r.json()["detail"]
    assert OWNER not in r.text and OWNER not in caplog.text and "[address]" in caplog.text  # Resend's answer names the account owner
    assert not resend.accepted
    with SessionLocal() as db:
        assert not db.query(EmailVerification).filter_by(email="someone-else@example.com").first()  # no code, no waiting time
    assert ask(client, "someone-else@example.com").status_code == 403
    assert "testing its email" in client.get("/api/auth/email-status").json()["notice"]


def test_refused_resend_keeps_the_earlier_code(client, resend):
    resend.owner = "steady@example.com"
    ask(client, "steady@example.com")
    code = last_code(resend)
    cooled_down("steady@example.com")
    resend.next_error = (500, "application_error", "An unexpected error occurred.")
    assert ask(client, "steady@example.com", "resend-signup-otp").status_code == 503
    assert verify(client, "steady@example.com", code).status_code == 201


def test_verified_domain_reaches_anyone_by_changing_the_sender_only(client, resend, monkeypatch):
    monkeypatch.setattr(settings, "EMAIL_FROM_ADDRESS", "no-reply@mail.builder.example")
    r = ask(client, "customer@example.com")
    assert r.status_code == 503 and "isn't set up correctly" in r.json()["detail"]  # domain not verified yet
    assert "isn't set up correctly" in client.get("/api/auth/email-status").json()["notice"]
    resend.verified.add("mail.builder.example")
    assert ask(client, "customer@example.com").status_code == 200
    assert verify(client, "customer@example.com", last_code(resend)).status_code == 201
    assert client.get("/api/auth/email-status").json() == {"notice": None}


@pytest.mark.parametrize("error, status, words", [
    ((401, "validation_error", "API key is invalid"), 503, "isn't set up correctly"),
    ((403, "suspended_api_key", "This API key is suspended"), 503, "isn't set up correctly"),
    ((429, "daily_quota_exceeded", "You have exceeded your daily email sending quota."), 503, "email limit"),
    ((429, "rate_limit_exceeded", "Too many requests."), 503, "busy"),
    ((422, "validation_error", "Invalid `to` field."), 400, "address was refused"),
    ((422, "validation_error", "Invalid `from` field."), 503, "isn't set up correctly"),
    ((500, "application_error", "An unexpected error occurred."), 503, "try again in a few minutes")])
def test_every_refusal_is_an_error(client, resend, error, status, words):
    resend.next_error = error
    r = ask(client, OWNER.replace("owner", "refusals"))
    assert r.status_code == status and words in r.json()["detail"] and "success" not in r.json()


def test_unreachable_or_unclear_answers_are_errors(client, resend, monkeypatch):
    monkeypatch.setattr(resend, "answer", lambda *_: (200, {}))
    assert ask(client, "unclear@example.com").status_code == 503
    monkeypatch.setattr(settings, "RESEND_API_URL", "http://127.0.0.1:9")
    assert ask(client, "unclear@example.com").status_code == 503


def test_password_reset_through_resend(client, signup, resend, monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(settings, "EMAIL_FROM_ADDRESS", "no-reply@ok.example")
        resend.verified.add("ok.example")
        for email in ("known-a@example.com", "known-b@example.com"):
            ask(client, email)
            assert verify(client, email, last_code(resend)).status_code == 201
    resend.owner, resend.accepted[:] = "known-a@example.com", []

    answers = [ask(client, f"{who}@example.com", "forgot-password") for who in ("known-a", "known-b", "nobody-here")]
    assert {(r.status_code, r.text) for r in answers} == {(200, answers[0].text)}  # same for all three
    assert "on its way" not in answers[0].text and "testing its email" in answers[0].text
    assert [m["to"] for m in resend.accepted] == [["known-a@example.com"]]
    with SessionLocal() as db:  # the refused one is forgotten, so trying again is not blocked
        row = db.get(PasswordReset, "known-b@example.com")
        assert row.otp_hash is None and row.last_sent_at is None
    r = client.post("/api/auth/reset-password", json={"email": "known-a@example.com", "otp": last_code(resend), "new_password": "Another-pass-7"})
    assert r.status_code == 200


def test_broken_setup_is_admitted_and_recovers(client, resend):
    resend.owner = "known-b@example.com"
    resend.next_error = (401, "validation_error", "API key is invalid")
    ask(client, "known-b@example.com", "forgot-password")  # the failure is noticed after this answer
    for who in ("known-b", "nobody-here"):
        r = ask(client, f"{who}@example.com", "forgot-password")
        assert r.status_code == 503 and "isn't set up correctly" in r.json()["detail"]
    resend.next_error = None
    ask(client, "known-b@example.com", "forgot-password")  # still tries, and clears the fault
    assert ask(client, "nobody-here@example.com", "forgot-password").status_code == 200


def test_invitation_says_when_its_email_was_refused(client, signup, resend, monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(settings, "EMAIL_FROM_ADDRESS", "no-reply@ok.example")
        resend.verified.add("ok.example")
        ask(client, "resend-inviter@example.com")
        token = client.post("/api/auth/verify-signup-otp", json={"email": "resend-inviter@example.com", "otp": last_code(resend), "full_name": "Ina Viter",
                                                                  "password": PASSWORD, "organisation": {"name": "Viter Works"}}).json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    org = client.get("/api/orgs", headers=h).json()[0]["id"]
    r = client.post(f"/api/orgs/{org}/invites", headers=h, json={"email": "colleague@example.com", "role": "site_engineer"})
    assert r.status_code == 201 and r.json()["email_sent"] is False and "testing its email" in r.json()["email_problem"]
    again = client.post(f"/api/orgs/{org}/invites/{r.json()['id']}/resend", headers=h)
    assert again.json()["email_sent"] is False and "testing its email" in again.json()["email_problem"]
    project = client.post("/api/projects", headers=h, json=project_payload(name="Resend Yard")).json()["id"]
    r = client.post(f"/api/projects/{project}/invites", headers=h, json={"email": "colleague@example.com", "role": "site_engineer"})
    assert r.json()["email_sent"] is False and "testing its email" in r.json()["email_problem"]

    # With a verified domain the same invitation goes out, and its link opens an account in the organisation.
    monkeypatch.setattr(settings, "EMAIL_FROM_ADDRESS", "no-reply@ok.example")
    sent = client.post(f"/api/orgs/{org}/invites/{again.json()['id']}/resend", headers=h).json()
    assert sent["email_sent"] is True and sent["email_problem"] is None
    mail = resend.accepted[-1]
    assert mail["to"] == ["colleague@example.com"]
    link = re.search(r"https://site\.example/#/invite/(\S+)", mail["text"]).group(1)
    joined = client.post("/api/auth/join", json={"token": link, "full_name": "Cole League", "password": PASSWORD})
    assert joined.status_code == 201 and joined.json()["user"]["email"] == "colleague@example.com"


@pytest.mark.parametrize("key", ["re_LEAK\nSECRET", "re_LEAK\u2019SECRET", "re_LEAKSECRET"])
def test_the_key_never_reaches_answers_or_logs(client, resend, monkeypatch, caplog, key):
    caplog.set_level("DEBUG")
    monkeypatch.setattr(settings, "RESEND_API_KEY", key)
    monkeypatch.setattr(resend, "answer", lambda path, headers, body: (401, {"name": "validation_error", "message": f"API key {headers['Authorization']} is invalid"}))
    answers = [ask(client, "leak@example.com"), client.get("/api/auth/email-status"), client.get("/health"), client.get("/openapi.json")]
    assert answers[0].status_code == 503 and "isn't set up correctly" in answers[0].json()["detail"]
    assert "delivery failed" in caplog.text
    for text in [caplog.text, *(a.text for a in answers)]:
        assert "LEAK" not in text and "SECRET" not in text
