"""
Sign-up, confirmation and password reset with the links Firebase sends. Only active while AUTH_PROVIDER is firebase.

The links open Firebase's page, which confirms the address or changes the password, and whose "Continue" button leads
back here with a secret from the same email (/check-back, /finish-link). Should Firebase let the project send people
straight to our own page, the links carry Firebase's code instead (/check-link, /confirm-link, /reset-link).

A link alone never signs anyone in: confirming an address also takes the password chosen at sign-up.
Otherwise someone could sign up with another person's address and wait for them to click.
"""
import logging
from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.api.auth import (
    SELF_SIGNUP_ROLE, _check_password, _client_ip, _normalize_email, _token, _verification_row, login_email_limiter,
)
from backend.app.core.config import settings
from backend.app.core.database import SessionLocal, get_db
from backend.app.core.security import get_password_hash, verify_password
from backend.app.models.email_verification import EmailVerification
from backend.app.models.identity import UserIdentity
from backend.app.models.models import User
from backend.app.schemas.schemas import TokenResponse
from backend.app.services import accounts, firebase_auth as firebase
from backend.app.services.audit import audit
from backend.app.services.otp_service import ip_send_limiter, ip_verify_limiter, utcnow

logger = logging.getLogger("buildsmart.auth")


def _only_with_firebase() -> None:
    if not firebase.enabled():
        raise HTTPException(404, "This site uses codes instead of links. Please reload the page.")


router = APIRouter(prefix="/auth", tags=["Authentication"], dependencies=[Depends(_only_with_firebase)])

# The same for every address, so the form cannot be used to find out who has an account.
SENT = {"message": "We are sending a link to this address. If it already has an account, sign in or reset your password instead.",
        "cooldown": settings.OTP_RESEND_COOLDOWN_SECONDS}


class LinkSignup(BaseModel):
    email: str = Field(max_length=320)
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(max_length=200)
    phone: str | None = Field(None, max_length=40)


class LinkRequest(BaseModel):
    email: str = Field(max_length=320)


class LinkCode(BaseModel):
    code: str = Field(min_length=6, max_length=2000)


class LinkConfirm(LinkCode):
    password: str = Field(max_length=200)


class LinkBack(BaseModel):
    mail: str = Field(min_length=20, max_length=200)


class LinkFinish(LinkBack):
    password: str = Field(max_length=200)


class LinkReset(LinkCode):
    new_password: str = Field(max_length=200)


def _may_send(db: Session, email: str, request: Request) -> None:
    """One a minute and a few an hour per address, and a limit per network. Counted for every address alike."""
    now, row = utcnow(), _verification_row(db, email)
    if not row:
        row = EmailVerification(email=email, send_count=0)
        db.add(row)
    if row.last_sent_at and (elapsed := (now - row.last_sent_at).total_seconds()) < settings.OTP_RESEND_COOLDOWN_SECONDS:
        left = int(settings.OTP_RESEND_COOLDOWN_SECONDS - elapsed) + 1
        raise HTTPException(429, f"Please wait {left} seconds before asking for another link.", headers={"Retry-After": str(left)})
    if not row.send_window_start or now - row.send_window_start >= timedelta(hours=1):
        row.send_window_start, row.send_count = now, 0
    if row.send_count >= settings.OTP_MAX_SENDS_PER_HOUR:
        raise HTTPException(429, "Too many links requested for this address. Please try again in an hour.")
    if not ip_send_limiter.hit(_client_ip(request)):
        raise HTTPException(429, "Too many requests from your network. Please try again later.")
    row.last_sent_at, row.send_count = now, row.send_count + 1


def _deliver_confirmation(user_id: int, email: str) -> None:
    with SessionLocal() as db:
        try:
            user = db.get(User, user_id)
            if user and user.is_active and not user.is_verified:
                back = accounts.way_back(db, user, "confirm")
                firebase.send_confirmation(accounts.link(db, user).uid, back)
        except firebase.FirebaseError as e:
            logger.error("Confirmation link not sent: %s", e.code)
            db.rollback()
            db.query(EmailVerification).filter(EmailVerification.email == email).update({"last_sent_at": None})  # no waiting for a link that never left
            db.commit()


