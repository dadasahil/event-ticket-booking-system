"""Administrator dashboard use cases."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.repositories import admin_repository


def get_dashboard_summary(session: Session) -> dict[str, int]:
    return admin_repository.get_dashboard_summary(session, now=datetime.now(timezone.utc))


def list_events(
    session: Session, *, limit: int, offset: int
):
    return admin_repository.list_all_events(
        session,
        now=datetime.now(timezone.utc),
        limit=limit,
        offset=offset,
    )
