"""Administrator-only dashboard endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.db.session import get_db
from app.models import User
from app.schemas.admin import AdminDashboardResponse
from app.schemas.events import EventPage, EventResponse
from app.services import admin_service


router = APIRouter(prefix="/admin", tags=["administration"])
SessionDependency = Annotated[Session, Depends(get_db)]
AdminDependency = Annotated[User, Depends(require_admin)]


@router.get("/dashboard", response_model=AdminDashboardResponse)
def get_dashboard(
    session: SessionDependency, _admin: AdminDependency
) -> AdminDashboardResponse:
    return AdminDashboardResponse(**admin_service.get_dashboard_summary(session))


@router.get("/events", response_model=EventPage)
def list_admin_events(
    session: SessionDependency,
    _admin: AdminDependency,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> EventPage:
    items, total = admin_service.list_events(session, limit=limit, offset=offset)
    return EventPage(
        items=[EventResponse.model_validate(event) for event in items],
        total=total,
        limit=limit,
        offset=offset,
    )
