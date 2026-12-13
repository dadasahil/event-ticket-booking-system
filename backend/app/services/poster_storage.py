"""Safe local storage for administrator supplied event poster images."""

import os
from pathlib import Path
from uuid import uuid4


MAX_POSTER_BYTES = 5 * 1024 * 1024
_POSTER_TYPES = {
    "image/jpeg": (".jpg", lambda data: data.startswith(b"\xff\xd8\xff")),
    "image/png": (".png", lambda data: data.startswith(b"\x89PNG\r\n\x1a\n")),
    "image/webp": (
        ".webp",
        lambda data: len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP",
    ),
}


class PosterTooLargeError(ValueError):
    """Raised when an uploaded poster exceeds the configured request limit."""


class InvalidPosterError(ValueError):
    """Raised when a poster is not an allowed raster image."""


def get_upload_directory() -> Path:
    """Return the configured poster folder, defaulting to backend/static/uploads."""
    configured_directory = os.getenv("EVENT_POSTER_UPLOAD_DIR")
    if configured_directory:
        return Path(configured_directory).expanduser().resolve()
    return Path(__file__).resolve().parents[2] / "static" / "uploads"


def save_poster(contents: bytes, content_type: str | None) -> str:
    """Validate image bytes and save under a generated, non-user-controlled name."""
    if len(contents) > MAX_POSTER_BYTES:
        raise PosterTooLargeError
    image_type = _POSTER_TYPES.get(content_type or "")
    if image_type is None or not image_type[1](contents):
        raise InvalidPosterError

    directory = get_upload_directory()
    directory.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4().hex}{image_type[0]}"
    (directory / filename).write_bytes(contents)
    return f"/uploads/{filename}"


def delete_uploaded_poster(poster_url: str | None) -> None:
    """Remove only files created by this service; bundled demo art is retained."""
    if not poster_url or not poster_url.startswith("/uploads/"):
        return
    filename = poster_url.removeprefix("/uploads/")
    if "/" in filename or "\\" in filename:
        return
    stem, separator, suffix = filename.partition(".")
    if len(stem) != 32 or not separator or suffix not in {"jpg", "png", "webp"}:
        return
    (get_upload_directory() / filename).unlink(missing_ok=True)
