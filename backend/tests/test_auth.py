"""API and security tests for registration, login, JWTs, and authorization."""

from datetime import timedelta

import pytest
import jwt
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import require_admin
from app.core.config import AuthConfigurationError, get_auth_settings
from app.db.base import Base
from app.db.session import get_db
from app.models import User
from app.core.security import create_access_token, verify_password
from main import app


@pytest.fixture
def auth_client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-signing-key-at-least-32-bytes")
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")

    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client, session_factory
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def _registration_payload(**overrides: str) -> dict[str, str]:
    payload = {
        "name": "Sahil",
        "email": "sahil@example.com",
        "password": "StrongPassword123",
    }
    payload.update(overrides)
    return payload


def _register(client: TestClient) -> dict:
    response = client.post("/api/auth/register", json=_registration_payload())
    assert response.status_code == 201
    return response.json()


def test_jwt_settings_read_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "configured-test-signing-key-at-least-32-bytes")
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "45")

    settings = get_auth_settings()

    assert settings.algorithm == "HS256"
    assert settings.access_token_expire_minutes == 45


def test_jwt_settings_reject_missing_or_weak_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    with pytest.raises(AuthConfigurationError, match="JWT_SECRET_KEY"):
        get_auth_settings()

    monkeypatch.setenv("JWT_SECRET_KEY", "too-short")
    with pytest.raises(AuthConfigurationError, match="at least 32"):
        get_auth_settings()


@pytest.mark.parametrize(
    ("variable", "value", "message"),
    [
        ("JWT_ALGORITHM", "none", "must be HS256"),
        ("ACCESS_TOKEN_EXPIRE_MINUTES", "0", "positive integer"),
        ("ACCESS_TOKEN_EXPIRE_MINUTES", "not-a-number", "positive integer"),
    ],
)
def test_jwt_settings_reject_unsafe_values(
    monkeypatch: pytest.MonkeyPatch, variable: str, value: str, message: str
) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "configured-test-signing-key-at-least-32-bytes")
    monkeypatch.setenv(variable, value)

    with pytest.raises(AuthConfigurationError, match=message):
        get_auth_settings()


def test_registration_hashes_password_and_returns_safe_user(auth_client) -> None:
    client, session_factory = auth_client

    response = client.post("/api/auth/register", json=_registration_payload())

    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "name": "Sahil",
        "email": "sahil@example.com",
        "role": "user",
    }
    assert "password" not in response.json()
    assert "hashed_password" not in response.json()
    with session_factory() as session:
        user = session.scalar(select(User).where(User.email == "sahil@example.com"))
        assert user is not None
        assert user.hashed_password != "StrongPassword123"
        assert user.hashed_password.startswith("$argon2id$")
        assert verify_password("StrongPassword123", user.hashed_password)
        assert user.role == "user"


def test_registration_normalizes_email_and_rejects_duplicates(auth_client) -> None:
    client, _ = auth_client
    _register(client)

    duplicate = client.post(
        "/api/auth/register",
        json=_registration_payload(email="  SAHIL@EXAMPLE.COM "),
    )

    assert duplicate.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "sahil@example.com", "password": "StrongPassword123"},
        {"name": "Sahil", "password": "StrongPassword123"},
        {"name": "Sahil", "email": "sahil@example.com"},
        {"name": "Sahil", "email": "not-an-email", "password": "StrongPassword123"},
        {"name": "Sahil", "email": "sahil@example.com", "password": "short"},
        {"name": "Sahil", "email": "sahil@example.com", "password": "x" * 129},
        {"name": "   ", "email": "sahil@example.com", "password": "StrongPassword123"},
    ],
)
def test_registration_rejects_invalid_or_missing_fields(auth_client, payload) -> None:
    client, _ = auth_client

    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 422


def test_validation_errors_do_not_echo_password_values(auth_client) -> None:
    client, _ = auth_client

    response = client.post(
        "/api/auth/register",
        json=_registration_payload(password="short"),
    )

    assert response.status_code == 422
    password_error = next(
        error
        for error in response.json()["detail"]
        if error["loc"][-1] == "password"
    )
    assert password_error["input"] == "[redacted]"

    missing_name = client.post(
        "/api/auth/register",
        json={"email": "sahil@example.com", "password": "AnotherSecret123"},
    )
    assert missing_name.status_code == 422
    assert "AnotherSecret123" not in missing_name.text


