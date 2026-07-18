import secrets
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_current_user
from app.models.user import User
from app.schemas.auth import (
    UserCreate,
    LoginRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    VerifyOTPRequest,
    UserResponse,
    TokenResponse
)
from app.core.logging import get_logger
from app.middleware import rate_limit
from app.utils.security import hash_password, verify_password, create_access_token
from app.services.email import EmailService

router = APIRouter()
logger = get_logger(__name__)

# Budgets for the unauthenticated auth surface. All of these are cheap for an
# attacker to hammer and expensive for us: each one either sends mail or runs a
# bcrypt verification, and /verify-email and /reset-password guard a 10^6 code
# space that was previously brute-forceable without limit.
_OTP_SUBMIT_LIMIT = rate_limit(times=10, seconds=300)   # code guesses
_OTP_ISSUE_LIMIT = rate_limit(times=5, seconds=900)     # emails we send
_LOGIN_LIMIT = rate_limit(times=10, seconds=300)
_SIGNUP_LIMIT = rate_limit(times=5, seconds=3600)

def generate_otp() -> str:
    """Generates a cryptographically secure 6-digit verification code.

    Uses ``secrets`` rather than ``random``: the latter's Mersenne Twister is
    deterministic and its internal state is recoverable from a modest run of
    observed outputs, so an attacker who mints codes for accounts they control
    could predict the code issued to somebody else.
    """
    return f"{secrets.randbelow(1_000_000):06d}"

@router.post(
    "/signup",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[_SIGNUP_LIMIT],
)
def signup(user_in: UserCreate, db: Session = Depends(get_db)):
    """Registers a new user and sends an email verification OTP code."""
    # Check if the user already exists
    existing_user = db.query(User).filter(User.email == user_in.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email address already exists."
        )
    
    # Generate OTP
    otp_code = generate_otp()
    otp_expiry = datetime.now(timezone.utc) + timedelta(minutes=10)
    
    # Hash password and create User entity
    new_user = User(
        full_name=user_in.full_name,
        email=user_in.email,
        hashed_password=hash_password(user_in.password),
        is_verified=False,
        is_active=True,
        otp_code=otp_code,
        otp_expiry=otp_expiry,
        otp_attempts=0
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Dispatch OTP email
    EmailService.send_otp_email(new_user.email, otp_code)
    
    return new_user

@router.post("/verify-email", response_model=TokenResponse, dependencies=[_OTP_SUBMIT_LIMIT])
def verify_email(payload: VerifyOTPRequest, db: Session = Depends(get_db)):
    """Verifies a user's email address using their registration OTP code, and returns a session token."""
    user = db.query(User).filter(User.email == payload.email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found."
        )
    
    if user.is_verified:
        # Never mint a token here. This endpoint authenticates with an OTP, and an
        # already-verified account has no pending OTP to check against — returning a
        # session on this branch would hand a bearer token to anyone who knows the
        # address. Verified users authenticate with their password via /login.
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email address is already verified. Please log in."
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated."
        )

    if not user.otp_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No verification code has been generated. Please request a new code."
        )
        
    if user.otp_attempts >= 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum verification attempts reached (5). Please request a new code."
        )
        
    # Check expiry
    now_utc = datetime.now(timezone.utc)
    if user.otp_expiry and user.otp_expiry.tzinfo is None:
        # If naive, make timezone-aware for comparison
        user_otp_expiry = user.otp_expiry.replace(tzinfo=timezone.utc)
    else:
        user_otp_expiry = user.otp_expiry

    if not user_otp_expiry or user_otp_expiry < now_utc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The verification code has expired (10 minutes limit). Please request a new code."
        )
        
    # Validate code. compare_digest keeps the check constant-time so response
    # latency can't be used to recover the code digit by digit.
    if not secrets.compare_digest(user.otp_code, payload.code):
        user.otp_attempts += 1
        db.commit()
        db.refresh(user)
        remaining = 5 - user.otp_attempts
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid verification code. {remaining} attempts remaining."
        )
        
    # Validation succeeded, mark verified
    user.is_verified = True
    user.otp_code = None
    user.otp_expiry = None
    user.otp_attempts = 0
    db.commit()
    db.refresh(user)
    
    access_token = create_access_token(subject=user.email)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }

