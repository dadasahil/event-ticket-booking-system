"""Authentication use cases, separate from HTTP route handling."""

import secrets

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.google_identity import verify_google_credential
from app.core.security import (
    hash_password,
    verify_password,
    verify_unknown_user_password,
)
from app.models import User
from app.repositories import user_repository


class DuplicateEmailError(ValueError):
    """Raised when registration uses an email that already belongs to a user."""


class GoogleAccountConflictError(ValueError):
    """Raised when a Google identity is linked to a different account."""


def register_user(session: Session, *, name: str, email: str, password: str) -> User:
    """Create a regular user with a normalized email and an Argon2 password hash."""
    normalized_email = email.strip().casefold()
    if user_repository.get_user_by_email(session, normalized_email) is not None:
        raise DuplicateEmailError

    user = User(
        name=name.strip(),
        email=normalized_email,
        hashed_password=hash_password(password),
        role="user",
    )
    try:
        return user_repository.save_user(session, user)
    except IntegrityError as error:
        # The unique constraint also handles two concurrent registrations safely.
        raise DuplicateEmailError from error


def authenticate_user(session: Session, *, email: str, password: str) -> User | None:
    """Return the matching user, using a uniform result for failed logins."""
    normalized_email = email.strip().casefold()
    user = user_repository.get_user_by_email(session, normalized_email)
    if user is None:
        verify_unknown_user_password(password)
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user


def authenticate_google_user(session: Session, *, credential: str) -> User:
    """Sign in an existing Google account or create a regular user account."""
    identity = verify_google_credential(credential)
    user = user_repository.get_user_by_google_subject(session, identity.subject)
    if user is not None:
        return user

    user = user_repository.get_user_by_email(session, identity.email)
    if user is not None:
        if user.google_subject and user.google_subject != identity.subject:
            raise GoogleAccountConflictError
        user.google_subject = identity.subject
        return _save_google_account(session, user, identity.subject)

    user = User(
        name=identity.name,
        email=identity.email,
        # Google-authenticated users do not use password login. Store only an
        # inaccessible random secret to satisfy the existing password column.
        hashed_password=hash_password(secrets.token_urlsafe(48)),
        google_subject=identity.subject,
        role="user",
    )
    return _save_google_account(session, user, identity.subject)


def _save_google_account(session: Session, user: User, subject: str) -> User:
    try:
        return user_repository.save_user(session, user)
    except IntegrityError as error:
        # If two first-time Google sign-ins race, use the row that won the
        # unique constraint. Never create duplicate accounts for one identity.
        session.rollback()
        existing = user_repository.get_user_by_google_subject(session, subject)
        if existing is not None:
            return existing
        raise GoogleAccountConflictError from error