def test_registration_cannot_assign_admin_role(auth_client) -> None:
    client, session_factory = auth_client
    payload = _registration_payload(role="admin")

    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 422
    with session_factory() as session:
        assert session.scalar(select(User.id)) is None


def test_login_returns_bearer_token_and_safe_user(auth_client) -> None:
    client, _ = auth_client
    _register(client)

    response = client.post(
        "/api/auth/login",
        json={"email": "SAHIL@example.com", "password": "StrongPassword123"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"] == {
        "id": 1,
        "name": "Sahil",
        "email": "sahil@example.com",
        "role": "user",
    }
    assert "hashed_password" not in body["user"]


def test_login_uses_same_error_for_unknown_email_and_bad_password(auth_client) -> None:
    client, _ = auth_client
    _register(client)
    wrong_password = client.post(
        "/api/auth/login",
        json={"email": "sahil@example.com", "password": "WrongPassword123"},
    )
    unknown_email = client.post(
        "/api/auth/login",
        json={"email": "unknown@example.com", "password": "WrongPassword123"},
    )

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_login_requires_credentials(auth_client) -> None:
    client, _ = auth_client

    for payload in ({}, {"email": "sahil@example.com"}, {"password": "secret"}):
        response = client.post("/api/auth/login", json=payload)
        assert response.status_code == 422


def test_valid_jwt_authenticates_current_user(auth_client) -> None:
    client, _ = auth_client
    _register(client)
    login = client.post(
        "/api/auth/login",
        json={"email": "sahil@example.com", "password": "StrongPassword123"},
    ).json()

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {login['access_token']}"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == 1
    assert response.json()["role"] == "user"
    claims = jwt.decode(
        login["access_token"],
        "test-only-signing-key-at-least-32-bytes",
        algorithms=["HS256"],
    )
    assert claims["sub"] == "1"
    assert claims["exp"] > claims["iat"]


@pytest.mark.parametrize("authorization", [None, "Bearer malformed", "Basic abc"])
def test_missing_or_invalid_bearer_token_is_rejected(auth_client, authorization) -> None:
    client, _ = auth_client
    headers = {} if authorization is None else {"Authorization": authorization}

    response = client.get("/api/auth/me", headers=headers)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_expired_jwt_is_rejected(auth_client) -> None:
    client, _ = auth_client
    _register(client)
    expired_token = create_access_token(1, expires_delta=timedelta(seconds=-1))

    response = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"}
    )

    assert response.status_code == 401


def test_jwt_signed_with_different_secret_is_rejected(
    auth_client, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, _ = auth_client
    _register(client)
    token = create_access_token(1)
    monkeypatch.setenv("JWT_SECRET_KEY", "a-different-test-signing-key-at-least-32-bytes")

    response = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401


def test_user_deleted_after_token_issue_is_rejected(auth_client) -> None:
    client, session_factory = auth_client
    _register(client)
    token = create_access_token(1)
    with session_factory() as session:
        user = session.get(User, 1)
        assert user is not None
        session.delete(user)
        session.commit()

    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401


def test_admin_dependency_allows_admin_and_rejects_regular_user(auth_client) -> None:
    client, session_factory = auth_client
    _register(client)
    with session_factory() as session:
        user = session.get(User, 1)
        assert user is not None
        with pytest.raises(HTTPException) as error:
            require_admin(current_user=user)
        assert error.value.status_code == 403

        user.role = "admin"
        session.commit()
        assert require_admin(current_user=user) is user

    admin_token = create_access_token(1)
    current_user_response = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert current_user_response.status_code == 200
    assert current_user_response.json()["role"] == "admin"


def test_openapi_documents_auth_routes_and_bearer_security(auth_client) -> None:
    client, _ = auth_client

    schema = client.get("/openapi.json").json()

    assert "/api/auth/register" in schema["paths"]
    assert "/api/auth/login" in schema["paths"]
    assert "/api/auth/me" in schema["paths"]
    assert "HTTPBearer" in schema["components"]["securitySchemes"]
    assert schema["paths"]["/api/auth/me"]["get"]["security"] == [
        {"HTTPBearer": []}
    ]