def _sent():
    if fault := firebase.current_fault():
        return JSONResponse({"detail": fault}, 503)  # returned, not raised: the attempt that can clear the fault still runs
    return SENT


@router.post("/signup-link")
def signup_link(body: LinkSignup, request: Request, background: BackgroundTasks, db: Session = Depends(get_db)):
    email, name = _normalize_email(body.email), body.full_name.strip()
    _check_password(body.password)
    if len(name) < 2:
        raise HTTPException(400, "Full name is required.")
    _may_send(db, email, request)
    password_hash = get_password_hash(body.password)  # for every address, so the time taken tells nothing
    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(email=email, role=SELF_SIGNUP_ROLE, is_active=True, is_verified=False)
        db.add(user)
    if not user.is_verified and user.is_active:
        # The latest sign-up counts until someone proves the address is theirs.
        user.password_hash, user.full_name, user.phone = password_hash, name, body.phone
        db.flush()
        db.query(UserIdentity).filter(UserIdentity.user_id == user.id).update({"password_stale": True})
        accounts.forget_links(db, user.id, "reset")
        background.add_task(_deliver_confirmation, user.id, email)
    db.commit()
    return _sent()


@router.post("/resend-link")
def resend_link(body: LinkRequest, request: Request, background: BackgroundTasks, db: Session = Depends(get_db)):
    email = _normalize_email(body.email)
    _may_send(db, email, request)
    user = db.query(User).filter(User.email == email, User.is_active.is_(True), User.is_verified.is_(False)).first()
    if user:
        background.add_task(_deliver_confirmation, user.id, email)
    db.commit()
    return _sent()


def _read(code: str, request: Request, kind: str | None = None) -> tuple[str, str]:
    if not ip_verify_limiter.hit(_client_ip(request)):
        raise HTTPException(429, "Too many attempts. Please try again later.")
    try:
        found, email = firebase.read_code(code)
    except firebase.FirebaseError as e:
        raise _refusal(e)
    if found not in ("VERIFY_EMAIL", "PASSWORD_RESET") or kind and found != kind:
        raise HTTPException(400, "This link is for something else. Please ask for a new one.")
    return found, email


def _refusal(e: firebase.FirebaseError) -> HTTPException:
    if e.kind in ("expired", "used", "credentials"):
        return HTTPException(400, "This link has expired. Please ask for a new one." if e.kind == "expired"
                             else "This link has already been used, or a newer one replaced it. Please ask for a new one.")
    if e.kind == "weak":
        return HTTPException(400, "This password is too weak. Please choose a longer one with letters, numbers and symbols.")
    logger.error("Firebase refused: %s", e.code)
    return HTTPException(e.status, e.public)


@router.post("/check-link")
def check_link(body: LinkCode, request: Request):
    """What the page shows before anything is typed. Does not use up the link."""
    kind, email = _read(body.code, request)
    return {"kind": "reset" if kind == "PASSWORD_RESET" else "confirm", "email": email}


@router.post("/confirm-link", response_model=TokenResponse, status_code=201)
def confirm_link(body: LinkConfirm, request: Request, db: Session = Depends(get_db)):
    _, email = _read(body.code, request, "VERIFY_EMAIL")
    user = db.query(User).filter(User.email == email, User.is_active.is_(True)).with_for_update().first()
    if not user:
        raise HTTPException(400, "There is no sign-up waiting for this address. Please create your account again.")
    if user.is_verified:
        raise HTTPException(409, "This address is already confirmed. Please sign in.")
    if not login_email_limiter.hit(f"confirm:{email}"):
        raise HTTPException(429, "Too many attempts. Please wait 15 minutes and try again.")
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(400, "This is not the password chosen at the latest sign-up with this address. "
                                 "If you did not sign up yourself, create your account again.")
    try:
        identity = accounts.link(db, user, body.password)
        if firebase.use_confirmation(body.code) != identity.uid:
            raise HTTPException(400, "This link belongs to an earlier sign-up. Please ask for a new one.")
        firebase.change(identity.uid, password=body.password, email_verified=True)
        identity.password_stale = False
        accounts.changed_here(db, identity)
        claims = firebase.check_password(email, body.password)
    except firebase.FirebaseError as e:
        raise _refusal(e)
    if not claims or claims["uid"] != identity.uid or not claims.get("email_verified"):
        raise HTTPException(503, firebase.TRY_LATER)
    user.is_verified, user.email_confirmed_at = True, utcnow()
    audit(db, user, "Email confirmed", "Account", None, "Confirmed the email address and opened the account")
    db.commit()
    return _token(user)


