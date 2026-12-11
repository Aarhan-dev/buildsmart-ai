"""Accounts on Firebase, against Google's own test tool. Skipped, and said so, when it is not running."""
import json
import time
from datetime import datetime, timedelta, timezone

import pytest

from backend.app.core.config import Settings, settings
from backend.app.core.database import SessionLocal
from backend.app.models.email_verification import EmailVerification
from backend.app.models.identity import MailLink, UserIdentity
from backend.app.models.models import AuditLog, User
from backend.app.models.safety import PasswordReset, ProjectMember
from backend.app.services import firebase_auth as firebase
from backend.app.api import auth as auth_api
from backend.app.services.otp_service import ip_send_limiter, ip_verify_limiter
from backend.tests import fake_firebase as tool
from backend.tests.helpers import PASSWORD, WITH_FIREBASE, Api, OUTBOX, code_for, project_payload

pytestmark = pytest.mark.skipif(not tool.running(), reason="Google's Firebase test tool is not running, see fake_firebase.py")
NEW = "Another-pass-7"


if tool.running() and not WITH_FIREBASE:
    tool.wipe()  # accounts left by an earlier run


def switch(monkeypatch, provider):
    monkeypatch.setattr(settings, "AUTH_PROVIDER", provider)


@pytest.fixture(autouse=True)
def fire(monkeypatch):
    if not WITH_FIREBASE:
        monkeypatch.setenv("FIREBASE_AUTH_EMULATOR_HOST", tool.HOST)
        monkeypatch.setattr(settings, "FIREBASE_SERVICE_ACCOUNT_JSON", tool.service_account())
        monkeypatch.setattr(settings, "FIREBASE_WEB_API_KEY", "test-key")
    switch(monkeypatch, "firebase")
    monkeypatch.setattr(firebase, "_fault", None)
    for limiter in (ip_send_limiter, ip_verify_limiter, auth_api.login_email_limiter, auth_api.login_ip_limiter):
        limiter._hits.clear()


def post(client, path, **body):
    return client.post(f"/api/auth/{path}", json=body)


def start(client, email, password=PASSWORD, name="New Person"):
    return post(client, "signup-link", email=email, full_name=name, password=password)


def login(client, email, password=PASSWORD):
    return post(client, "login", email=email, password=password)


def account(email):
    with SessionLocal() as db:
        u = db.query(User).filter(User.email == email).one()
        i = db.get(UserIdentity, u.id)
        return {"id": u.id, "role": u.role, "hash": u.password_hash, "verified": u.is_verified, "uid": i.uid if i else None}


def no_waiting(email):
    with SessionLocal() as db:
        for table in (EmailVerification, PasswordReset):
            db.query(table).filter(table.email == email).update({"last_sent_at": None})
        db.commit()


def made_with_codes(client, monkeypatch, email, name="Old Timer"):
    """An account from before the change."""
    switch(monkeypatch, "local")
    assert post(client, "send-signup-otp", email=email, full_name=name).status_code == 200
    r = post(client, "verify-signup-otp", email=email, otp=code_for(email), full_name=name, password=PASSWORD)
    assert r.status_code == 201, r.text
    switch(monkeypatch, "firebase")
    return Api(client, r.json()["access_token"], r.json()["user"])


# ------------------------------------------------------------------------------------------ sign-up
def test_signup_confirm_and_sign_in(client):
    email, mails = "new@gmail.example", len(OUTBOX)
    assert client.get("/api/auth/email-status").json() == {"notice": None, "method": "link"}
    assert start(client, email).status_code == 200 and len(OUTBOX) == mails  # Firebase sends it, not our email provider
    assert login(client, email).status_code == 403  # not confirmed yet
    code = tool.links(email, "VERIFY_EMAIL")[-1]
    assert post(client, "check-link", code=code).json() == {"kind": "confirm", "email": email}
    assert post(client, "check-link", code=code).status_code == 200 and not account(email)["verified"]  # looking does not use it up
    r = post(client, "confirm-link", code=code, password=PASSWORD)
    assert r.status_code == 201 and r.json()["user"]["is_verified"]
    Api(client, r.json()["access_token"], r.json()["user"]).get("/projects")
    assert login(client, email).status_code == 200 and account(email)["role"] == "builder"


def test_links_work_once_and_bad_ones_are_refused(client):
    email = "once@example.com"
    start(client, email)
    code = tool.links(email, "VERIFY_EMAIL")[-1]
    assert post(client, "reset-link", code=code, new_password=NEW).status_code == 400  # not a reset link
    assert post(client, "confirm-link", code=code, password=PASSWORD).status_code == 201
    for bad in (code, "not-a-real-code"):
        r = post(client, "confirm-link", code=bad, password=PASSWORD)
        assert r.status_code == 400 and "ask for a new one" in r.json()["detail"]


