"""Shared loading of environment variables from the backend project file."""

from pathlib import Path

from dotenv import load_dotenv


BACKEND_DOTENV = Path(__file__).resolve().parents[2] / ".env"


def load_backend_environment() -> None:
    """Load backend/.env independently of the process working directory."""
    load_dotenv(dotenv_path=BACKEND_DOTENV, override=False)
