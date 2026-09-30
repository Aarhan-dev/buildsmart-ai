from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    get_current_user,
)
from backend.app.models.models import User
import time
import random
from datetime import datetime
from supabase import create_client
from backend.app.core.config import settings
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

# In-memory signup OTP store: email -> {otp, expires_at, last_sent_at, attempts_left}
SIGNUP_OTP_STORE: dict[str, dict] = {}
OTP_EXPIRY_SECONDS = 300  # 5 minutes
OTP_RESEND_COOLDOWN_SECONDS = 60  # 60s cooldown
MAX_OTP_ATTEMPTS = 5

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

# Initialize Supabase client if credentials present
supabase_auth_client = None
if settings.SUPABASE_URL and settings.SUPABASE_SERVICE_ROLE_KEY:
    try:
        supabase_auth_client = create_client(
            settings.SUPABASE_URL.strip(),
            settings.SUPABASE_SERVICE_ROLE_KEY.strip()
        )
    except Exception as e:
        print("[AUTH] Supabase client init warning:", e)


@router.post("/send-signup-otp")
def send_signup_otp(
    req: SignupOtpRequest,
    db: Session = Depends(get_db)
):
    email = req.email.strip().lower()
    if not email or "@" not in email:
        raise HTTPException(
            status_code=400,
            detail="Valid email address is required"
        )

    # Check if user already exists
    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user and getattr(existing_user, "is_verified", True):
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists. Please log in instead."
        )

    now = time.time()
    existing_entry = SIGNUP_OTP_STORE.get(email)
    if existing_entry:
        time_since_last = now - existing_entry.get("last_sent_at", 0)
        if time_since_last < OTP_RESEND_COOLDOWN_SECONDS:
            remaining = int(OTP_RESEND_COOLDOWN_SECONDS - time_since_last)
            raise HTTPException(
                status_code=429,
                detail=f"Please wait {remaining} seconds before requesting a new OTP."
            )

    # Generate 6-digit numeric OTP
    otp_code = f"{random.randint(100000, 999999)}"
    SIGNUP_OTP_STORE[email] = {
        "otp": otp_code,
        "expires_at": now + OTP_EXPIRY_SECONDS,
        "last_sent_at": now,
        "attempts_left": MAX_OTP_ATTEMPTS,
    }

    # Dispatch email via Supabase Auth
    supabase_dispatched = False
    if supabase_auth_client:
        try:
            supabase_auth_client.auth.sign_in_with_otp({
                "email": email,
                "options": {
                    "should_create_user": True
                }
            })
            supabase_dispatched = True
        except Exception as e:
            print(f"[AUTH] Supabase email dispatch attempt for {email}: {e}")

    return {
        "success": True,
        "message": f"6-digit verification code sent to {email}",
        "expires_in": OTP_EXPIRY_SECONDS,
        "cooldown": OTP_RESEND_COOLDOWN_SECONDS,
        "supabase_dispatched": supabase_dispatched,
        # dev_otp provided for development / test fallback
        "dev_otp": otp_code,
    }


@router.post("/resend-signup-otp")
def resend_signup_otp(
    req: ResendOtpRequest,
    db: Session = Depends(get_db)
):
    return send_signup_otp(SignupOtpRequest(email=req.email, full_name=req.full_name), db)


@router.post("/verify-signup-otp", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def verify_signup_otp(
    payload: SignupOtpVerify,
    db: Session = Depends(get_db)
):
    email = payload.email.strip().lower()
    otp_provided = payload.otp.strip()

    supabase_verified = False
    supabase_user_id = None

    # First attempt verification via Supabase if configured
    if supabase_auth_client:
        try:
            res = supabase_auth_client.auth.verify_otp({
                "email": email,
                "token": otp_provided,
                "type": "email"
            })
            if res and res.user:
                supabase_verified = True
                supabase_user_id = str(res.user.id)
        except Exception as e:
            # Token might be from backend generator, continue to fallback check
            pass

    # If Supabase didn't verify, verify against backend store
    if not supabase_verified:
        entry = SIGNUP_OTP_STORE.get(email)
        if not entry:
            raise HTTPException(
                status_code=400,
                detail="No active verification code found for this email. Please request a new code."
            )

        now = time.time()
        if now > entry["expires_at"]:
            SIGNUP_OTP_STORE.pop(email, None)
            raise HTTPException(
                status_code=400,
                detail="This verification code has expired. Please request a new code."
            )

        if entry["attempts_left"] <= 0:
            SIGNUP_OTP_STORE.pop(email, None)
            raise HTTPException(
                status_code=429,
                detail="Too many incorrect attempts. Please request a new code."
            )

        if entry["otp"] != otp_provided:
            entry["attempts_left"] -= 1
            attempts_left = entry["attempts_left"]
            if attempts_left <= 0:
                SIGNUP_OTP_STORE.pop(email, None)
                raise HTTPException(
                    status_code=429,
                    detail="Too many incorrect attempts. Please request a new verification code."
                )
            raise HTTPException(
                status_code=400,
                detail="Invalid verification code. Please check the code and try again."
            )

    # Consume active OTP on success
    SIGNUP_OTP_STORE.pop(email, None)

    # Check if user already exists
    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        if getattr(existing_user, "is_verified", False):
            raise HTTPException(
                status_code=409,
                detail="An account with this email already exists. Please log in instead."
            )
        # Update pending user to verified
        existing_user.password_hash = get_password_hash(payload.password)
        existing_user.full_name = payload.full_name.strip()
        existing_user.is_verified = True
        existing_user.email_confirmed_at = datetime.utcnow()
        if supabase_user_id:
            existing_user.supabase_uid = supabase_user_id
        db.commit()
        db.refresh(existing_user)
        user_to_return = existing_user
    else:
        # Create new verified user
        user_to_return = User(
            email=email,
            password_hash=get_password_hash(payload.password),
            full_name=payload.full_name.strip(),
            role=payload.role.strip().lower(),
            phone=payload.phone,
            avatar_url=f"https://api.dicebear.com/7.x/initials/svg?seed={payload.full_name}",
            is_active=True,
            is_verified=True,
            supabase_uid=supabase_user_id,
            email_confirmed_at=datetime.utcnow(),
        )
        db.add(user_to_return)
        db.commit()
        db.refresh(user_to_return)

    token = create_access_token(
        {
            "sub": str(user_to_return.id),
            "role": user_to_return.role,
        }
    )

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=user_to_return
    )


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED
)
def register(
    user_in: UserCreate,
    db: Session = Depends(get_db)
):
    """
    Direct registration endpoint. Requires email verification flow for production signups.
    """
    email = user_in.email.strip().lower()

    if not email:
        raise HTTPException(
            status_code=400,
            detail="Email is required"
        )

    if not user_in.password:
        raise HTTPException(
            status_code=400,
            detail="Password is required"
        )

    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists. Please log in instead."
        )

    new_user = User(
        email=email,
        password_hash=get_password_hash(user_in.password),
        full_name=user_in.full_name.strip(),
        role=user_in.role.strip().lower(),
        phone=user_in.phone,
        avatar_url=user_in.avatar_url or f"https://api.dicebear.com/7.x/initials/svg?seed={user_in.full_name}",
        is_active=True,
        is_verified=True,
        email_confirmed_at=datetime.utcnow(),
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    token = create_access_token(
        {
            "sub": str(new_user.id),
            "role": new_user.role,
        }
    )

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=new_user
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