def test_expired_link_says_so(client, monkeypatch):
    # The test tool's links never expire, so Firebase's answer is put in here.
    def expired(method, body):
        raise firebase.FirebaseError("EXPIRED_OOB_CODE")
    monkeypatch.setattr(firebase, "_rest", expired)
    for path, extra in (("check-link", {}), ("confirm-link", {"password": PASSWORD}), ("reset-link", {"new_password": NEW})):
        r = post(client, path, code="some-old-code", **extra)
        assert r.status_code == 400 and "expired" in r.json()["detail"]


def test_someone_elses_signup_cannot_take_an_address(client):
    """Signing up with another person's address and waiting for them to click must lead nowhere."""
    email = "victim@example.com"
    start(client, email, password="Attackers-pass-1")
    code = tool.links(email, "VERIFY_EMAIL")[-1]
    assert post(client, "confirm-link", code=code, password="my-own-guess").status_code == 400  # the owner clicks, does not know the password
    assert login(client, email, "Attackers-pass-1").status_code == 403 and not account(email)["verified"]
    no_waiting(email)
    start(client, email)  # the owner signs up: their password counts now
    assert login(client, email, "Attackers-pass-1").status_code == 401
    assert post(client, "confirm-link", code=tool.links(email, "VERIFY_EMAIL")[-1], password=PASSWORD).status_code == 201
    assert login(client, email, "Attackers-pass-1").status_code == 401 and login(client, email).status_code == 200


def test_account_made_directly_at_firebase_gets_nothing(client, signup, monkeypatch):
    """Firebase's web key is in every email it sends, so anyone may make accounts there."""
    email = "direct@example.com"
    made_with_codes(client, monkeypatch, email)
    tool.call("/identitytoolkit.googleapis.com/v1/accounts:signUp?key=x", {"email": email, "password": "Attackers-pass-1"})
    squatter = firebase.find(email)
    firebase.change(squatter, email_verified=True)  # even a confirmed one
    assert login(client, email, "Attackers-pass-1").status_code == 401
    assert login(client, email).status_code == 200 and account(email)["uid"] != squatter
    assert login(client, email, "Attackers-pass-1").status_code == 401
    tool.call("/identitytoolkit.googleapis.com/v1/accounts:signUp?key=x", {"email": "only-there@example.com", "password": PASSWORD})
    assert login(client, "only-there@example.com").status_code == 401


def test_duplicate_signup_changes_and_reveals_nothing(client):
    email = "twice@example.com"
    tool_before = start(client, email)
    post(client, "confirm-link", code=tool.links(email, "VERIFY_EMAIL")[-1], password=PASSWORD)
    no_waiting(email)
    before, sent = account(email), len(tool.links(email, "VERIFY_EMAIL"))
    again = start(client, email, password="Attackers-pass-1", name="Somebody Else")
    assert (again.status_code, again.json()) == (tool_before.status_code, tool_before.json())
    assert account(email) == before and len(tool.links(email, "VERIFY_EMAIL")) == sent and login(client, email).status_code == 200
    with SessionLocal() as db:
        assert db.query(User).filter(User.email == email).count() == 1


def test_resending_is_limited_and_alike_for_every_address(client):
    email = "again@example.com"
    start(client, email)
    assert post(client, "resend-link", email=email).status_code == 429  # one a minute
    answers = []
    for address in (email, "never-seen@example.com"):
        no_waiting(address)
        for _ in range(5):
            answers.append(post(client, "resend-link", email=address))
            no_waiting(address)
    assert [a.status_code for a in answers] == [200, 200, 200, 200, 429, 200, 200, 200, 200, 200]  # five an hour, sign-up included
    assert answers[0].json() == answers[5].json() and not tool.links("never-seen@example.com", "VERIFY_EMAIL")
    assert post(client, "confirm-link", code=tool.links(email, "VERIFY_EMAIL")[-1], password=PASSWORD).status_code == 201


def test_weak_and_missing_input(client):
    assert start(client, "weak@example.com", password="short").status_code == 400
    assert start(client, "not-an-address").status_code == 400
    assert post(client, "signup-link", email="noname@example.com", password=PASSWORD).status_code == 422


