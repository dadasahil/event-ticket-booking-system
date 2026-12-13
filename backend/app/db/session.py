"""Reusable SQLAlchemy engine and request-scoped sessions."""

from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, URL
from sqlalchemy.orm import Session, sessionmaker

from app.db.config import get_database_url


def create_database_engine(database_url: URL | str | None = None) -> Engine:
    """Create a PostgreSQL engine without connecting until it is used."""
    return create_engine(database_url or get_database_url(), pool_pre_ping=True)


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Return the process-wide database engine."""
    return create_database_engine()


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    """Return a cached factory for independent database sessions."""
    return sessionmaker(
        bind=get_engine(),
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )


def get_db() -> Generator[Session, None, None]:
    """Yield a session and always close it after the caller is done."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
