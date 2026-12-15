from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models import User

from .helpers import auth_header, login, register


def make_admin(db: Session, user_id: int) -> None:
    user = db.get(User, user_id)
    assert user is not None
    user.is_superuser = True
    db.commit()


# --- GET /users/me: token checks ---


def test_me_returns_the_logged_in_user(client: TestClient) -> None:
    user = register(client, "alice@example.com")
    token = login(client, "alice@example.com")

    response = client.get("/users/me", headers=auth_header(token))

    assert response.status_code == 200
    assert response.json() == user


def test_me_without_token_is_rejected(client: TestClient) -> None:
    response = client.get("/users/me")

    assert response.status_code == 401


@pytest.mark.parametrize(
    "token",
    [
        "not-a-jwt",
        create_access_token(subject="1", expires_delta=timedelta(minutes=-1)),
        create_access_token(subject="not-a-number"),
        create_access_token(subject="999"),  # no such user
    ],
    ids=["garbage", "expired", "non-numeric-subject", "unknown-user"],
)
def test_me_with_bad_token_is_rejected(client: TestClient, token: str) -> None:
    register(client, "alice@example.com")  # user id 1 exists

    response = client.get("/users/me", headers=auth_header(token))

    assert response.status_code == 401
    assert response.json()["detail"] == "Could not validate credentials"


def test_me_with_token_signed_by_another_key_is_rejected(client: TestClient) -> None:
    import jwt

    register(client, "alice@example.com")
    forged = jwt.encode({"sub": "1"}, "another-secret-key-" + "y" * 48, "HS384")

    response = client.get("/users/me", headers=auth_header(forged))

    assert response.status_code == 401


def test_me_user_deactivated_after_login_is_rejected(
    client: TestClient, db: Session
) -> None:
    user = register(client, "alice@example.com")
    token = login(client, "alice@example.com")
    db_user = db.get(User, user["id"])
    assert db_user is not None
    db_user.is_active = False
    db.commit()

    response = client.get("/users/me", headers=auth_header(token))

    assert response.status_code == 401


# --- GET /users/: admin only ---


def test_list_users_as_admin(client: TestClient, db: Session) -> None:
    admin = register(client, "admin@example.com")
    register(client, "bob@example.com")
    make_admin(db, admin["id"])
    token = login(client, "admin@example.com")

    response = client.get("/users/", headers=auth_header(token))

    assert response.status_code == 200
    assert [u["email"] for u in response.json()] == [
        "admin@example.com",
        "bob@example.com",
    ]


def test_list_users_as_regular_user_is_forbidden(client: TestClient) -> None:
    register(client, "bob@example.com")
    token = login(client, "bob@example.com")

    response = client.get("/users/", headers=auth_header(token))

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin privileges required"


def test_list_users_without_token_is_rejected(client: TestClient) -> None:
    response = client.get("/users/")

    assert response.status_code == 401


def test_list_users_pagination(client: TestClient, db: Session) -> None:
    admin = register(client, "admin@example.com")
    for name in ("bob", "carol", "dave"):
        register(client, f"{name}@example.com")
    make_admin(db, admin["id"])
    token = login(client, "admin@example.com")

    response = client.get("/users/?skip=1&limit=2", headers=auth_header(token))

    assert response.status_code == 200
    assert [u["email"] for u in response.json()] == [
        "bob@example.com",
        "carol@example.com",
    ]


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "skip=-1"])
def test_list_users_invalid_pagination_is_rejected(
    client: TestClient, db: Session, query: str
) -> None:
    admin = register(client, "admin@example.com")
    make_admin(db, admin["id"])
    token = login(client, "admin@example.com")

    response = client.get(f"/users/?{query}", headers=auth_header(token))

    assert response.status_code == 422


# --- DELETE /users/me ---


def test_delete_me(client: TestClient, db: Session) -> None:
    user = register(client, "alice@example.com")
    token = login(client, "alice@example.com")

    response = client.delete("/users/me", headers=auth_header(token))

    assert response.status_code == 204
    assert db.get(User, user["id"]) is None
    # The token no longer works and the email can be registered again.
    assert client.get("/users/me", headers=auth_header(token)).status_code == 401
    register(client, "alice@example.com")


def test_delete_me_without_token_is_rejected(client: TestClient) -> None:
    response = client.delete("/users/me")

    assert response.status_code == 401


def test_delete_me_keeps_other_users(client: TestClient, db: Session) -> None:
    register(client, "alice@example.com")
    bob = register(client, "bob@example.com")
    token = login(client, "alice@example.com")

    client.delete("/users/me", headers=auth_header(token))

    assert db.get(User, bob["id"]) is not None


# --- DELETE /users/{user_id}: admin only ---


def test_delete_user_as_admin(client: TestClient, db: Session) -> None:
    admin = register(client, "admin@example.com")
    bob = register(client, "bob@example.com")
    make_admin(db, admin["id"])
    token = login(client, "admin@example.com")

    response = client.delete(f"/users/{bob['id']}", headers=auth_header(token))

    assert response.status_code == 204
    assert db.get(User, bob["id"]) is None


def test_delete_unknown_user_as_admin_is_not_found(
    client: TestClient, db: Session
) -> None:
    admin = register(client, "admin@example.com")
    make_admin(db, admin["id"])
    token = login(client, "admin@example.com")

    response = client.delete("/users/999", headers=auth_header(token))

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


def test_delete_user_as_regular_user_is_forbidden(
    client: TestClient, db: Session
) -> None:
    register(client, "alice@example.com")
    bob = register(client, "bob@example.com")
    token = login(client, "alice@example.com")

    response = client.delete(f"/users/{bob['id']}", headers=auth_header(token))

    assert response.status_code == 403
    assert db.get(User, bob["id"]) is not None


def test_delete_user_without_token_is_rejected(client: TestClient) -> None:
    response = client.delete("/users/1")

    assert response.status_code == 401