# ------------------------------------------------------------------------------------------ reset, change, sign out
def test_reset_by_link(client, signup):
    email = "forgot@outlook.example"
    start(client, email)
    r = post(client, "confirm-link", code=tool.links(email, "VERIFY_EMAIL")[-1], password=PASSWORD)
    old = Api(client, r.json()["access_token"], r.json()["user"])
    unknown, known = post(client, "forgot-password", email="nobody-here@example.com"), post(client, "forgot-password", email=email)
    assert unknown.json() == known.json() and unknown.status_code == known.status_code == 200
    code = tool.links(email, "PASSWORD_RESET")[-1]
    assert post(client, "check-link", code=code).json() == {"kind": "reset", "email": email}
    assert post(client, "reset-link", code=code, new_password="short").status_code == 400  # does not use up the link
    assert post(client, "confirm-link", code=code, password=PASSWORD).status_code == 400
    r = post(client, "reset-link", code=code, new_password=NEW)
    assert r.status_code == 200
    old.get("/auth/me", 401)  # every earlier session ended
    Api(client, r.json()["access_token"], r.json()["user"]).get("/auth/me")
    assert login(client, email).status_code == 401 and login(client, email, NEW).status_code == 200
    assert post(client, "reset-link", code=code, new_password="Third-pass-9").status_code == 400


def test_reset_confirms_a_signup_that_was_never_finished(client):
    email = "unfinished@example.com"
    start(client, email)
    post(client, "forgot-password", email=email)
    assert post(client, "reset-link", code=tool.links(email, "PASSWORD_RESET")[-1], new_password=NEW).status_code == 200
    assert login(client, email, NEW).status_code == 200


def test_password_changed_on_firebases_own_page(client):
    email = "elsewhere@example.com"
    start(client, email)
    r = post(client, "confirm-link", code=tool.links(email, "VERIFY_EMAIL")[-1], password=PASSWORD)
    old = Api(client, r.json()["access_token"], r.json()["user"])
    firebase.change(account(email)["uid"], password=NEW)
    assert login(client, email).status_code == 401 and login(client, email, NEW).status_code == 200
    old.get("/auth/me", 401)


def test_change_password(client):
    email = "change-fb@example.com"
    start(client, email)
    r = post(client, "confirm-link", code=tool.links(email, "VERIFY_EMAIL")[-1], password=PASSWORD)
    u = Api(client, r.json()["access_token"], r.json()["user"])
    u.post("/auth/change-password", 400, json={"current_password": "wrong-one", "new_password": NEW})
    u.post("/auth/change-password", json={"current_password": PASSWORD, "new_password": NEW})
    u.get("/auth/me", 401)
    assert login(client, email).status_code == 401 and login(client, email, NEW).status_code == 200


@pytest.mark.parametrize("provider", ["local", "firebase"])
def test_signing_out_ends_only_this_session(client, monkeypatch, provider):
    email = f"leaving-{provider}@example.com"
    a = made_with_codes(client, monkeypatch, email)
    switch(monkeypatch, provider)
    b = Api(client, login(client, email).json()["access_token"], a.user)
    a.post("/auth/logout")
    a.get("/auth/me", 401)
    a.post("/auth/logout", 401)
    b.get("/auth/me")


# ------------------------------------------------------------------------------------------ over Firebase's own page
def tick():
    time.sleep(1.1)  # Firebase notes the time of a password change in whole seconds


def finish(client, mail, password=PASSWORD):
    return post(client, "finish-link", mail=mail, password=password)


def test_confirming_on_firebases_page(client):
    email = "page@gmail.example"
    start(client, email)
    early = tool.secrets_sent(email)[-1]
    assert post(client, "check-back", mail=early).json() == {"kind": "confirm", "email": email}
    r = finish(client, early)  # the secret alone is not enough: Firebase must have confirmed the address
    assert r.status_code == 400 and "not confirmed yet" in r.json()["detail"]
    mail = tool.on_firebases_page(email, "VERIFY_EMAIL")
    assert login(client, email).status_code == 403 and not account(email)["verified"]  # nor is Firebase's word without the secret
    assert finish(client, mail, "not-the-password").status_code == 400
    r = finish(client, mail)
    assert r.status_code == 200 and r.json()["user"]["is_verified"]
    Api(client, r.json()["access_token"], r.json()["user"]).get("/projects")
    assert login(client, email).status_code == 200
    for path, extra in (("check-back", {}), ("finish-link", {"password": PASSWORD})):
        assert post(client, path, mail=mail, **extra).status_code == 400  # once only
        assert post(client, path, mail="x" * 43, **extra).status_code == 400


