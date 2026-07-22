from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class UserCreate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=100)
    email: str
    password: str = Field(..., min_length=6, max_length=100)

class LoginRequest(BaseModel):
    email: str
    password: str

# ----- Recovery-code password reset (email-free) -----

class RecoveryVerifyRequest(BaseModel):
    email: str
    recovery_code: str = Field(..., min_length=1, max_length=64)

class RecoveryVerifyResponse(BaseModel):
    reset_token: str
    message: str = "Recovery code verified. You can now set a new password."

class RecoveryResetRequest(BaseModel):
    reset_token: str
    new_password: str = Field(..., min_length=6, max_length=100)

class RecoveryResetResponse(BaseModel):
    message: str
    recovery_code: str  # a freshly rotated code — the old one no longer works

class RecoveryCodeResponse(BaseModel):
    recovery_code: str
    message: str = "Save this recovery code somewhere safe. It is shown only once."

class UserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    is_verified: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {
        "from_attributes": True
    }

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class SignupResponse(UserResponse):
    # The one-time recovery code, returned only in the signup response body so the
    # UI can show it once and tell the user to save it. Never stored in plaintext
    # and never returned again.
    recovery_code: str
    # Signup logs the user straight in (no email verification step), so it returns
    # a session token just like /login.
    access_token: str
    token_type: str = "bearer"
