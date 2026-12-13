"""Tests for PostgreSQL database configuration."""

from pathlib import Path

import pytest

from app.core import environment as environment_config
from app.core.config import get_auth_settings, get_cors_origins
from app.db import config as database_config
from app.db.config import (
    DatabaseConfigurationError,
    build_database_url,
    get_database_url,
)
from app.db.session import create_database_engine, get_db


def test_build_database_url_uses_postgresql_and_encodes_credentials() -> None:
    url = build_database_url(
        {
            "DB_HOST": "db.example.test",
            "DB_PORT": "5433",
            "DB_NAME": "event_tickets",
            "DB_USER": "ticket app",
            "DB_PASSWORD": "p@ss:/word",
        }
    )

    assert url.drivername == "postgresql+psycopg"
    assert url.host == "db.example.test"
    assert url.port == 5433
    assert url.database == "event_tickets"
    assert url.username == "ticket app"
    assert url.password == "p@ss:/word"
    assert "p%40ss%3A%2Fword" in url.render_as_string(hide_password=False)


def test_build_database_url_uses_ssl_when_requested() -> None:
    url = build_database_url(
        {
            "DB_NAME": "event_tickets",
            "DB_USER": "ticket_app",
            "DB_PASSWORD": "local_only",
            "DB_HOST": "ep-example.neon.tech",
            "DB_SSLMODE": "require",
        }
    )

    assert url.drivername == "postgresql+psycopg"
    assert url.host == "ep-example.neon.tech"
    assert url.query["sslmode"] == "require"


def test_build_database_url_preserves_local_behavior_without_ssl_mode() -> None:
    url = build_database_url(
        {
            "DB_NAME": "event_tickets",
            "DB_USER": "ticket_app",
            "DB_PASSWORD": "local_only",
            "DB_HOST": "127.0.0.1",
        }
    )

    assert "sslmode" not in url.query


def test_build_database_url_prefers_cloud_url_and_uses_psycopg_driver() -> None:
    url = build_database_url(
        {
            "DATABASE_URL": (
                "postgresql://cloud_user:p%40ss%2Fword@db.example.test:5432/event_db"
                "?sslmode=require"
            ),
            "DB_NAME": "ignored_local_database",
            "DB_USER": "ignored_local_user",
            "DB_PASSWORD": "ignored_local_password",
        }
    )

    assert url.drivername == "postgresql+psycopg"
    assert url.host == "db.example.test"
    assert url.database == "event_db"
    assert url.username == "cloud_user"
    assert url.password == "p@ss/word"
    assert url.query["sslmode"] == "require"


def test_build_database_url_normalizes_legacy_postgres_scheme() -> None:
    url = build_database_url(
        {"DATABASE_URL": "postgres://cloud_user:secret@db.example.test/event_db"}
    )

    assert url.drivername == "postgresql+psycopg"
    assert url.host == "db.example.test"
    assert url.database == "event_db"


def test_build_database_url_does_not_expose_invalid_cloud_url() -> None:
    secret_url = "mysql://user:private-secret@database.example.test/event_db"

    with pytest.raises(DatabaseConfigurationError) as error:
        build_database_url({"DATABASE_URL": secret_url})

    assert secret_url not in str(error.value)
    assert "private-secret" not in str(error.value)


def test_build_database_url_requires_database_name_user_and_password() -> None:
    with pytest.raises(DatabaseConfigurationError, match="DB_NAME"):
        build_database_url({})


def test_build_database_url_rejects_invalid_port() -> None:
    with pytest.raises(DatabaseConfigurationError, match="DB_PORT"):
        build_database_url(
            {
                "DB_NAME": "event_tickets",
                "DB_USER": "ticket_app",
                "DB_PASSWORD": "change_me",
                "DB_PORT": "not-a-port",
            }
        )


def test_get_database_url_loads_values_from_dotenv_file(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / ".env").write_text(
        "DB_NAME=event_tickets\nDB_USER=ticket_app\nDB_PASSWORD=local_only\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(environment_config, "BACKEND_DOTENV", tmp_path / ".env")
    monkeypatch.chdir(tmp_path)
    for key in ("DATABASE_URL", "DB_NAME", "DB_USER", "DB_PASSWORD"):
        monkeypatch.delenv(key, raising=False)

    url = get_database_url()

    assert url.database == "event_tickets"
    assert url.username == "ticket_app"
    assert url.password == "local_only"


def test_get_database_url_uses_backend_env_file_from_any_working_directory(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    expected_default_path = Path(environment_config.__file__).resolve().parents[2] / ".env"
    assert environment_config.BACKEND_DOTENV == expected_default_path

    backend_dir = tmp_path / "backend"
    backend_dir.mkdir()
    backend_env = backend_dir / ".env"
    backend_env.write_text(
        "DB_NAME=event_tickets\nDB_USER=ticket_app\nDB_PASSWORD=local_only\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(environment_config, "BACKEND_DOTENV", backend_env)
    monkeypatch.chdir(tmp_path)
    for key in ("DATABASE_URL", "DB_NAME", "DB_USER", "DB_PASSWORD"):
        monkeypatch.delenv(key, raising=False)

    url = get_database_url()

    assert url.database == "event_tickets"


def test_fastapi_settings_use_the_same_backend_env_file(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    backend_dir = tmp_path / "backend"
    backend_dir.mkdir()
    backend_env = backend_dir / ".env"
    backend_env.write_text(
        "JWT_SECRET_KEY=test-only-secret-with-more-than-thirty-two-bytes\n"
        "CORS_ORIGINS=http://127.0.0.1:5174\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(environment_config, "BACKEND_DOTENV", backend_env)
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    monkeypatch.delenv("CORS_ORIGINS", raising=False)

    assert get_auth_settings().secret_key == "test-only-secret-with-more-than-thirty-two-bytes"
    assert get_cors_origins() == ["http://127.0.0.1:5174"]


def test_create_database_engine_uses_postgresql_psycopg_without_connecting() -> None:
    url = build_database_url(
        {
            "DB_NAME": "event_tickets",
            "DB_USER": "ticket_app",
            "DB_PASSWORD": "change_me",
        }
    )

    engine = create_database_engine(url)
    try:
        assert engine.dialect.name == "postgresql"
        assert engine.dialect.driver == "psycopg"
        assert engine.pool._pre_ping is True
    finally:
        engine.dispose()


def test_get_db_closes_session_after_use(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeSession:
        closed = False

        def close(self) -> None:
            self.closed = True

    fake_session = FakeSession()
    monkeypatch.setattr(
        "app.db.session.get_session_factory", lambda: lambda: fake_session
    )
    dependency = get_db()

    assert next(dependency) is fake_session
    dependency.close()
    assert fake_session.closed is True
