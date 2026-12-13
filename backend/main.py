"""FastAPI application entry point."""

from pathlib import Path
import logging

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.staticfiles import StaticFiles

from app.api.routes import router as api_router
from app.core.config import get_cors_origins
from app.services.poster_storage import get_upload_directory

logger = logging.getLogger("event_ticket_api")

app = FastAPI(
    title="Event Ticket Booking API",
    description="API for the Event Ticket Booking System.",
    version="0.1.0",
)


@app.middleware("http")
async def handle_unexpected_request_errors(request: Request, call_next):
    """Return a generic 500 response so outer CORS middleware can decorate it."""
    try:
        return await call_next(request)
    except Exception as error:
        logger.error("Unhandled request error (%s)", type(error).__name__)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )


app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(api_router, prefix="/api")

_STATIC_DIRECTORY = Path(__file__).resolve().parent / "static"
app.mount(
    "/uploads",
    StaticFiles(directory=get_upload_directory(), check_dir=False),
    name="event-posters",
)
app.mount(
    "/demo-posters",
    StaticFiles(directory=_STATIC_DIRECTORY / "demo-posters", check_dir=False),
    name="demo-event-posters",
)

_SENSITIVE_FIELDS = {
    "password",
    "hashed_password",
    "token",
    "access_token",
    "refresh_token",
    "authorization",
}


def _redact_sensitive_values(value: object) -> object:
    if isinstance(value, dict):
        return {
            key: "[redacted]"
            if isinstance(key, str) and key.lower() in _SENSITIVE_FIELDS
            else _redact_sensitive_values(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_sensitive_values(item) for item in value]
    return value


@app.exception_handler(RequestValidationError)
async def redact_sensitive_validation_input(
    _request: Request, error: RequestValidationError
) -> JSONResponse:
    """Avoid echoing submitted passwords or tokens in validation responses."""
    safe_errors = []
    for item in error.errors():
        safe_item = dict(item)
        location = item.get("loc", ())
        if any(
            isinstance(part, str) and part.lower() in _SENSITIVE_FIELDS
            for part in location
        ):
            safe_item["input"] = "[redacted]"
        elif "input" in safe_item:
            safe_item["input"] = _redact_sensitive_values(safe_item["input"])
        safe_errors.append(safe_item)
    return JSONResponse(
        status_code=422,
        content={"detail": jsonable_encoder(safe_errors)},
    )
