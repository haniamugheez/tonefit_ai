"""User persistence / CRUD layer for ToneFit AI.

This module is the data-access layer for the `User` entity and is the single
place where authentication-related SQLAlchemy `Session` operations live. It
covers account lookup and creation, credential verification, OTP issuance and
verification, password and profile-image updates, and soft deletion.

Design notes:
    * Soft delete: users are never physically removed. Instead an `is_deleted`
      flag is set, and "live" queries exclude flagged rows.
    * OTP: in this build the OTP is a fixed test value (see `generate_otp`).
      Issued OTPs carry an expiry timestamp and a cooldown to throttle resends.
"""

from sqlalchemy.orm import Session
from Authentication.models import User
from Authentication.auth import hash_password, verify_password
from datetime import datetime, timedelta
import random

from core.logging import get_logger

logger = get_logger(__name__)


def get_user_by_email(db: Session, email: str):
    """Return the user matching `email`, or None if no such user exists.

    Note: this lookup does not filter out soft-deleted users.
    """
    return db.query(User).filter(User.email == email).first()


def create_user(db: Session, user_data: dict):
    """Create and persist a new user from a `user_data` mapping.

    The plaintext password in `user_data['password']` is hashed before storage.
    New accounts start inactive (`is_active=False`) until OTP verification and
    are not soft-deleted (`is_deleted=False`). Returns the persisted `User`.
    """
    hashed_pwd = hash_password(user_data['password'])
    db_user = User(
        first_name=user_data['first_name'],
        last_name=user_data['last_name'],
        phone_number=user_data['phone_number'],
        email=user_data['email'],
        password=hashed_pwd,
        is_active=False,
        is_deleted=False,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def authenticate_user(db: Session, email: str, password: str):
    """Authenticate a non-deleted user by email and password.

    Returns the `User` on success, or None if no matching live account exists
    or the password is invalid.
    """
    # `is_deleted != True` (rather than `== False`) also matches rows where the
    # flag is NULL, so legacy accounts without an explicit value are treated as
    # live.
    user = db.query(User).filter(
        User.email == email,
        User.is_deleted != True
    ).first()
    if not user:
        return None
    if not verify_password(password, user.password):
        return None
    return user


def verify_user_otp(db: Session, phone_number: str, otp_code: str):
    """Verify an OTP for the user identified by `phone_number`.

    On a valid, non-expired OTP the account is activated, the stored OTP is
    cleared (single use), and the `User` is returned. Returns None if the user
    is unknown, the OTP has expired, or the code does not match.
    """
    user = db.query(User).filter(User.phone_number == phone_number).first()
    if not user:
        return None
    if user.otp_expires_at and datetime.utcnow() > user.otp_expires_at:
        return None
    if user.otp_code == otp_code:
        user.is_active = True
        user.otp_code = None
        db.commit()
        return user
    return None


def update_password(db: Session, user_id: int, new_password: str):
    """Set a new (hashed) password for the user with `user_id`.

    Returns True if the user was found and updated, otherwise False.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.password = hash_password(new_password)
        db.commit()
        return True
    return False


def update_user_image(db: Session, user_id: int, image_path: str):
    """Update the profile image path for the user with `user_id`.

    No-op if the user does not exist; returns None.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.profile_image = image_path
        db.commit()


def soft_delete_user(db: Session, user_id: int, password: str):
    """Soft-delete a live user after verifying their password.

    Sets `is_deleted = True` so the row is retained but excluded from live
    queries. Returns True on success, or False if the user is not found
    (or already deleted) or the password is incorrect.
    """
    # `is_deleted != True` also matches NULL flags, so legacy accounts remain
    # eligible for deletion.
    user = db.query(User).filter(
        User.id == user_id,
        User.is_deleted != True
    ).first()
    if not user:
        return False
    if not verify_password(password, user.password):
        return False
    user.is_deleted = True
    db.commit()
    return True


def generate_otp():
    """Generate an OTP code.

    In this build the value is a fixed test code to simplify development and
    testing; no real code is randomly generated or sent.
    """
    return "123456"


def send_otp_to_user(db: Session, phone_number: str):
    """Issue and store an OTP for the user identified by `phone_number`.

    Persists the OTP, sets a 10-minute expiry, and records the send time used
    for resend throttling. Returns False if the user is unknown, otherwise True.
    """
    user = db.query(User).filter(User.phone_number == phone_number).first()
    if not user:
        return False
    otp = generate_otp()
    user.otp_code = otp
    user.otp_expires_at = datetime.utcnow() + timedelta(minutes=10)
    user.last_otp_sent_at = datetime.utcnow()
    db.commit()
    logger.debug("OTP generated for phone %s", phone_number)
    return True


def can_resend_otp(db: Session, phone_number: str):
    """Check whether an OTP may be resent to `phone_number`.

    Enforces a 30-second cooldown between sends. Returns a tuple
    `(allowed, seconds_left)`: when allowed, `seconds_left` is 0; otherwise it
    is the remaining cooldown in seconds. Users with no prior send are allowed.
    """
    user = db.query(User).filter(User.phone_number == phone_number).first()
    if not user or not user.last_otp_sent_at:
        return True, 0
    time_since_last_otp = datetime.utcnow() - user.last_otp_sent_at
    resend_cooldown = timedelta(seconds=30)
    if time_since_last_otp >= resend_cooldown:
        return True, 0
    else:
        seconds_left = int((resend_cooldown - time_since_last_otp).total_seconds())
        return False, seconds_left


def reset_user_password(db: Session, email: str, new_password: str, otp_code: str):
    """Reset a live user's password after validating their OTP.

    Requires a non-expired, matching OTP for the account identified by `email`.
    On success the password is re-hashed and stored, the OTP is cleared
    (single use), and True is returned. Returns False if the user is not found,
    the OTP has expired, or the code does not match.
    """
    # `is_deleted != True` also matches NULL flags, keeping legacy accounts live.
    user = db.query(User).filter(
        User.email == email,
        User.is_deleted != True
    ).first()
    if not user:
        return False
    if user.otp_expires_at and datetime.utcnow() > user.otp_expires_at:
        return False
    if user.otp_code == otp_code:
        user.password = hash_password(new_password)
        user.otp_code = None
        db.commit()
        return True
    return False
