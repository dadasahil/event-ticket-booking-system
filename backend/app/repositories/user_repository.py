"""Database queries and persistence operations for users."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User


def get_user_by_email(session: Session, email: str) -> User | None:
    """Find a user by normalized email address."""
    return session.scalar(select(User).where(User.email == email))


def get_user_by_google_subject(session: Session, subject: str) -> User | None:
    """Find a linked account by Google's stable subject identifier."""
    return session.scalar(select(User).where(User.google_subject == subject))


def get_user_by_id(session: Session, user_id: int) -> User | None:
    """Find a user by primary key."""
    return session.get(User, user_id)


def save_user(session: Session, user: User) -> User:
    """Persist a user, rolling back the transaction if a constraint fails."""
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise
    session.refresh(user)
    return user
