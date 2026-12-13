"""HTTP routes for the API."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.bookings import router as bookings_router
from app.api.events import router as events_router
from app.db.session import get_db

router = APIRouter()
router.include_router(auth_router)
router.include_router(admin_router)
router.include_router(events_router)
router.include_router(bookings_router)


@router.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Report whether the API process is responding."""
    return {"status": "ok"}


@router.get("/health/db", tags=["health"])
def database_health_check(
    session: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    """Check database reachability without exposing connection details."""
    try:
        result = session.execute(text("SELECT 1")).scalar_one()
        if result != 1:
            raise SQLAlchemyError("Database health query returned an unexpected result")
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        ) from None
    return {"status": "ok", "database": "reachable"}
