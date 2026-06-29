"""Authentication and security core for the ToneFit AI backend.

This module is the shared security layer of the modular monolith. It centralizes
all primitives used to authenticate users and protect routes:

- Password hashing and verification (bcrypt with a SHA-256 pre-hash).
- Password validation rules enforced before hashing.
- JWT access-token creation and decoding (HS256).
- The ``get_current_user`` FastAPI dependency used to guard protected endpoints.
- The ``authenticate_user`` credential-check helper.
- A Swagger-compatible ``/login`` form endpoint that issues bearer tokens.

The signing secret is loaded from the ``JWT_SECRET`` environment variable at
import time; the application refuses to start if it is missing, ensuring tokens
are never signed with a default or absent key.
"""

import hashlib
from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status, APIRouter
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
import app.db.session as database
import app.models as models
import bcrypt

from app.core.config import settings

SECRET_KEY = settings.JWT_SECRET
if not SECRET_KEY:
    raise RuntimeError(
        "JWT_SECRET environment variable is not set. "
        "Set it to a strong random secret before starting the application."
    )
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# tokenUrl points at the Swagger-login route so the Swagger "Authorize" button
# obtains a bearer token via the form-data flow this module exposes.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/swagger-login")

router = APIRouter(tags=["Authentication"])


def _prehash(password: str) -> bytes:
    """Pre-hash a password to a fixed-length value for bcrypt.

    bcrypt silently truncates any input beyond 72 bytes, which can weaken
    long passphrases. Hashing the password with SHA-256 first yields a
    constant 64-character hex digest that stays safely under that limit while
    preserving the full entropy of the original input.

    Returns:
        The SHA-256 hex digest encoded as UTF-8 bytes, ready for bcrypt.
    """
    return hashlib.sha256(password.encode("utf-8")).hexdigest().encode("utf-8")


def validate_password(password: str) -> bool:
    """Enforce password policy before hashing.

    Rejects empty passwords, passwords shorter than 8 characters, and
    passwords longer than bcrypt's effective 72-byte limit.

    Returns:
        True if the password satisfies all rules.

    Raises:
        ValueError: If the password is empty, too short, or too long.
    """
    if not password:
        raise ValueError("Password cannot be empty")
    if len(password) < 8:
        raise ValueError("Password should be at least 8 characters long")
    if len(password) > 72:
        raise ValueError("Password cannot be longer than 72 characters")
    return True


def hash_password(password: str) -> str:
    """Validate and hash a plaintext password for storage.

    Applies the password policy, pre-hashes with SHA-256, then hashes with
    bcrypt using a freshly generated salt.

    Returns:
        The bcrypt hash as a UTF-8 string suitable for persisting.

    Raises:
        ValueError: If the password fails validation.
    """
    validate_password(password)
    hashed = bcrypt.hashpw(_prehash(password), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash.

    Applies the same SHA-256 pre-hash used at hashing time before delegating
    to bcrypt's constant-time comparison.

    Returns:
        True if the password matches the stored hash, otherwise False.
    """
    return bcrypt.checkpw(_prehash(password), hashed.encode("utf-8"))


def create_access_token(
    data: dict, expires_minutes: int = ACCESS_TOKEN_EXPIRE_MINUTES
) -> str:
    """Create a signed JWT access token.

    Copies the provided claims and adds an ``exp`` expiry, then signs the token
    with the application secret using HS256.

    Args:
        data: Claims to embed (typically ``{"sub": <user email>}``).
        expires_minutes: Lifetime of the token in minutes.

    Returns:
        The encoded JWT as a string.
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=expires_minutes)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def authenticate_user(db: Session, email: str, password: str):
    """Look up a user by email and verify their password.

    Excludes soft-deleted accounts. The filter uses ``is_deleted != True`` so
    that rows where ``is_deleted`` is NULL (never set) are still treated as
    active, since SQL ``is_deleted == False`` would not match NULL.

    Returns:
        The matching User instance on success, or False if no active user
        matches or the password is incorrect.
    """
    user = (
        db.query(models.User)
        .filter(models.User.email == email, models.User.is_deleted != True)
        .first()
    )
    if not user:
        return False
    if not verify_password(password, user.password):
        return False
    return user


def get_current_user(
    db: Session = Depends(database.get_db), token: str = Depends(oauth2_scheme)
):
    """FastAPI dependency that resolves the authenticated user from a bearer token.

    Decodes and validates the JWT, extracts the subject (email) claim, and
    loads the corresponding user. Any decoding failure, missing subject, or
    unknown user results in a 401 response.

    Returns:
        The authenticated User instance.

    Raises:
        HTTPException: 401 Unauthorized if the token is invalid, expired, or
            does not correspond to an existing user.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(models.User).filter(models.User.email == email).first()
    if user is None:
        raise credentials_exception
    return user


# Registered at /auth/login because main.py includes this router with prefix="/auth".
@router.post("/login")
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(database.get_db),
):
    """Authenticate credentials and issue a bearer access token.

    Accepts standard OAuth2 form data so the Swagger "Authorize" button works:
    the user's email is supplied in the ``username`` field and the password in
    ``password``. Rejects unknown/incorrect credentials, soft-deleted accounts,
    and accounts that have not completed OTP verification.

    Returns:
        A dict with ``access_token`` and ``token_type`` ("bearer").

    Raises:
        HTTPException: 401 for bad credentials or deleted accounts; 403 if the
            account is not yet OTP-verified.
    """
    user = authenticate_user(db, email=form_data.username, password=form_data.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    if hasattr(user, "is_deleted") and user.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This account has been deleted",
        )

    if hasattr(user, "is_active") and not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Please verify your OTP first"
        )

    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}
