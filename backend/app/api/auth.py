import logging

from email_validator import validate_email, EmailNotValidError
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.database import SessionLocal, get_db
from backend.app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    get_current_user,
)
from backend.app.models.models import User
from backend.app.models.email_verification import EmailVerification
from backend.app.models.safety import PasswordReset
from backend.app.services.email_service import (
    TESTING_NOTICE,
    EmailDeliveryError,
    current_fault,
    email_is_configured,
    missing_settings,
    send_code_email,
    send_signup_otp_email,
    using_testing_sender,
)
from backend.app.services.organisations import accept, create_organisation, find_invite
from backend.app.services.otp_service import (
    OTP_LENGTH,
    SlidingWindowLimiter,
    generate_otp,
    hash_otp,
    otp_matches,
    utcnow,
    ip_send_limiter,
    ip_verify_limiter,
)
from backend.app.schemas.schemas import (
    UserCreate,
    UserLogin,
    UserResponse,
    TokenResponse,
    PasswordResetRequest,
    SignupOtpRequest,
    SignupOtpVerify,
    ResendOtpRequest,
)
from datetime import datetime, timedelta, timezone

import jwt

from backend.app.core.security import oauth2_scheme, session_fingerprint
from backend.app.models.identity import EndedSession, UserIdentity
from backend.app.services import accounts, firebase_auth as firebase
from backend.app.services.accounts import revoke_tokens as _revoke_tokens
from backend.app.services.audit import audit

logger = logging.getLogger("buildsmart.auth")

MIN_PASSWORD_LENGTH = 8
login_email_limiter = SlidingWindowLimiter(10, 900)
login_ip_limiter = SlidingWindowLimiter(60, 900)
SELF_SIGNUP_ROLE = "builder"  # self-service signups can never choose a privileged role

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


def _client_ip(request: Request) -> str:
    # Render sits behind Cloudflare, which overwrites CF-Connecting-IP with the real client.
    return (
        request.headers.get("cf-connecting-ip")
        or (request.client.host if request.client else "unknown")
    )


def _normalize_email(raw: str) -> str:
    try:
        return validate_email((raw or "").strip(), check_deliverability=False).normalized.lower()
    except EmailNotValidError:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")


def _verification_row(db: Session, email: str, lock: bool = False):
    q = db.query(EmailVerification).filter(EmailVerification.email == email)
    if lock:
        q = q.with_for_update()  # serialises concurrent verify attempts on PostgreSQL
    return q.first()


@router.get("/email-status")
def email_status():
    """Shown before someone fills in the sign-up form, so nobody finds out at the last step that no code can reach them.
    `method` tells the page whether this server works with codes or with links."""
    if firebase.enabled():
        return {"notice": firebase.current_fault(), "method": "link"}
    return {"notice": current_fault() or (TESTING_NOTICE if using_testing_sender() else None), "method": "code"}


