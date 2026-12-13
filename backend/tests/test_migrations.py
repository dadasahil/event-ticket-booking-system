"""Tests for Alembic configuration and the initial migration."""

from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import Connection
from sqlalchemy.engine.reflection import Inspector

from app.db.base import Base
from app.models import Booking, Event, User


BACKEND_DIR = Path(__file__).resolve().parents[1]
ALEMBIC_INI = BACKEND_DIR / "alembic.ini"


def _config(connection: Connection | None = None) -> Config:
    config = Config(str(ALEMBIC_INI))
    if connection is not None:
        config.attributes["connection"] = connection
    return config


def test_alembic_configuration_and_model_metadata_load() -> None:
    config = _config()
    scripts = ScriptDirectory.from_config(config)

    assert config.get_main_option("sqlalchemy.url") == ""
    assert Path(scripts.dir).resolve() == (BACKEND_DIR / "alembic").resolve()
    assert Base.metadata.tables[User.__tablename__] is User.__table__
    assert Base.metadata.tables[Event.__tablename__] is Event.__table__
    assert Base.metadata.tables[Booking.__tablename__] is Booking.__table__


def test_initial_migration_is_discoverable() -> None:
    scripts = ScriptDirectory.from_config(_config())
    heads = scripts.get_heads()

    assert len(heads) == 1
    google_revision = scripts.get_revision(heads[0])
    assert google_revision is not None
    assert "google" in google_revision.doc.lower()
    assert google_revision.down_revision is not None

    poster_revision = scripts.get_revision(google_revision.down_revision)
    assert poster_revision is not None
    assert "poster" in poster_revision.doc.lower()
    booking_revision = scripts.get_revision(poster_revision.down_revision)
    assert booking_revision is not None
    assert "booking" in booking_revision.doc.lower()
    assert booking_revision.down_revision == "75e212a8fa88"

    authentication_revision = scripts.get_revision(booking_revision.down_revision)
    assert authentication_revision is not None
    assert authentication_revision.down_revision is not None
    assert "authentication" in authentication_revision.doc.lower()

    initial_revision = scripts.get_revision(authentication_revision.down_revision)
    assert initial_revision is not None
    assert initial_revision.down_revision is None
    assert "initial" in initial_revision.doc.lower()


def test_upgrade_and_downgrade_create_and_remove_expected_schema() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    try:
        with engine.connect() as connection:
            config = _config(connection)
            command.upgrade(config, "head")

            inspector = inspect(connection)
            assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []
            assert set(inspector.get_table_names()) == {
                "alembic_version",
                "users",
                "events",
                "bookings",
            }
            _assert_columns(
                inspector,
                "users",
                {
                    "id",
                    "name",
                    "email",
                    "hashed_password",
                    "google_subject",
                    "role",
                    "created_at",
                },
            )
            _assert_columns(
                inspector,
                "events",
                {
                    "id",
                    "event_code",
                    "name",
                    "poster_url",
                    "official_url",
                    "venue",
                    "category",
                    "event_datetime",
                    "ticket_price",
                    "total_seats",
                    "available_seats",
                    "created_at",
                },
            )
            _assert_columns(
                inspector,
                "bookings",
                {
                    "id",
                    "user_id",
                    "event_id",
                    "tickets",
                    "total_price",
                    "status",
                    "booked_at",
                },
            )
            _assert_constraints(inspector)

            command.downgrade(config, "base")
            assert MigrationContext.configure(connection).get_current_revision() is None
            assert not {"users", "events", "bookings"}.intersection(
                inspect(connection).get_table_names()
            )
    finally:
        engine.dispose()


def test_authentication_migration_preserves_existing_records() -> None:
    scripts = ScriptDirectory.from_config(_config())
    authentication_revision = scripts.get_revision("75e212a8fa88")
    assert authentication_revision is not None
    assert isinstance(authentication_revision.down_revision, str)
    initial_revision = authentication_revision.down_revision

    engine = create_engine("sqlite+pysqlite:///:memory:")
    try:
        with engine.connect() as connection:
            config = _config(connection)
            command.upgrade(config, initial_revision)
            connection.exec_driver_sql(
                "INSERT INTO users (id, email, name, hashed_password, role) "
                "VALUES (1, 'existing@example.com', 'Existing User', 'old-hash', 'customer')"
            )
            connection.exec_driver_sql(
                "INSERT INTO events "
                "(id, organizer_id, event_code, name, venue, category, event_datetime, "
                "total_seats, available_seats) "
                "VALUES (1, 1, 'EVT-001', 'Existing Event', 'Hall', 'Music', "
                "'2030-01-01 12:00:00', 100, 90)"
            )
            connection.exec_driver_sql(
                "INSERT INTO bookings "
                "(id, user_id, event_id, tickets, total_price, status) "
                "VALUES (1, 1, 1, 2, 20.00, 'confirmed')"
            )

            command.upgrade(config, "head")
            assert connection.exec_driver_sql(
                "SELECT role FROM users WHERE id = 1"
            ).scalar_one() == "user"
            assert connection.exec_driver_sql(
                "SELECT count(*) FROM events WHERE id = 1"
            ).scalar_one() == 1
            assert connection.exec_driver_sql(
                "SELECT count(*) FROM bookings WHERE id = 1"
            ).scalar_one() == 1

            command.downgrade(config, initial_revision)
            assert connection.exec_driver_sql(
                "SELECT count(*) FROM users WHERE id = 1"
            ).scalar_one() == 1
            assert connection.exec_driver_sql(
                "SELECT count(*) FROM events WHERE id = 1"
            ).scalar_one() == 1
            assert connection.exec_driver_sql(
                "SELECT count(*) FROM bookings WHERE id = 1"
            ).scalar_one() == 1
    finally:
        engine.dispose()


