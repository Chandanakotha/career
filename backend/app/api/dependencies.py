from datetime import timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
import jwt
from jwt.exceptions import InvalidTokenError
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.core.config import settings
from app.models.user import User

# Define the OAuth2 scheme, pointing to our login endpoint for token generation
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

def get_db():
    """
    Database session dependency. Yields a database session and closes it when finished.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def _is_revoked(user: User, payload: dict) -> bool:
    """True when this token predates the user's last "logout from all devices".

    Compared in milliseconds via the ``iat_ms`` claim. The standard ``iat`` is
    only accurate to the second, which is too coarse here: a revocation and a
    login in the same second are indistinguishable, so a second-precision
    comparison either leaks a ~1s window where revocation doesn't apply, or
    invalidates the replacement token a flow just issued.

    Tokens carrying neither claim were issued before Stage 15 added them, and are
    honoured until they expire rather than logging everybody out on deploy. Those
    that carry only ``iat`` fall back to seconds, erring on the side of keeping a
    same-second session alive rather than signing the wrong person out.
    """
    valid_from = user.sessions_valid_from
    if valid_from is None:
        return False
    # SQLite hands back naive datetimes; they are stored as UTC.
    if valid_from.tzinfo is None:
        valid_from = valid_from.replace(tzinfo=timezone.utc)

    issued_ms = payload.get("iat_ms")
    if issued_ms is not None:
        return int(issued_ms) < int(valid_from.timestamp() * 1000)

    issued_at = payload.get("iat")
    if issued_at is None:
        return False
    return int(issued_at) < int(valid_from.timestamp())


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    """
    Retrieves the current authenticated user from the database using the JWT bearer token.
    Raises 401 Unauthorized if the credentials could not be validated.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # Decode the JWT token using the configured secret key and algorithm
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except InvalidTokenError:
        raise credentials_exception

    # Query user details from the database
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception

    if _is_revoked(user, payload):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This session has been logged out. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user account"
        )
        
    return user