def test_a_click_by_the_owner_gives_a_stranger_nothing(client):
    email = "victim-page@example.com"
    start(client, email, password="Attackers-pass-1")
    mail = tool.on_firebases_page(email, "VERIFY_EMAIL")  # the owner opens the link in their inbox
    assert login(client, email, "Attackers-pass-1").status_code == 403 and not account(email)["verified"]
    assert finish(client, mail, "my-own-guess").status_code == 400
    no_waiting(email)
    start(client, email)  # the owner signs up properly, although Firebase counts the address as confirmed already
    assert login(client, email, "Attackers-pass-1").status_code == 401 and login(client, email).status_code == 403
    assert finish(client, mail, "Attackers-pass-1").status_code == 400
    r = finish(client, tool.on_firebases_page(email, "VERIFY_EMAIL"))
    assert r.status_code == 200 and login(client, email).status_code == 200 and login(client, email, "Attackers-pass-1").status_code == 401


def test_resetting_on_firebases_page(client):
    email = "page-reset@example.com"
    old = tool.sign_up(client, email, "Page Reset")
    tick()
    post(client, "forgot-password", email=email)
    mail = tool.secrets_sent(email)[-1]
    assert post(client, "check-back", mail=mail).json() == {"kind": "reset", "email": email}
    for guess in (PASSWORD, NEW):  # not even with the old password: nothing was changed yet
        assert finish(client, mail, guess).status_code == 400
    old.get("/auth/me")
    tool.on_firebases_page(email, "PASSWORD_RESET", NEW)
    assert finish(client, mail, PASSWORD).status_code == 400
    r = finish(client, mail, NEW)
    assert r.status_code == 200
    old.get("/auth/me", 401)
    Api(client, r.json()["access_token"], r.json()["user"]).get("/auth/me")
    assert login(client, email).status_code == 401 and login(client, email, NEW).status_code == 200
    assert finish(client, mail, NEW).status_code == 400


def test_reset_without_pressing_continue(client):
    """Closing Firebase's page must neither lock the person out nor leave other sessions open."""
    email = "no-continue@example.com"
    old = tool.sign_up(client, email, "No Continue")
    tick()
    post(client, "forgot-password", email=email)
    tool.on_firebases_page(email, "PASSWORD_RESET", NEW)
    old.get("/auth/me", 401)  # without anybody signing in
    assert login(client, email).status_code == 401 and login(client, email, NEW).status_code == 200


def test_open_reset_is_asked_about_once_a_minute_and_survives_an_outage(client, monkeypatch):
    email = "patient@example.com"
    u = tool.sign_up(client, email, "Pa Tient")
    tick()
    u.get("/auth/me")
    asked, real = [], firebase.look
    post(client, "forgot-password", email=email)
    monkeypatch.setattr(firebase, "look", lambda uid: asked.append(uid) or real(uid))
    for _ in range(4):
        u.get("/auth/me")
    assert len(asked) == 1
    with SessionLocal() as db:
        db.query(MailLink).update({"checked_at": None})
        db.commit()
    monkeypatch.setenv("FIREBASE_AUTH_EMULATOR_HOST", "127.0.0.1:9")
    monkeypatch.setattr(firebase, "look", lambda uid: (_ for _ in ()).throw(firebase.FirebaseError("URLError")))
    u.get("/auth/me")


def test_own_password_change_is_not_taken_for_a_reset(client):
    email = "both-ways@example.com"
    u = tool.sign_up(client, email, "Both Ways")
    post(client, "forgot-password", email=email)  # asked for, never used
    mail = tool.secrets_sent(email)[-1]
    tick()
    r = u.post("/auth/change-password", json={"current_password": PASSWORD, "new_password": NEW})
    now = Api(client, login(client, email, NEW).json()["access_token"], u.user)
    now.get("/auth/me")
    assert finish(client, mail, NEW).status_code == 400 and r is not None


def test_reset_on_firebases_page_confirms_a_waiting_signup(client):
    email = "page-unfinished@example.com"
    start(client, email)
    tick()
    post(client, "forgot-password", email=email)
    mail = tool.on_firebases_page(email, "PASSWORD_RESET", NEW)
    assert login(client, email, NEW).status_code == 403
    assert finish(client, mail, NEW).status_code == 200 and login(client, email, NEW).status_code == 200


@pytest.mark.parametrize("route", ["finish-link", "confirm-link"])
def test_reset_asked_for_before_confirming(client, route):
    email = f"hasty-{route}@example.com"
    start(client, email)
    post(client, "forgot-password", email=email)
    tick()
    if route == "finish-link":
        r = finish(client, tool.on_firebases_page(email, "VERIFY_EMAIL"))
    else:
        r = post(client, route, code=tool.links(email, "VERIFY_EMAIL")[-1], password=PASSWORD)
    me = Api(client, r.json()["access_token"], r.json()["user"])
    me.get("/auth/me")  # confirming is not mistaken for a reset
    with SessionLocal() as db:
        db.query(MailLink).update({"checked_at": None})
        db.commit()
    tick()
    tool.on_firebases_page(email, "PASSWORD_RESET", NEW)  # the earlier email is used after all
    me.get("/auth/me", 401)
    assert login(client, email, NEW).status_code == 200