@router.post("/send-signup-otp")
def send_signup_otp(
    req: SignupOtpRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    if firebase.enabled():
        raise HTTPException(409, "Sign-up now works with a link instead of a code. Please reload the page.")
    email = _normalize_email(req.email)

    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user and existing_user.is_verified:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists. Please log in instead."
        )

    if not email_is_configured():
        logger.error("Sign-up refused: email is not set up, missing: %s", ", ".join(missing_settings()))
        raise HTTPException(
            status_code=503,
            detail="New accounts can't be created yet because this server isn't set up to send email. Please contact the site's administrator."
        )

    now = utcnow()
    row = _verification_row(db, email)

    if row and row.last_sent_at:
        elapsed = (now - row.last_sent_at).total_seconds()
        if elapsed < settings.OTP_RESEND_COOLDOWN_SECONDS:
            remaining = int(settings.OTP_RESEND_COOLDOWN_SECONDS - elapsed) + 1
            raise HTTPException(
                status_code=429,
                detail=f"Please wait {remaining} seconds before requesting a new code.",
                headers={"Retry-After": str(remaining)},
            )

    window_start = row.send_window_start if row else None
    send_count = row.send_count if row else 0
    if not window_start or (now - window_start).total_seconds() >= 3600:
        window_start, send_count = now, 0
    if send_count >= settings.OTP_MAX_SENDS_PER_HOUR:
        raise HTTPException(
            status_code=429,
            detail="Too many verification codes requested for this email. Please try again in an hour."
        )

    if not ip_send_limiter.hit(_client_ip(request)):
        raise HTTPException(
            status_code=429,
            detail="Too many verification requests from your network. Please try again later."
        )

    code = generate_otp()
    try:
        send_signup_otp_email(
            email, code, req.full_name,
            expires_minutes=max(1, settings.OTP_EXPIRY_SECONDS // 60),
        )
    except EmailDeliveryError as e:
        # Never log the code; the provider error is safe to log.
        logger.error("Signup OTP email delivery failed: %s", e)
        # Nothing is stored, so an earlier code keeps working and there is no waiting time for a code that never left.
        raise HTTPException(status_code={"testing": 403, "recipient": 400}.get(e.reason, 503), detail=e.public)

    if not row:
        row = EmailVerification(email=email)
        db.add(row)
    row.otp_hash = hash_otp(email, code)  # a new code always invalidates the previous one
    row.expires_at = now + timedelta(seconds=settings.OTP_EXPIRY_SECONDS)
    row.attempts_left = settings.OTP_MAX_ATTEMPTS
    row.last_sent_at = now
    row.send_window_start = window_start
    row.send_count = send_count + 1
    db.commit()

    return {
        "success": True,
        "message": "A 6-digit verification code has been sent to your email.",
        "expires_in": settings.OTP_EXPIRY_SECONDS,
        "cooldown": settings.OTP_RESEND_COOLDOWN_SECONDS,
    }


@router.post("/resend-signup-otp")
def resend_signup_otp(
    req: ResendOtpRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    return send_signup_otp(SignupOtpRequest(email=req.email, full_name=req.full_name), request, db)


@router.post("/verify-signup-otp", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def verify_signup_otp(
    payload: SignupOtpVerify,
    request: Request,
    db: Session = Depends(get_db)
):
    email = _normalize_email(payload.email)
    code = (payload.otp or "").strip()
    full_name = (payload.full_name or "").strip()

    if not ip_verify_limiter.hit(_client_ip(request)):
        raise HTTPException(status_code=429, detail="Too many attempts. Please try again later.")
    if len(code) != OTP_LENGTH or not code.isdigit():
        raise HTTPException(status_code=400, detail="Please enter the 6-digit code from your email.")
    if not full_name:
        raise HTTPException(status_code=400, detail="Full name is required.")
    if len(payload.password or "") < MIN_PASSWORD_LENGTH:
        raise HTTPException(
            status_code=400,
            detail=f"Password must be at least {MIN_PASSWORD_LENGTH} characters long."
        )

    organisation = None
    if payload.organisation:
        from backend.app.api.organisations import OrgFields
        try:
            organisation = OrgFields(**payload.organisation)
        except ValidationError as e:
            # Before the code is used up, so the form can be corrected.
            raise HTTPException(status_code=422, detail=f"Organisation details: {e.errors()[0]['loc'][-1]}: {e.errors()[0]['msg']}")

    row = _verification_row(db, email, lock=True)
    if not row or not row.otp_hash:
        raise HTTPException(
            status_code=400,
            detail="No active verification code for this email. Please request a new code."
        )

    if utcnow() > row.expires_at:
        row.otp_hash = None
        db.commit()
        raise HTTPException(
            status_code=400,
            detail="This verification code has expired. Please request a new code."
        )

    if row.attempts_left <= 0:
        row.otp_hash = None
        db.commit()
        raise HTTPException(
            status_code=429,
            detail="Too many incorrect attempts. Please request a new code."
        )

    if not otp_matches(email, code, row.otp_hash):
        row.attempts_left -= 1
        if row.attempts_left <= 0:
            row.otp_hash = None
            db.commit()
            raise HTTPException(
                status_code=429,
                detail="Too many incorrect attempts. Please request a new code."
            )
        db.commit()
        raise HTTPException(
            status_code=400,
            detail=f"Incorrect code. {row.attempts_left} attempt(s) left."
        )

    # Code is valid: consume it in the same transaction that creates/activates the account,
    # so it can never be used twice.
    row.otp_hash = None
    row.expires_at = None
    row.attempts_left = 0

    now = utcnow()
    user = db.query(User).filter(User.email == email).first()
    if user and user.is_verified:
        db.commit()
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists. Please log in instead."
        )

    if user:
        # Legacy unverified account: ownership of the inbox is now proven.
        user.password_hash = get_password_hash(payload.password)
        user.full_name = full_name
        user.is_verified = True
        user.email_confirmed_at = now
    else:
        user = User(
            email=email,
            password_hash=get_password_hash(payload.password),
            full_name=full_name,
            role=SELF_SIGNUP_ROLE,
            phone=payload.phone,
            is_active=True,
            is_verified=True,
            email_confirmed_at=now,
        )
        db.add(user)
    if organisation:
        db.flush()
        fields = organisation.model_dump()
        create_organisation(db, user, name=fields.pop("name"), title=payload.title.strip(), focus=payload.focus, **fields)

    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.id), "role": user.role})
    return TokenResponse(access_token=token, token_type="bearer", user=user)


