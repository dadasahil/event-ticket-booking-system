"""Response models for administrator-only dashboard data."""

from pydantic import BaseModel


class AdminDashboardResponse(BaseModel):
    total_events: int
    upcoming_events: int
    total_bookings: int
    available_seats: int