@router.post("/reset-link", response_model=TokenResponse)
def reset_link(body: LinkReset, request: Request, db: Session = Depends(get_db)):
    _, email = _read(body.code, request, "PASSWORD_RESET")
    _check_password(body.new_password)
    user = db.query(User).filter(User.email == email, User.is_active.is_(True)).with_for_update().first()
    if not user:
        raise HTTPException(400, "This link can't be used. Please ask for a new one.")
    try:
        identity = accounts.link(db, user)
        firebase.use_reset(body.code, body.new_password)  # uses up the link
        accounts.set_password(db, user, body.new_password)
        firebase.change(identity.uid, email_verified=True)
        claims = firebase.check_password(email, body.new_password)
    except firebase.FirebaseError as e:
        db.rollback()
        raise _refusal(e)
    if not claims or claims["uid"] != identity.uid:
        db.rollback()
        raise HTTPException(503, firebase.TRY_LATER)
    if not user.is_verified:
        user.is_verified, user.email_confirmed_at = True, utcnow()  # the link proved the inbox
    audit(db, user, "Password reset", "Account", None, "Chose a new password with a link sent by email")
    db.commit()
    return _token(user)


# ---------------------------------------------------------------- back from Firebase's page
GONE = "This link has already been used or is too old. Try to sign in, or ask for a new link."


@router.post("/check-back")
def check_back(body: LinkBack, request: Request, db: Session = Depends(get_db)):
    if not ip_verify_limiter.hit(_client_ip(request)):
        raise HTTPException(429, "Too many attempts. Please try again later.")
    link, user = accounts.came_back(db, body.mail)
    if not link or link.kind == "confirm" and user.is_verified:
        raise HTTPException(400, GONE)
    return {"kind": link.kind, "email": user.email}


@router.post("/finish-link", response_model=TokenResponse)
def finish_link(body: LinkFinish, request: Request, db: Session = Depends(get_db)):
    """The secret shows the email was read, the password shows who signed up. Both are needed."""
    if not ip_verify_limiter.hit(_client_ip(request)):
        raise HTTPException(429, "Too many attempts. Please try again later.")
    link, user = accounts.came_back(db, body.mail)
    if not link or link.kind == "confirm" and user.is_verified:
        raise HTTPException(400, GONE)
    if not login_email_limiter.hit(f"confirm:{user.email}"):
        raise HTTPException(429, "Too many attempts. Please wait 15 minutes and try again.")
    reset = link.kind == "reset"
    try:
        if reset:
            if wrong := accounts.finish_reset(db, user, body.password):
                raise HTTPException(400, wrong)
            uid = accounts.link(db, user).uid
        else:
            if not verify_password(body.password, user.password_hash):
                raise HTTPException(400, "This is not the password chosen at the latest sign-up with this address. "
                                         "If you did not sign up yourself, create your account again.")
            identity = accounts.link(db, user, body.password)
            uid = identity.uid
            if not firebase.look(uid)[0]:
                raise HTTPException(400, "The address is not confirmed yet. Open the link in the email first, then press Continue there.")
            firebase.change(uid, password=body.password)
            identity.password_stale = False
            accounts.changed_here(db, identity)
        if not user.is_verified:
            firebase.change(uid, email_verified=True)
            user.is_verified, user.email_confirmed_at = True, utcnow()
    except firebase.FirebaseError as e:
        db.rollback()
        raise _refusal(e)
    accounts.forget_links(db, user.id, "confirm")  # a reset email sent earlier may still be used
    audit(db, user, "Password reset" if reset else "Email confirmed", "Account", None,
          "Chose a new password with a link sent by email" if reset else "Confirmed the email address and opened the account")
    db.commit()
    return _token(user)