class InvitedSignup(BaseModel):
    token: str = Field(max_length=200)
    full_name: str = Field(min_length=2, max_length=120)
    password: str
    phone: str | None = Field(None, max_length=40)


@router.post("/join", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def join_by_invitation(body: InvitedSignup, request: Request, db: Session = Depends(get_db)):
    """The link was sent to the invited address only, so opening it proves the inbox belongs to this person."""
    if not ip_verify_limiter.hit(_client_ip(request)):
        raise HTTPException(429, "Too many attempts. Please try again later.")
    _check_password(body.password)
    invite = find_invite(db, body.token)
    user = db.query(User).filter(User.email == invite.email).first()
    if user and user.is_verified:
        raise HTTPException(409, "You already have an account with this address. Sign in to accept the invitation.")
    if not user:
        user = User(email=invite.email, role=SELF_SIGNUP_ROLE, is_active=True)
        db.add(user)
    user.password_hash, user.full_name, user.phone = get_password_hash(body.password), body.full_name.strip(), body.phone
    user.is_verified, user.email_confirmed_at = True, utcnow()
    db.flush()
    # Firebase, when used, gets the new password at the next sign-in. A sign-up started earlier must not be finished on top of this one.
    db.query(UserIdentity).filter(UserIdentity.user_id == user.id).update({"password_stale": True})
    accounts.forget_links(db, user.id)
    accept(db, invite, user)
    db.commit()
    return _token(user)


@router.post("/register", status_code=status.HTTP_410_GONE)
def register(user_in: UserCreate):
    """
    Retired: it created verified accounts without proving email ownership and let the
    caller choose any role (including admin). Use /send-signup-otp + /verify-signup-otp.
    """
    raise HTTPException(
        status_code=status.HTTP_410_GONE,
        detail="Direct registration is disabled. Please sign up with email verification."
    )


@router.post(
    "/login",
    response_model=TokenResponse
)
def login(
    login_data: UserLogin,
    request: Request,
    db: Session = Depends(get_db)
):
    email = login_data.email.strip().lower()

    # Two limits: one per account, one per network, so neither guessing style is practical.
    if not login_email_limiter.hit(email) or not login_ip_limiter.hit(_client_ip(request)):
        raise HTTPException(status_code=429, detail="Too many sign-in attempts. Please wait 15 minutes and try again.")

    if firebase.enabled():
        try:
            user = accounts.sign_in(db, email, login_data.password)
        except firebase.FirebaseError as e:
            logger.error("Sign-in not possible: %s", e.code)
            raise HTTPException(e.status, e.public)
    else:
        user = db.query(User).filter(User.email == email).first()
        if user and not verify_password(login_data.password, user.password_hash):
            user = None

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account has been deactivated"
        )

    if not getattr(user, "is_verified", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email verification required. Open the link we sent you and press Continue there." if firebase.enabled()
            else "Email verification required. Please verify your email OTP to activate your account."
        )

    token = create_access_token(
        {
            "sub": str(user.id),
            "role": user.role,
        }
    )

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=user
    )


