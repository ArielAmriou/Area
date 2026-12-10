import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.models import User

from .helpers import PASSWORD, login, register

# --- /auth/register ---


def test_register_returns_created_user(client: TestClient) -> None:
    response = client.post(
        "/auth/register", json={"email": "alice@example.com", "password": PASSWORD}
    )

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "alice@example.com"
    assert body["is_active"] is True
    assert body["is_superuser"] is False
    assert isinstance(body["id"], int)
    assert "created_at" in body


def test_register_never_returns_the_password(client: TestClient) -> None:
    body = register(client, "alice@example.com")

    assert "password" not in body
    assert "hashed_password" not in body


def test_register_stores_a_hash_not_the_password(
    client: TestClient, db: Session
) -> None:
    register(client, "alice@example.com")

    user = db.scalar(select(User).where(User.email == "alice@example.com"))
    assert user is not None
    assert user.hashed_password != PASSWORD


def test_register_duplicate_email_is_rejected(client: TestClient) -> None:
    register(client, "alice@example.com")

    response = client.post(
        "/auth/register", json={"email": "alice@example.com", "password": PASSWORD}
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Email already registered"


def test_register_concurrent_duplicate_is_rejected(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Simulate a race: another request inserted the same email after our
    # "does it exist?" check, so the check misses it and the database's
    # unique constraint is what stops the duplicate.
    register(client, "alice@example.com")

    with monkeypatch.context() as m:
        m.setattr(db, "scalar", lambda *args, **kwargs: None)
        response = client.post(
            "/auth/register", json={"email": "alice@example.com", "password": PASSWORD}
        )

    assert response.status_code == 409
    assert response.json()["detail"] == "Email already registered"
    # The session was rolled back and still works.
    assert login(client, "alice@example.com")


def test_register_stores_the_email_in_lowercase(client: TestClient) -> None:
    body = register(client, "Alice.Smith@EXAMPLE.com")

    assert body["email"] == "alice.smith@example.com"


def test_register_emails_are_case_insensitive(client: TestClient) -> None:
    register(client, "alice@example.com")

    response = client.post(
        "/auth/register", json={"email": "ALICE@example.com", "password": PASSWORD}
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Email already registered"


def test_register_email_too_long_is_rejected(client: TestClient) -> None:
    # Valid shape, but 257 characters: over the 254 limit for an email address.
    domain = ".".join(["b" * 60] * 3) + ".com"
    response = client.post(
        "/auth/register",
        json={"email": "a" * 69 + "@" + domain, "password": PASSWORD},
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "email"]


def test_register_cannot_make_yourself_admin(client: TestClient) -> None:
    response = client.post(
        "/auth/register",
        json={"email": "alice@example.com", "password": PASSWORD, "is_superuser": True},
    )

    assert response.status_code == 201
    assert response.json()["is_superuser"] is False


@pytest.mark.parametrize(
    ("payload", "bad_field"),
    [
        ({"email": "not-an-email", "password": PASSWORD}, "email"),
        ({"email": "alice@example.com", "password": "short"}, "password"),
        ({"email": "alice@example.com", "password": "x" * 129}, "password"),
        ({"password": PASSWORD}, "email"),
        ({"email": "alice@example.com"}, "password"),
    ],
)
def test_register_invalid_body_is_rejected(
    client: TestClient, payload: dict, bad_field: str
) -> None:
    response = client.post("/auth/register", json=payload)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", bad_field]


# --- /auth/login ---


def test_login_returns_a_bearer_token(client: TestClient) -> None:
    user = register(client, "alice@example.com")

    response = client.post(
        "/auth/login", data={"username": "alice@example.com", "password": PASSWORD}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert decode_access_token(body["access_token"]) == str(user["id"])


def test_login_wrong_password_is_rejected(client: TestClient) -> None:
    register(client, "alice@example.com")

    response = client.post(
        "/auth/login",
        data={"username": "alice@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_login_unknown_email_gives_the_same_error(client: TestClient) -> None:
    # Same message as a wrong password, so it doesn't reveal which emails exist.
    response = client.post(
        "/auth/login", data={"username": "nobody@example.com", "password": PASSWORD}
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


@pytest.mark.parametrize(
    "login_email", ["Alice@Example.com", "ALICE@EXAMPLE.COM", "  alice@example.com "]
)
def test_login_email_is_case_insensitive(client: TestClient, login_email: str) -> None:
    user = register(client, "alice@example.com")

    response = client.post(
        "/auth/login", data={"username": login_email, "password": PASSWORD}
    )

    assert response.status_code == 200
    assert decode_access_token(response.json()["access_token"]) == str(user["id"])


def test_login_password_too_long_is_rejected(client: TestClient) -> None:
    register(client, "alice@example.com")

    response = client.post(
        "/auth/login",
        data={"username": "alice@example.com", "password": "x" * 129},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_login_inactive_user_is_rejected(client: TestClient, db: Session) -> None:
    user = register(client, "alice@example.com")
    db_user = db.get(User, user["id"])
    assert db_user is not None
    db_user.is_active = False
    db.commit()

    response = client.post(
        "/auth/login", data={"username": "alice@example.com", "password": PASSWORD}
    )

    assert response.status_code == 401


def test_login_expects_form_data_not_json(client: TestClient) -> None:
    register(client, "alice@example.com")

    response = client.post(
        "/auth/login", json={"username": "alice@example.com", "password": PASSWORD}
    )

    assert response.status_code == 422


def test_login_token_works_on_a_protected_route(client: TestClient) -> None:
    register(client, "alice@example.com")
    token = login(client, "alice@example.com")

    response = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json()["email"] == "alice@example.com"