@router.post("/resend-otp", dependencies=[_OTP_ISSUE_LIMIT])
def resend_otp(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Regenerates a new 6-digit verification code and emails it to the user."""
    user = db.query(User).filter(User.email == payload.email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found."
        )
        
    if user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email address is already verified."
        )
        
    # Generate new OTP
    otp_code = generate_otp()
    user.otp_code = otp_code
    user.otp_expiry = datetime.now(timezone.utc) + timedelta(minutes=10)
    user.otp_attempts = 0
    db.commit()
    
    EmailService.send_otp_email(user.email, otp_code)
    
    return {"message": "Verification code has been resent successfully."}

@router.post("/login", response_model=TokenResponse, dependencies=[_LOGIN_LIMIT])
def login(credentials: LoginRequest, db: Session = Depends(get_db)):
    """Logs in an existing user and returns their session JWT token."""
    user = db.query(User).filter(User.email == credentials.email).first()
    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password."
        )
        
    if not user.is_verified:
        # Prompt verification
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your email address is not verified. Please verify your email first."
        )
        
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated."
        )
        
    # Stamped before the token is minted so Settings > Security can show it.
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    access_token = create_access_token(subject=user.email)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }

@router.post("/forgot-password", dependencies=[_OTP_ISSUE_LIMIT])
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Triggers the password reset flow by sending a 6-digit OTP code to the requested email."""
    user = db.query(User).filter(User.email == payload.email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account associated with this email address was found."
        )
        
    otp_code = generate_otp()
    user.otp_code = otp_code
    user.otp_expiry = datetime.now(timezone.utc) + timedelta(minutes=10)
    user.otp_attempts = 0
    db.commit()
    
    EmailService.send_password_reset_email(user.email, otp_code)
    
    return {"message": "Password reset verification code has been sent successfully."}

@router.post("/reset-password", dependencies=[_OTP_SUBMIT_LIMIT])
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    """Resets a user's password if the OTP code is valid, and marks their account as verified."""
    user = db.query(User).filter(User.email == payload.email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found."
        )

    # A deactivated account must not be recoverable through the reset flow: this
    # endpoint also sets is_verified, so without this check a reset would be a
    # side door back into an account that was deliberately disabled.
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated."
        )

    if not user.otp_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No reset request has been initialized. Please request a code first."
        )
        
    if user.otp_attempts >= 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum verification attempts reached (5). Please request a new code."
        )
        
    # Check expiry
    now_utc = datetime.now(timezone.utc)
    if user.otp_expiry and user.otp_expiry.tzinfo is None:
        user_otp_expiry = user.otp_expiry.replace(tzinfo=timezone.utc)
    else:
        user_otp_expiry = user.otp_expiry
        
    if not user_otp_expiry or user_otp_expiry < now_utc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The verification code has expired (10 minutes limit). Please request a new code."
        )
        
    # Verify code (constant-time; see verify_email)
    if not secrets.compare_digest(user.otp_code, payload.otp_code):
        user.otp_attempts += 1
        db.commit()
        remaining = 5 - user.otp_attempts
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid verification code. {remaining} attempts remaining."
        )
        
    # Reset is valid, update user
    user.hashed_password = hash_password(payload.new_password)
    user.is_verified = True  # Resets automatically verify email address
    user.otp_code = None
    user.otp_expiry = None
    user.otp_attempts = 0
    # Revoke every existing session. A password reset is the action a user takes
    # *because* they believe their account is compromised; leaving the attacker's
    # bearer token valid for the rest of its lifetime defeats the point of the
    # reset. Stamped in the same commit as the new password so no token minted
    # before this instant survives.
    user.sessions_valid_from = datetime.now(timezone.utc)
    db.commit()

    logger.info("password reset completed", extra={"user_id": user.id})

    return {"message": "Your password has been successfully reset. You can now log in."}

@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Returns details of the currently authenticated user session."""
    return current_user