def test_booking_migration_constrains_status_and_preserves_legacy_bookings() -> None:
    scripts = ScriptDirectory.from_config(_config())
    booking_revision = scripts.get_revision("c9368a22e071")
    assert booking_revision is not None
    assert isinstance(booking_revision.down_revision, str)

    engine = create_engine("sqlite+pysqlite:///:memory:")
    try:
        with engine.connect() as connection:
            config = _config(connection)
            command.upgrade(config, booking_revision.down_revision)
            connection.exec_driver_sql(
                "INSERT INTO users (id, email, name, hashed_password, role) "
                "VALUES (1, 'legacy@example.com', 'Legacy User', 'hash', 'user')"
            )
            connection.exec_driver_sql(
                "INSERT INTO events "
                "(id, organizer_id, event_code, name, venue, category, event_datetime, "
                "total_seats, available_seats) VALUES "
                "(1, 1, 'EVT-LEGACY', 'Legacy Event', 'Hall', 'Music', "
                "'2030-01-01 12:00:00', 20, 18)"
            )
            connection.exec_driver_sql(
                "INSERT INTO bookings "
                "(id, user_id, event_id, tickets, total_price, status) "
                "VALUES (1, 1, 1, 2, 40.00, 'pending')"
            )

            command.upgrade(config, "head")
            inspector = inspect(connection)
            assert "ck_bookings_status_supported" in {
                check["name"] for check in inspector.get_check_constraints("bookings")
            }
            assert connection.exec_driver_sql(
                "SELECT status FROM bookings WHERE id = 1"
            ).scalar_one() == "confirmed"
            assert connection.exec_driver_sql(
                "SELECT count(*) FROM bookings WHERE id = 1 AND tickets = 2"
            ).scalar_one() == 1

            command.downgrade(config, booking_revision.down_revision)
            assert connection.exec_driver_sql(
                "SELECT status FROM bookings WHERE id = 1"
            ).scalar_one() == "confirmed"
            assert connection.exec_driver_sql(
                "SELECT count(*) FROM bookings WHERE id = 1"
            ).scalar_one() == 1
    finally:
        engine.dispose()


def _assert_columns(inspector: Inspector, table_name: str, expected: set[str]) -> None:
    actual = {column["name"] for column in inspector.get_columns(table_name)}
    assert expected <= actual


def _assert_constraints(inspector: Inspector) -> None:
    assert any(
        constraint.get("column_names") == ["email"]
        for constraint in inspector.get_unique_constraints("users")
    )
    assert any(
        constraint.get("column_names") == ["event_code"]
        for constraint in inspector.get_unique_constraints("events")
    )

    booking_foreign_keys = inspector.get_foreign_keys("bookings")
    assert {foreign_key["referred_table"] for foreign_key in booking_foreign_keys} == {
        "users",
        "events",
    }
    event_foreign_keys = inspector.get_foreign_keys("events")
    assert any(
        foreign_key["constrained_columns"] == ["organizer_id"]
        and foreign_key["referred_table"] == "users"
        for foreign_key in event_foreign_keys
    )

    event_checks = {
        constraint["name"] for constraint in inspector.get_check_constraints("events")
    }
    booking_checks = {
        constraint["name"]
        for constraint in inspector.get_check_constraints("bookings")
    }
    user_checks = {
        constraint["name"] for constraint in inspector.get_check_constraints("users")
    }
    assert "ck_users_role_supported" in user_checks
    assert "ck_events_total_seats_positive" in event_checks
    assert "ck_events_available_seats_range" in event_checks
    assert "ck_events_ticket_price_nonnegative" in event_checks
    event_columns = {column["name"] for column in inspector.get_columns("events")}
    assert {"poster_url", "official_url"}.issubset(event_columns)
    assert "ck_bookings_tickets_positive" in booking_checks
    assert "ck_bookings_total_price_nonnegative" in booking_checks
    assert "ck_bookings_status_supported" in booking_checks
