"""Environment-based PostgreSQL configuration."""

from collections.abc import Mapping
import os

from app.core.environment import load_backend_environment
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError


class DatabaseConfigurationError(ValueError):
    """Raised when required database settings are missing or invalid."""


def build_database_url(environment: Mapping[str, str]) -> URL:
    """Build the configured cloud URL or local PostgreSQL URL safely."""
    database_url = environment.get("DATABASE_URL", "").strip()
    if database_url:
        try:
            url = make_url(database_url)
        except (ArgumentError, ValueError):
            raise DatabaseConfigurationError(
                "DATABASE_URL must be a valid PostgreSQL connection URL"
            ) from None

        if url.drivername.split("+", 1)[0] not in {"postgres", "postgresql"}:
            raise DatabaseConfigurationError(
                "DATABASE_URL must use a PostgreSQL connection URL"
            )
        return url.set(drivername="postgresql+psycopg")

    required = ("DB_NAME", "DB_USER", "DB_PASSWORD")
    missing = [key for key in required if not environment.get(key)]
    if missing:
        names = ", ".join(missing)
        raise DatabaseConfigurationError(
            f"Missing required database environment variable(s): {names}"
        )

    raw_port = environment.get("DB_PORT", "5432")
    try:
        port = int(raw_port)
    except (TypeError, ValueError) as error:
        raise DatabaseConfigurationError("DB_PORT must be an integer") from error
    if not 1 <= port <= 65535:
        raise DatabaseConfigurationError("DB_PORT must be between 1 and 65535")

    sslmode = environment.get("DB_SSLMODE", "").strip()
    query = {"sslmode": sslmode} if sslmode else None

    return URL.create(
        drivername="postgresql+psycopg",
        username=environment["DB_USER"],
        password=environment["DB_PASSWORD"],
        host=environment.get("DB_HOST", "127.0.0.1"),
        port=port,
        database=environment["DB_NAME"],
        query=query,
    )


def get_database_url() -> URL:
    """Load local .env values when present and return the database URL."""
    load_backend_environment()
    return build_database_url(os.environ)
