"""Password hashing and JWT creation/validation helpers."""

from datetime import datetime, timedelta, timezone
import secrets

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from jwt import InvalidTokenError

from app.core.config import get_auth_settings


_password_hasher = PasswordHasher()
_dummy_password_hash = _password_hasher.hash(secrets.token_urlsafe(32))


class TokenValidationError(ValueError):
    """Raised when a JWT is invalid or does not contain a valid user subject."""


def hash_password(password: str) -> str:
    """Hash a plaintext password with Argon2id."""
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Return whether a plaintext password matches its encoded Argon2 hash."""
    try:
        return _password_hasher.verify(password_hash, password)
    except VerificationError:
        return False


def verify_unknown_user_password(password: str) -> None:
    """Perform a password-hash check for unknown users to reduce timing leaks."""
    verify_password(password, _dummy_password_hash)


def create_access_token(
    user_id: int, *, expires_delta: timedelta | None = None
) -> str:
    """Create a signed access token whose subject is the user's database ID."""
    if user_id < 1:
        raise ValueError("user_id must be a positive integer")

    settings = get_auth_settings()
    issued_at = datetime.now(timezone.utc)
    expires_at = issued_at + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.access_token_expire_minutes)
    )
    payload = {"sub": str(user_id), "iat": issued_at, "exp": expires_at}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> int:
    """Validate token signature/claims and return the positive user ID subject."""
    settings = get_auth_settings()
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
            options={"require": ["exp", "iat", "sub"]},
        )
    except InvalidTokenError as error:
        raise TokenValidationError("Invalid access token") from error

    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject.isdecimal():
        raise TokenValidationError("Invalid access token subject")
    user_id = int(subject)
    if user_id < 1:
        raise TokenValidationError("Invalid access token subject")
    return user_id