def test_existing_account_that_resets_before_its_first_sign_in(client, monkeypatch):
    email = "page-veteran@example.com"
    old = made_with_codes(client, monkeypatch, email)
    tick()
    post(client, "forgot-password", email=email)
    tick()
    tool.on_firebases_page(email, "PASSWORD_RESET", NEW)
    r = login(client, email, NEW)  # did not press Continue
    assert r.status_code == 200 and r.json()["user"]["id"] == old.user["id"] and login(client, email).status_code == 401
    old.get("/auth/me", 401)


def test_old_mail_links_expire_and_belong_to_active_people(client):
    email = "stale-link@example.com"
    start(client, email)
    mail = tool.on_firebases_page(email, "VERIFY_EMAIL")
    for change in ({"expires_at": datetime.utcnow() - timedelta(seconds=1)},):
        with SessionLocal() as db:
            db.query(MailLink).filter(MailLink.user_id == account(email)["id"]).update(change)
            db.commit()
        assert finish(client, mail).status_code == 400
    with SessionLocal() as db:
        db.query(MailLink).filter(MailLink.user_id == account(email)["id"]).update({"expires_at": datetime.utcnow() + timedelta(days=1)})
        db.query(User).filter(User.email == email).update({"is_active": False})
        db.commit()
    assert finish(client, mail).status_code == 400
    with SessionLocal() as db:
        assert mail not in str([(m.fingerprint, m.kind) for m in db.query(MailLink)])  # only a fingerprint is kept


# ------------------------------------------------------------------------------------------ deleted in Firebase's console
def test_deleted_account_comes_back_with_a_reset(client):
    email = "deleted@example.com"
    u = tool.sign_up(client, email, "De Leted")
    project = u.post("/projects", 201, json=project_payload(name="Deleted Towers"))
    before = account(email)
    firebase.delete(before["uid"])
    assert login(client, email).status_code == 401
    tool.call("/identitytoolkit.googleapis.com/v1/accounts:signUp?key=x", {"email": email, "password": "Attackers-pass-1"}, admin=False)
    assert login(client, email, "Attackers-pass-1").status_code == 401  # a stranger who takes the free address gets nothing
    post(client, "forgot-password", email=email)
    after = account(email)
    assert after["uid"] not in (None, before["uid"]) and {**after, "uid": 0} == {**before, "uid": 0}
    for old in (PASSWORD, "Attackers-pass-1"):  # asking is not enough, the inbox counts
        assert login(client, email, old).status_code == 401
    tick()
    r = finish(client, tool.on_firebases_page(email, "PASSWORD_RESET", NEW), NEW)
    assert r.status_code == 200 and r.json()["user"]["id"] == before["id"]
    now = Api(client, r.json()["access_token"], r.json()["user"])
    assert now.get(f"/projects/{project['id']}")["role"] == "owner"
    assert login(client, email, NEW).status_code == 200 and login(client, email).status_code == 401
    u.get("/auth/me", 401)


def test_emails_from_before_the_deletion_are_worthless(client):
    email = "deleted-late@example.com"
    tool.sign_up(client, email, "De Late")
    post(client, "forgot-password", email=email)
    tick()
    early = tool.on_firebases_page(email, "PASSWORD_RESET", NEW)
    firebase.delete(account(email)["uid"])
    assert finish(client, early, NEW).status_code == 400 and login(client, email, NEW).status_code == 401
    no_waiting(email)
    post(client, "forgot-password", email=email)
    assert finish(client, early, NEW).status_code == 400
    tick()
    assert finish(client, tool.on_firebases_page(email, "PASSWORD_RESET", "Third-pass-9"), "Third-pass-9").status_code == 200


def test_deleted_before_confirming(client):
    email = "deleted-early@example.com"
    start(client, email)
    firebase.delete(account(email)["uid"])
    no_waiting(email)
    assert post(client, "resend-link", email=email).status_code == 200
    assert login(client, email).status_code == 403
    assert finish(client, tool.on_firebases_page(email, "VERIFY_EMAIL")).status_code == 200 and login(client, email).status_code == 200


