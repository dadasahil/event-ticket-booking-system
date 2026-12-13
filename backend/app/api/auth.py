"""HTTP endpoints for user registration, login, and identity lookup."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.google_identity import (
    GoogleOAuthNotConfiguredError,
    InvalidGoogleCredentialError,
)
from app.core.security import create_access_token
from app.db.session import get_db
from app.models import User
from app.schemas.auth import (
    GoogleLoginRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import (
    DuplicateEmailError,
    GoogleAccountConflictError,
    authenticate_user,
    authenticate_google_user,
    register_user,
)


router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a regular user",
    responses={
        409: {"description": "Email is already registered"},
        422: {"description": "Request fields are missing or invalid"},
    },
)
def register(
    payload: RegisterRequest,
    session: Annotated[Session, Depends(get_db)],
) -> User:
    """Register an account; public registration always assigns the user role."""
    try:
        return register_user(
            session,
            name=payload.name,
            email=str(payload.email),
            password=payload.password,
        )
    except DuplicateEmailError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        ) from error


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in and receive a JWT access token",
    responses={
        401: {"description": "Email or password is incorrect"},
        422: {"description": "Request fields are missing or invalid"},
    },
)
def login(
    payload: LoginRequest,
    session: Annotated[Session, Depends(get_db)],
) -> TokenResponse:
    """Verify credentials and issue a signed Bearer access token."""
    user = authenticate_user(
        session, email=str(payload.email), password=payload.password
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email or password is incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenResponse(
        access_token=create_access_token(user.id),
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/google",
    response_model=TokenResponse,
    summary="Sign in or create an account with Google",
    responses={
        401: {"description": "Google credential is invalid or expired"},
        409: {"description": "Google identity is linked to another account"},
        503: {"description": "Google sign-in is not configured"},
    },
)
def login_with_google(
    payload: GoogleLoginRequest,
    session: Annotated[Session, Depends(get_db)],
) -> TokenResponse:
    """Verify a Google identity, create/find its user, and issue this app's JWT."""
    try:
        user = authenticate_google_user(session, credential=payload.credential)
    except GoogleOAuthNotConfiguredError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is not configured",
        ) from error
    except InvalidGoogleCredentialError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google sign-in could not verify this account",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
    except GoogleAccountConflictError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This Google account cannot be linked to the existing account",
        ) from error

    return TokenResponse(
        access_token=create_access_token(user.id),
        user=UserResponse.model_validate(user),
    )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Return the currently authenticated user",
    responses={401: {"description": "Missing, invalid, or expired Bearer token"}},
)
def read_current_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Return safe details for the user authenticated by the Bearer token."""
    return current_user
