"""Alembic migration environment for the application models."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.engine import Connection
from sqlalchemy.pool import NullPool

from app.db.base import Base
from app.db.config import get_database_url
from app.models import Booking, Event, User  # noqa: F401 - register model metadata

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _configure_context(*, connection: Connection | None = None) -> None:
    if connection is None:
        context.configure(
            url=get_database_url(),
            target_metadata=target_metadata,
            compare_type=True,
            literal_binds=True,
            dialect_opts={"paramstyle": "named"},
        )
    else:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
            render_as_batch=connection.dialect.name == "sqlite",
        )


def run_migrations_offline() -> None:
    """Render migration SQL using the configured database URL."""
    _configure_context()
    with context.begin_transaction():
        context.run_migrations()


def _run_with_connection(connection: Connection) -> None:
    _configure_context(connection=connection)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations on an injected test connection or configured database."""
    connection = config.attributes.get("connection")
    if connection is not None:
        _run_with_connection(connection)
        return

    engine = create_engine(get_database_url(), poolclass=NullPool, pool_pre_ping=True)
    try:
        with engine.connect() as database_connection:
            _run_with_connection(database_connection)
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