def test_deleted_while_the_newest_password_is_here(client, monkeypatch):
    email = "deleted-stale@example.com"
    made_with_codes(client, monkeypatch, email)
    post(client, "forgot-password", email=email)  # makes the Firebase account, with a password nobody knows
    firebase.delete(account(email)["uid"])
    assert login(client, email, "not-the-password").status_code == 401
    assert login(client, email).status_code == 200 and login(client, email).status_code == 200


def test_disabled_at_firebase_stays_out(client):
    email = "disabled@example.com"
    tool.sign_up(client, email, "Dis Abled")
    uid = account(email)["uid"]
    firebase.change(uid, disabled=True)
    post(client, "forgot-password", email=email)
    assert login(client, email).status_code == 401 and account(email)["uid"] == uid


# ------------------------------------------------------------------------------------------ accounts from before
def test_existing_account_moves_at_the_first_sign_in(client, monkeypatch):
    email = "veteran@example.com"
    old = made_with_codes(client, monkeypatch, email)
    project = old.post("/projects", 201, json=project_payload(name="Veteran Towers"))
    before = account(email)
    assert before["uid"] is None
    assert login(client, email, "not-the-password").status_code == 401 and account(email)["uid"] is None
    r = login(client, email)
    after = account(email)
    assert r.status_code == 200 and after["uid"] and {**after, "uid": None} == before  # same number, role and hash
    now = Api(client, r.json()["access_token"], r.json()["user"])
    assert now.get(f"/projects/{project['id']}")["role"] == "owner"
    old.get("/auth/me")  # nobody is signed out by the move
    assert login(client, email).status_code == 200 and account(email)["uid"] == after["uid"]
    with SessionLocal() as db:
        assert db.query(AuditLog).filter(AuditLog.user_id == after["id"], AuditLog.action == "Account linked").count() == 1


def test_existing_account_that_forgot_the_password(client, monkeypatch):
    email = "forgetful@example.com"
    old = made_with_codes(client, monkeypatch, email)
    project = old.post("/projects", 201, json=project_payload(name="Forgetful Towers"))
    post(client, "forgot-password", email=email)
    r = post(client, "reset-link", code=tool.links(email, "PASSWORD_RESET")[-1], new_password=NEW)
    assert r.status_code == 200 and r.json()["user"]["id"] == old.user["id"]
    assert Api(client, r.json()["access_token"], r.json()["user"]).get(f"/projects/{project['id']}")["role"] == "owner"


def test_old_password_still_works_after_asking_for_a_reset(client, monkeypatch):
    email = "remembered@example.com"
    made_with_codes(client, monkeypatch, email)
    post(client, "forgot-password", email=email)
    assert login(client, email, "not-the-password").status_code == 401
    assert login(client, email).status_code == 200 and login(client, email).status_code == 200


def test_existing_account_cannot_be_signed_up_again(client, monkeypatch):
    email = "already@example.com"
    made_with_codes(client, monkeypatch, email)
    no_waiting(email)
    before = account(email)
    assert start(client, email, password="Attackers-pass-1").status_code == 200
    assert account(email) == before and not tool.links(email, "VERIFY_EMAIL") and login(client, email).status_code == 200


def test_suspended_account_stays_out(client, monkeypatch):
    email = "suspended@example.com"
    u = made_with_codes(client, monkeypatch, email)
    login(client, email)
    with SessionLocal() as db:
        db.query(User).filter(User.email == email).update({"is_active": False})
        db.commit()
    assert login(client, email).status_code == 403
    u.get("/auth/me", 403)  # at once, not when a token runs out
    post(client, "forgot-password", email=email)
    assert not tool.links(email, "PASSWORD_RESET")


def test_going_back_and_forth_locks_nobody_out(client, monkeypatch):
    email = "rollback@example.com"
    start(client, email)
    post(client, "confirm-link", code=tool.links(email, "VERIFY_EMAIL")[-1], password=PASSWORD)
    post(client, "forgot-password", email=email)
    post(client, "reset-link", code=tool.links(email, "PASSWORD_RESET")[-1], new_password=NEW)
    switch(monkeypatch, "local")  # going back: the newest password works
    r = login(client, email, NEW)
    assert r.status_code == 200 and login(client, email).status_code == 401
    assert post(client, "signup-link", email="x@example.com", full_name="X Y", password=PASSWORD).status_code == 404
    Api(client, r.json()["access_token"], r.json()["user"]).post("/auth/change-password", json={"current_password": NEW, "new_password": "Third-pass-9"})
    switch(monkeypatch, "firebase")  # and forward again: the one chosen meanwhile works, the old one does not
    assert login(client, email, NEW).status_code == 401
    assert login(client, email, "Third-pass-9").status_code == 200 and login(client, email, NEW).status_code == 401


