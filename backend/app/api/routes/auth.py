from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_current_user
from app.models.user import User
from app.schemas.auth import (
    UserCreate,
    LoginRequest,
    RecoveryVerifyRequest,
    RecoveryVerifyResponse,
    RecoveryResetRequest,
    RecoveryResetResponse,
    RecoveryCodeResponse,
    UserResponse,
    SignupResponse,
    TokenResponse
)
from app.core.logging import get_logger
from app.middleware import rate_limit
from app.utils.security import (
    hash_password,
    verify_password,
    create_access_token,
    generate_recovery_code,
    hash_recovery_code,
    verify_recovery_code,
    create_recovery_reset_token,
    decode_recovery_reset_token,
)

router = APIRouter()
logger = get_logger(__name__)

# Budgets for the unauthenticated auth surface. Each of these is cheap for an
# attacker to hammer and expensive for us: they run a bcrypt verification, and
# /recovery/verify + /recovery/reset guard the recovery-code space (defended by
# ~80-bit codes plus this limit).
_OTP_SUBMIT_LIMIT = rate_limit(times=10, seconds=300)   # recovery-code guesses
_LOGIN_LIMIT = rate_limit(times=10, seconds=300)
_SIGNUP_LIMIT = rate_limit(times=5, seconds=3600)

@router.post(
    "/signup",
    response_model=SignupResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[_SIGNUP_LIMIT],
)
def signup(user_in: UserCreate, db: Session = Depends(get_db)):
    """Registers a new user and returns a session token plus a one-time recovery code.

    This app sends no email at all: the account is active immediately (no email
    verification step), and the recovery code — generated here, stored only as a
    bcrypt hash, and returned in plaintext in this response once — is what lets the
    user reset a forgotten password later without any email.
    """
    # Check if the user already exists
    existing_user = db.query(User).filter(User.email == user_in.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email address already exists."
        )

    # Generate the one-time recovery code (stored hashed, shown once below).
    recovery_code = generate_recovery_code()

    # Hash password and create User entity. The account is active and usable
    # right away — there is no email-verification gate.
    new_user = User(
        full_name=user_in.full_name,
        email=user_in.email,
        hashed_password=hash_password(user_in.password),
        is_verified=True,
        is_active=True,
        recovery_code_hash=hash_recovery_code(recovery_code),
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    access_token = create_access_token(subject=new_user.email)
    user_fields = UserResponse.model_validate(new_user).model_dump()
    return SignupResponse(
        **user_fields,
        recovery_code=recovery_code,
        access_token=access_token,
    )

@router.post("/login", response_model=TokenResponse, dependencies=[_LOGIN_LIMIT])
def login(credentials: LoginRequest, db: Session = Depends(get_db)):
    """Logs in an existing user and returns their session JWT token."""
    user = db.query(User).filter(User.email == credentials.email).first()
    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password."
        )

    # No email-verification gate: accounts are active immediately at signup. Only
    # an explicit deactivation blocks login.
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

# ---------------------------------------------------------------------------
# Recovery-code password reset (email-free)
#
# Flow: /recovery/verify (email + recovery code) -> short-lived reset token ->
# /recovery/reset (token + new password). No email is ever sent. The recovery
# code is high-entropy (~80 bits); brute force is defended by that entropy plus
# the per-IP _OTP_SUBMIT_LIMIT, so there is no per-user lockout to grief.
# ---------------------------------------------------------------------------

@router.post("/recovery/verify", response_model=RecoveryVerifyResponse, dependencies=[_OTP_SUBMIT_LIMIT])
def verify_recovery(payload: RecoveryVerifyRequest, db: Session = Depends(get_db)):
    """Verifies an account's recovery code and returns a one-time reset token."""
    user = db.query(User).filter(User.email == payload.email).first()

    # A single generic error for "no such user", "no recovery code set" and "wrong
    # code" so this endpoint can't be used to enumerate which emails are registered.
    invalid = HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Invalid email or recovery code.",
    )
    if not user or not user.recovery_code_hash:
        raise invalid

    # A deactivated account must not be recoverable — reset also re-verifies the
    # account, so this would otherwise be a side door back into a disabled login.
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated.",
        )

    if not verify_recovery_code(payload.recovery_code, user.recovery_code_hash):
        raise invalid

    reset_token = create_recovery_reset_token(user.email)
    logger.info("recovery code verified", extra={"user_id": user.id})
    return RecoveryVerifyResponse(reset_token=reset_token)


@router.post("/recovery/reset", response_model=RecoveryResetResponse, dependencies=[_OTP_SUBMIT_LIMIT])
def reset_password_with_recovery(payload: RecoveryResetRequest, db: Session = Depends(get_db)):
    """Sets a new password using a reset token from /recovery/verify, and rotates
    the recovery code so the used one can never be replayed."""
    email = decode_recovery_reset_token(payload.reset_token)
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This reset session is invalid or has expired. Please start the recovery process again.",
        )

    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated.",
        )

    # Rotate the recovery code: the one just used is now spent, and the user gets a
    # fresh code to save. Returned once in this response, exactly like signup.
    new_recovery_code = generate_recovery_code()

    user.hashed_password = hash_password(payload.new_password)
    user.is_verified = True  # a completed recovery also confirms account ownership
    user.recovery_code_hash = hash_recovery_code(new_recovery_code)
    # Revoke every existing session, same rationale as the OTP reset: a reset is
    # what a user does when they believe the account is compromised.
    user.sessions_valid_from = datetime.now(timezone.utc)
    db.commit()

    logger.info("password reset via recovery code", extra={"user_id": user.id})
    return RecoveryResetResponse(
        message="Your password has been reset. Save your new recovery code below.",
        recovery_code=new_recovery_code,
    )


@router.post("/recovery/regenerate", response_model=RecoveryCodeResponse)
def regenerate_recovery(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Issues a fresh recovery code for the logged-in user, invalidating the old one.

    Lets a user rotate a code they fear is exposed, and lets accounts that predate
    the feature (null recovery_code_hash) obtain one.
    """
    new_recovery_code = generate_recovery_code()
    current_user.recovery_code_hash = hash_recovery_code(new_recovery_code)
    db.commit()
    logger.info("recovery code regenerated", extra={"user_id": current_user.id})
    return RecoveryCodeResponse(recovery_code=new_recovery_code)


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Returns details of the currently authenticated user session."""
    return current_user
