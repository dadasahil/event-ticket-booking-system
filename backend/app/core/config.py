"""Authentication settings loaded from environment variables or .env."""

from dataclasses import dataclass
import os
from urllib.parse import urlsplit

from app.core.environment import load_backend_environment


class AuthConfigurationError(ValueError):
    """Raised when required authentication settings are invalid."""


class CorsConfigurationError(ValueError):
    """Raised when allowed frontend origins are not valid HTTP origins."""


def get_cors_origins() -> list[str]:
    """Read an explicit list of allowed browser origins from the environment."""
    load_backend_environment()
    raw_origins = os.getenv("CORS_ORIGINS", "")
    configured_origins = raw_origins.split(",") if raw_origins.strip() else [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    origins: list[str] = []
    for configured_origin in configured_origins:
        origin = configured_origin.strip().rstrip("/")
        parsed = urlsplit(origin)
        if (
            not origin
            or origin == "*"
            or parsed.scheme not in {"http", "https"}
            or not parsed.netloc
            or parsed.path
            or parsed.query
            or parsed.fragment
        ):
            raise CorsConfigurationError(
                "CORS_ORIGINS must be a comma-separated list of explicit HTTP or HTTPS origins."
            )
        origins.append(origin)
    return origins


@dataclass(frozen=True)
class AuthSettings:
    """Settings required to issue and validate access tokens."""

    secret_key: str
    algorithm: str
    access_token_expire_minutes: int


def get_auth_settings() -> AuthSettings:
    """Read and validate authentication settings without logging secrets."""
    load_backend_environment()

    secret_key = os.getenv("JWT_SECRET_KEY", "")
    if not secret_key:
        raise AuthConfigurationError(
            "JWT_SECRET_KEY is required; set it in the environment or backend/.env."
        )
    if secret_key.startswith("replace-with-") or len(secret_key.encode("utf-8")) < 32:
        raise AuthConfigurationError(
            "JWT_SECRET_KEY must be replaced with a random secret of at least 32 bytes."
        )

    algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    if algorithm != "HS256":
        raise AuthConfigurationError("JWT_ALGORITHM must be HS256.")

    raw_expiration = os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    try:
        expiration = int(raw_expiration)
    except ValueError as error:
        raise AuthConfigurationError(
            "ACCESS_TOKEN_EXPIRE_MINUTES must be a positive integer."
        ) from error
    if expiration < 1:
        raise AuthConfigurationError(
            "ACCESS_TOKEN_EXPIRE_MINUTES must be a positive integer."
        )

    return AuthSettings(
        secret_key=secret_key,
        algorithm=algorithm,
        access_token_expire_minutes=expiration,
    )