# ------------------------------------------------------------------------------------------ roles and invitations
def test_roles_and_invitations_hold(client, monkeypatch):
    owner = made_with_codes(client, monkeypatch, "boss@example.com", "Bea Boss")
    project = owner.post("/projects", 201, json=project_payload(name="Role Towers"))
    pid = project["id"]
    owner.post(f"/projects/{pid}/invites", 201, json={"email": "hired@example.com", "role": "contractor", "work_zones": ["Tower A"]})
    outsider, hired = tool.sign_up(client, "stranger@example.com", "Sam Stranger"), tool.sign_up(client, "hired@example.com", "Hal Hired")
    invite = hired.get("/invites")[0]
    assert outsider.get("/invites") == []
    outsider.post(f"/invites/{invite['id']}/accept", 404)  # someone else's invitation
    hired.get(f"/projects/{pid}", 404)  # nothing before accepting
    hired.post(f"/invites/{invite['id']}/accept")
    hired.post(f"/invites/{invite['id']}/accept", 404)  # once only
    assert hired.get(f"/projects/{pid}")["role"] == "contractor"
    hired.patch(f"/projects/{pid}/members/{hired.user['id']}", 403, json={"role": "admin"})
    hired.get(f"/cameras?project_id={pid}", 403)
    outsider.get(f"/projects/{pid}", 404)
    with SessionLocal() as db:
        assert db.query(ProjectMember).filter(ProjectMember.project_id == pid, ProjectMember.user_id == hired.user["id"]).one().work_zones == ["Tower A"]


def test_invited_person_joins_an_organisation_with_the_link(client, monkeypatch):
    """The invitation proves the address, also for someone whose own sign-up with another password was still waiting."""
    from backend.tests.test_roles import link_for
    owner = made_with_codes(client, monkeypatch, "chief@example.com", "Chi Ef")
    org = owner.post("/orgs", 201, json={"name": "Link Builders"})["id"]
    for email, waiting in (("fresh-hire@example.com", False), ("waiting-hire@example.com", True)):
        if waiting:
            assert start(client, email, "Earlier-pass-5").status_code == 200 and account(email)["uid"]
        owner.post(f"/orgs/{org}/invites", 201, json={"email": email, "role": "sales_manager"})
        r = post(client, "join", token=link_for(email), full_name="Hi Red", password=PASSWORD)
        assert r.status_code == 201, r.text
        for token in (r.json()["access_token"], login(client, email).json()["access_token"]):
            assert client.get("/api/orgs", headers={"Authorization": f"Bearer {token}"}).json()[0]["role"] == "sales_manager"
        assert firebase.look(account(email)["uid"])[0]  # Firebase knows the address is confirmed
        assert login(client, email, "Earlier-pass-5").status_code == 401
        with SessionLocal() as db:
            assert not db.query(MailLink).filter(MailLink.user_id == account(email)["id"]).count()


def test_role_sent_by_the_browser_is_ignored(client):
    email = "climber@example.com"
    client.post("/api/auth/signup-link", json={"email": email, "full_name": "Cli Mber", "password": PASSWORD, "role": "admin", "is_verified": True})
    assert account(email)["role"] == "builder" and not account(email)["verified"]


def test_firebase_token_is_not_a_session(client):
    email = "tokens@example.com"
    tool.sign_up(client, email, "Tok En")
    id_token = firebase._rest("signInWithPassword", {"email": email, "password": PASSWORD, "returnSecureToken": True})["idToken"]
    for bearer in (id_token, "nonsense"):
        assert client.get("/api/projects", headers={"Authorization": f"Bearer {bearer}"}).status_code == 401


# ------------------------------------------------------------------------------------------ signatures, outages, secrets
@pytest.fixture
def real_checks(monkeypatch):
    """Google's library as it works in production, with a key pair made here in place of Google's."""
    import jwt
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from google.oauth2 import id_token as google_tokens
    monkeypatch.delenv("FIREBASE_AUTH_EMULATOR_HOST")
    monkeypatch.setattr(firebase, "_app", None)
    import firebase_admin
    real = firebase_admin.initialize_app
    monkeypatch.setattr(firebase_admin, "initialize_app", lambda c, o, name: real(c, o, name=f"signed-{time.time_ns()}"))
    key, other = (rsa.generate_private_key(public_exponent=65537, key_size=2048) for _ in range(2))
    name, now = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "t")]), datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(1)
            .not_valid_before(now - timedelta(days=1)).not_valid_after(now + timedelta(days=1)).sign(key, hashes.SHA256()))
    monkeypatch.setattr(google_tokens, "_fetch_certs", lambda request, url: {"k1": cert.public_bytes(serialization.Encoding.PEM).decode()})

    def token(sign_with=key, alg="RS256", **over):
        t = int(time.time())
        claims = {"iss": f"https://securetoken.google.com/{tool.PROJECT}", "aud": tool.PROJECT, "sub": "u1", "user_id": "u1",
                  "iat": t - 5, "auth_time": t - 5, "exp": t + 3600, "email": "a@example.com", "email_verified": True, **over}
        return jwt.encode(claims, None if alg == "none" else sign_with, algorithm=alg, headers={"kid": "k1"})
    return token, other


