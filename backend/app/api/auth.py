import logging

from email_validator import validate_email, EmailNotValidError
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    get_current_user,
)
from backend.app.models.models import User
from backend.app.models.email_verification import EmailVerification
from backend.app.services.email_service import (
    EmailDeliveryError,
    send_signup_otp_email,
)
from backend.app.services.otp_service import (
    OTP_LENGTH,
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
    PasswordReset,
    SignupOtpRequest,
    SignupOtpVerify,
    ResendOtpRequest,
)
from datetime import timedelta

logger = logging.getLogger("buildsmart.auth")

MIN_PASSWORD_LENGTH = 8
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


@router.post("/send-signup-otp")
def send_signup_otp(
    req: SignupOtpRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    email = _normalize_email(req.email)

    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user and existing_user.is_verified:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists. Please log in instead."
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
        raise HTTPException(
            status_code=503,
            detail="We couldn't send the verification email right now. Please try again in a few minutes."
        )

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
            avatar_url=f"https://api.dicebear.com/7.x/initials/svg?seed={full_name}",
            is_active=True,
            is_verified=True,
            email_confirmed_at=now,
        )
        db.add(user)

    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.id), "role": user.role})
    return TokenResponse(access_token=token, token_type="bearer", user=user)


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
    db: Session = Depends(get_db)
):
    email = login_data.email.strip().lower()

    user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not verify_password(
        login_data.password,
        user.password_hash
    ):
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
            detail="Email verification required. Please verify your email OTP to activate your account."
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


@router.post("/forgot-password")
def forgot_password(
    req: PasswordResetRequest,
    db: Session = Depends(get_db)
):

    email = req.email.strip().lower()

    user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    # Don't reveal whether the email exists.
    return {
        "message": (
            "If this email is registered, "
            "a password reset link has been dispatched."
        )
    }


@router.post("/reset-password")
def reset_password(
    req: PasswordReset,
    db: Session = Depends(get_db)
):

    raise HTTPException(
        status_code=501,
        detail="Password reset email service is not configured yet"
    )
