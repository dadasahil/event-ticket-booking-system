"""Verify identity tokens issued by Google Identity Services."""

from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request
from google.oauth2 import id_token


class GoogleOAuthNotConfiguredError(RuntimeError):
    """Raised when the Google OAuth client ID has not been configured."""


class InvalidGoogleCredentialError(ValueError):
    """Raised when Google cannot verify the supplied identity credential."""


@dataclass(frozen=True)
class GoogleIdentity:
    """The verified, minimal profile used to find or create an account."""

    subject: str
    email: str
    name: str


def verify_google_credential(credential: str) -> GoogleIdentity:
    """Verify Google's signed ID token and require a verified email address."""
    load_dotenv(dotenv_path=Path.cwd() / ".env", override=False)
    client_id = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    if not client_id:
        raise GoogleOAuthNotConfiguredError

    try:
        claims = id_token.verify_oauth2_token(
            credential,
            Request(),
            audience=client_id,
        )
    except (ValueError, GoogleAuthError) as error:
        raise InvalidGoogleCredentialError from error

    email = claims.get("email")
    subject = claims.get("sub")
    if claims.get("email_verified") is not True or not email or not subject:
        raise InvalidGoogleCredentialError

    name = str(claims.get("name") or email.split("@", 1)[0]).strip()[:100]
    if not name:
        name = email.split("@", 1)[0][:100]

    return GoogleIdentity(
        subject=str(subject),
        email=str(email).strip().casefold(),
        name=name,
    )