def test_only_genuine_tokens_are_accepted(real_checks):
    token, other_key = real_checks
    assert firebase.verify_token(token())["uid"] == "u1"
    t = int(time.time())
    forged = {"another key": token(sign_with=other_key), "not signed": token(alg="none"), "another project": token(aud="someone-else"),
              "another issuer": token(iss="https://securetoken.google.com/someone-else"), "expired": token(iat=t - 7200, auth_time=t - 7200, exp=t - 3600), "empty": ""}
    for why, value in forged.items():
        with pytest.raises(firebase.FirebaseError):
            firebase.verify_token(value)
            pytest.fail(f"accepted a token that is {why}")


def test_outage_is_an_error_and_not_a_wrong_password(client, monkeypatch):
    email = "outage@example.com"
    u = tool.sign_up(client, email, "Out Age")
    monkeypatch.setenv("FIREBASE_AUTH_EMULATOR_HOST", "127.0.0.1:9")  # nothing answers there
    r = login(client, email)
    assert r.status_code == 503 and "temporarily" in r.json()["detail"]
    u.get("/auth/me")  # people who are signed in keep working


@pytest.mark.parametrize("code, status, words", [
    ("QUOTA_EXCEEDED", 503, "email limit"), ("OPERATION_NOT_ALLOWED", 503, "isn't set up correctly"), ("API", 503, "isn't set up correctly")])
def test_email_that_cannot_go_out_is_not_hidden(client, monkeypatch, code, status, words):
    email, real = f"{code.lower()}@example.com", firebase._rest

    def refuse(method, body):
        if method == "sendOobCode":
            raise firebase.FirebaseError(code)
        return real(method, body)
    monkeypatch.setattr(firebase, "_rest", refuse)
    start(client, email)  # the attempt runs after the answer, so the next one reports it
    assert words in client.get("/api/auth/email-status").json()["notice"]
    r = post(client, "resend-link", email=email)  # no waiting after a link that never left
    assert r.status_code == status and words in r.json()["detail"]
    monkeypatch.setattr(firebase, "_rest", real)
    post(client, "resend-link", email=email)
    assert client.get("/api/auth/email-status").json()["notice"] is None and tool.links(email, "VERIFY_EMAIL")


def test_secrets_and_passwords_stay_out_of_logs_and_answers(client, monkeypatch, caplog):
    caplog.set_level("DEBUG")
    email = "quiet@example.com"
    tool.sign_up(client, email, "Qui Et")
    login(client, email, "Wrong-secret-1")
    monkeypatch.setenv("FIREBASE_AUTH_EMULATOR_HOST", "127.0.0.1:9")
    text = login(client, email).text + caplog.text
    key = json.loads(settings.FIREBASE_SERVICE_ACCOUNT_JSON)["private_key"][60:100]
    assert PASSWORD not in text and "Wrong-secret-1" not in text and key not in text and "idToken" not in text


@pytest.mark.parametrize("over, words", [
    ({"AUTH_PROVIDER": "google"}, "AUTH_PROVIDER"), ({"FIREBASE_SERVICE_ACCOUNT_JSON": ""}, "FIREBASE_SERVICE_ACCOUNT_JSON"),
    ({"FIREBASE_SERVICE_ACCOUNT_JSON": '{"private_key": "LEAKED"'}, "FIREBASE_SERVICE_ACCOUNT_JSON"), ({"FIREBASE_WEB_API_KEY": ""}, "FIREBASE_WEB_API_KEY"),
    ({"APP_ENV": "production"}, "EMULATOR")])
def test_wrong_settings_stop_the_start_without_leaking(monkeypatch, over, words):
    s = Settings()
    for name, value in {"AUTH_PROVIDER": "firebase", "FIREBASE_SERVICE_ACCOUNT_JSON": tool.service_account(), "FIREBASE_WEB_API_KEY": "k", **over}.items():
        setattr(s, name, value)
    with pytest.raises(RuntimeError, match=words) as e:
        s.check_accounts()
    assert "LEAKED" not in str(e.value)