@router.get(
    "/me",
    response_model=UserResponse
)
def get_me(
    current_user: User = Depends(get_current_user)
):
    return current_user


class ProfilePatch(BaseModel):
    full_name: str | None = Field(None, min_length=2, max_length=120)
    phone: str | None = Field(None, max_length=40)


class PasswordChange(BaseModel):
    current_password: str
    new_password: str


class ResetConfirm(BaseModel):
    email: str
    otp: str
    new_password: str


def _check_password(password: str) -> None:
    if len(password or "") < MIN_PASSWORD_LENGTH:
        raise HTTPException(400, f"Password must be at least {MIN_PASSWORD_LENGTH} characters long.")


def _token(user: User) -> TokenResponse:
    return TokenResponse(access_token=create_access_token({"sub": str(user.id), "role": user.role}), token_type="bearer", user=user)


@router.patch("/me", response_model=UserResponse)
def update_me(body: ProfilePatch, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if body.full_name is not None:
        user.full_name = body.full_name.strip()
    if body.phone is not None:
        user.phone = body.phone.strip() or None
    db.commit()
    return user


@router.post("/change-password", response_model=TokenResponse)
def change_password(body: PasswordChange, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Ends every other session and returns a new token for this one."""
    if not login_email_limiter.hit(f"change:{user.id}"):
        raise HTTPException(429, "Too many attempts. Please wait 15 minutes and try again.")
    try:
        if firebase.enabled():
            current = accounts.sign_in(db, user.email, body.current_password)
        else:
            current = verify_password(body.current_password, user.password_hash)
        if not current:
            raise HTTPException(400, "Your current password is not correct.")
        _check_password(body.new_password)
        accounts.set_password(db, user, body.new_password)
    except firebase.FirebaseError as e:
        logger.error("Password not changed: %s", e.code)
        db.rollback()
        if e.kind == "weak":
            raise HTTPException(400, "This password is too weak. Please choose a longer one with letters, numbers and symbols.")
        raise HTTPException(e.status, e.public)
    audit(db, user, "Password changed", "Account", None, "Changed the password and signed out other devices")
    db.commit()
    return _token(user)


@router.post("/logout")
def logout(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Ends this session on the server, so a copy of the token is worth nothing."""
    now = utcnow()
    db.query(EndedSession).filter(EndedSession.expires_at < now).delete()
    expires = datetime.fromtimestamp(jwt.decode(token, options={"verify_signature": False})["exp"], timezone.utc).replace(tzinfo=None)
    db.merge(EndedSession(fingerprint=session_fingerprint(token), expires_at=expires))
    db.commit()
    return {"signed_out": True}


@router.post("/logout-all", response_model=TokenResponse)
def logout_everywhere(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _revoke_tokens(db, user.id)
    db.commit()
    return _token(user)


RESET_LINK_SENT = {"message": "If an account exists for this email, a link to choose a new password is on its way. "
                              "Check the spam folder too, and allow a few minutes."}


def _deliver_reset_link(user_id: int, email: str) -> None:
    with SessionLocal() as db:
        try:
            if user := db.get(User, user_id):
                firebase.send_reset(email, accounts.way_back(db, user, "reset"))
        except firebase.FirebaseError as e:
            logger.error("Password reset link not sent: %s", e.code)
            db.rollback()
            db.query(PasswordReset).filter(PasswordReset.email == email).update({"last_sent_at": None})
            db.commit()


RESET_SENT = {"message": "If an account exists for this email, a reset code is on its way."}


def _deliver_reset(email: str, code: str, name: str) -> None:
    try:
        send_code_email(email, code, name, max(1, settings.OTP_EXPIRY_SECONDS // 60))
    except EmailDeliveryError as e:
        logger.error("Password reset email delivery failed: %s", e)
        with SessionLocal() as db:  # the code never left: forget it, and do not make the person wait to try again
            db.query(PasswordReset).filter(PasswordReset.email == email, PasswordReset.otp_hash == hash_otp(f"reset:{email}", code)).update(
                {"otp_hash": None, "last_sent_at": None})
            db.commit()


def _reset_answer():
    """The same for every address, whether or not it has an account."""
    if firebase.enabled():
        return JSONResponse({"detail": fault}, 503) if (fault := firebase.current_fault()) else RESET_LINK_SENT
    if fault := current_fault():
        return JSONResponse({"detail": fault}, 503)  # returned, not raised: raising would cancel the attempt that can clear the fault
    return {"message": "If an account exists for this email, we are trying to send it a reset code. "
                       "This site is still testing its email, so only the site owner's own test address can receive one."} if using_testing_sender() else RESET_SENT


@router.post("/forgot-password")
def forgot_password(req: PasswordResetRequest, request: Request, background: BackgroundTasks, db: Session = Depends(get_db)):
    """The answer is the same whether or not the account exists, and mail is sent after responding so timing does not tell either."""
    email = _normalize_email(req.email)
    if not ip_send_limiter.hit(_client_ip(request)):
        raise HTTPException(429, "Too many requests from your network. Please try again later.")
    if not firebase.enabled() and not email_is_configured():
        logger.error("Password reset refused: email is not set up, missing: %s", ", ".join(missing_settings()))
        raise HTTPException(503, "Passwords can't be reset yet because this server isn't set up to send email. Please contact the site's administrator.")
    user = db.query(User).filter(User.email == email, User.is_active.is_(True)).first()
    if not user:
        return _reset_answer()
    now, row = utcnow(), db.get(PasswordReset, email)
    if not row:
        row = PasswordReset(email=email)
        db.add(row)
    if row.last_sent_at and (now - row.last_sent_at).total_seconds() < settings.OTP_RESEND_COOLDOWN_SECONDS:
        return _reset_answer()
    if not row.send_window_start or (now - row.send_window_start).total_seconds() >= 3600:
        row.send_window_start, row.send_count = now, 0
    if row.send_count >= settings.OTP_MAX_SENDS_PER_HOUR:
        return _reset_answer()
    if firebase.enabled():
        row.last_sent_at, row.send_count, row.attempts_left = now, row.send_count + 1, 0
        db.commit()
        background.add_task(_deliver_reset_link, user.id, email)
        return _reset_answer()
    code = generate_otp()
    row.otp_hash, row.expires_at = hash_otp(f"reset:{email}", code), now + timedelta(seconds=settings.OTP_EXPIRY_SECONDS)
    row.attempts_left, row.last_sent_at, row.send_count = settings.OTP_MAX_ATTEMPTS, now, row.send_count + 1
    db.commit()
    background.add_task(_deliver_reset, email, code, user.full_name)
    return _reset_answer()


@router.post("/reset-password", response_model=TokenResponse)
def reset_password(req: ResetConfirm, request: Request, db: Session = Depends(get_db)):
    email = _normalize_email(req.email)
    if not ip_verify_limiter.hit(_client_ip(request)):
        raise HTTPException(429, "Too many attempts. Please try again later.")
    _check_password(req.new_password)
    invalid = HTTPException(400, "This code is not valid or has expired. Request a new one.")
    row = db.query(PasswordReset).filter(PasswordReset.email == email).with_for_update().first()
    if not row or not row.otp_hash or row.attempts_left <= 0 or utcnow() > row.expires_at:
        raise invalid
    if not otp_matches(f"reset:{email}", (req.otp or "").strip(), row.otp_hash):
        row.attempts_left -= 1
        db.commit()
        raise invalid
    user = db.query(User).filter(User.email == email, User.is_active.is_(True)).first()
    if not user:
        raise invalid
    row.otp_hash, row.attempts_left = None, 0
    try:
        accounts.set_password(db, user, req.new_password)
    except firebase.FirebaseError as e:  # a code from before links were switched on
        db.rollback()
        raise HTTPException(e.status, e.public)
    user.is_verified = True  # the code proved ownership of the inbox
    audit(db, user, "Password reset", "Account", None, "Chose a new password with a code sent by email")
    db.commit()
    return _token(user)
