"""Sign in with Google (OIDC, ADR-0016). Google itself is replaced by a fake token
exchange that returns an ID token built here."""

from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import parse_qs, urlparse

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import ACCESS_TOKEN_COOKIE, decode_access_token
from app.models import User, UserIdentity
from app.modules.auth import google

from .helpers import register

CLIENT_ID = "test-client-id.apps.googleusercontent.com"
SUBJECT = "109876543210987654321"


@pytest.fixture(autouse=True)
def google_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "google_client_id", CLIENT_ID)
    monkeypatch.setattr(settings, "google_client_secret", "test-client-secret")
    monkeypatch.setattr(settings, "web_url", "https://web.test")


def id_token(token_nonce: str, /, **claims: Any) -> str:
    """An ID token like Google's. The key is irrelevant: the signature isn't checked."""
    now = datetime.now(UTC)
    payload = {
        "iss": "https://accounts.google.com",
        "aud": CLIENT_ID,
        "sub": SUBJECT,
        "email": "alice@gmail.com",
        "email_verified": True,
        "iat": now,
        "exp": now + timedelta(hours=1),
        "nonce": token_nonce,
    }
    payload.update(claims)
    # A claim set to None is left out of the token.
    for key in [k for k, v in payload.items() if v is None]:
        del payload[key]
    return jwt.encode(payload, "any-key-" + "x" * 32, algorithm="HS256")


def fake_google(monkeypatch: pytest.MonkeyPatch, **claims: Any) -> None:
    """Make the token exchange return an ID token with these claims."""

    async def exchange_code(code: str, flow: google.FlowState) -> google.GoogleIdentity:
        assert code == "the-code"
        return google.read_id_token(id_token(flow.nonce, **claims), flow.nonce)

    monkeypatch.setattr(google, "exchange_code", exchange_code)


def start(client: TestClient) -> str:
    """Call /auth/google/login and return the state it sent to Google."""
    response = client.get("/auth/google/login", follow_redirects=False)
    assert response.status_code == 307
    query = parse_qs(urlparse(response.headers["location"]).query)
    return query["state"][0]


def callback(client: TestClient, state: str, **params: str) -> str:
    """Call /auth/google/callback as Google would; return where it redirects."""
    response = client.get(
        "/auth/google/callback",
        params={"code": "the-code", "state": state, **params},
        follow_redirects=False,
    )
    assert response.status_code == 303
    return response.headers["location"]


def signed_in_user_id(client: TestClient) -> int:
    token = client.cookies.get(ACCESS_TOKEN_COOKIE)
    assert token is not None
    subject = decode_access_token(token)
    assert subject is not None
    return int(subject)


# --- /auth/google/login ---


def test_login_redirects_to_google_with_state_nonce_and_pkce(
    client: TestClient,
) -> None:
    response = client.get("/auth/google/login", follow_redirects=False)

    assert response.status_code == 307
    location = urlparse(response.headers["location"])
    assert f"{location.scheme}://{location.netloc}{location.path}" == (
        google.AUTHORIZATION_ENDPOINT
    )
    query = parse_qs(location.query)
    assert query["client_id"] == [CLIENT_ID]
    assert query["response_type"] == ["code"]
    assert query["scope"] == ["openid email"]
    assert query["redirect_uri"] == [settings.google_redirect_uri]
    assert query["code_challenge_method"] == ["S256"]
    for name in ("state", "nonce", "code_challenge"):
        assert len(query[name][0]) >= 32

    cookie = response.headers["set-cookie"]
    assert cookie.startswith(f"{google.FLOW_COOKIE}=")
    assert "HttpOnly" in cookie
    assert "Path=/auth/google" in cookie
    assert "samesite=lax" in cookie.lower()


def test_login_when_google_is_not_configured(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "google_client_id", "")

    response = client.get("/auth/google/login", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == (
        "https://web.test/login?error=google_unavailable"
    )


# --- /auth/google/callback: who gets signed in ---


def test_new_google_account_creates_a_user_without_password(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_google(monkeypatch)

    location = callback(client, start(client))

    assert location == "https://web.test"
    user = db.scalars(select(User).where(User.email == "alice@gmail.com")).one()
    assert user.hashed_password is None
    assert signed_in_user_id(client) == user.id
    identity = db.scalars(select(UserIdentity)).one()
    assert (identity.provider, identity.subject, identity.user_id) == (
        "google",
        SUBJECT,
        user.id,
    )


def test_verified_email_is_linked_to_the_existing_local_account(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    local = register(client, "alice@gmail.com")
    client.cookies.clear()
    fake_google(monkeypatch, email="Alice@Gmail.com")

    location = callback(client, start(client))

    assert location == "https://web.test"
    assert signed_in_user_id(client) == local["id"]
    assert db.scalars(select(User)).all() == [db.get(User, local["id"])]
    assert db.scalars(select(UserIdentity)).one().user_id == local["id"]


def test_linked_account_signs_in_even_if_its_google_email_changed(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_google(monkeypatch)
    callback(client, start(client))
    first_id = signed_in_user_id(client)
    client.cookies.clear()

    fake_google(monkeypatch, email="new-address@gmail.com", email_verified=False)
    location = callback(client, start(client))

    assert location == "https://web.test"
    assert signed_in_user_id(client) == first_id


@pytest.mark.parametrize("verified", [False, "false"])
def test_unverified_email_is_refused(
    client: TestClient,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
    verified: bool | str,
) -> None:
    register(client, "alice@gmail.com")
    client.cookies.clear()
    fake_google(monkeypatch, email_verified=verified)

    location = callback(client, start(client))

    assert location == "https://web.test/login?error=email_not_verified"
    assert ACCESS_TOKEN_COOKIE not in client.cookies
    assert db.scalars(select(UserIdentity)).all() == []


def test_email_verified_as_the_string_true_is_accepted(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_google(monkeypatch, email_verified="true")

    assert callback(client, start(client)) == "https://web.test"


def test_disabled_account_is_refused(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    local = register(client, "alice@gmail.com")
    client.cookies.clear()
    user = db.get(User, local["id"])
    assert user is not None
    user.is_active = False
    db.commit()
    fake_google(monkeypatch)

    location = callback(client, start(client))

    assert location == "https://web.test/login?error=account_disabled"
    assert ACCESS_TOKEN_COOKIE not in client.cookies


def test_google_only_account_cannot_log_in_with_a_password(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_google(monkeypatch)
    callback(client, start(client))
    client.cookies.clear()

    response = client.post(
        "/auth/login", data={"username": "alice@gmail.com", "password": "anything1"}
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


# --- /auth/google/callback: refused answers ---


def test_wrong_state_is_refused(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_google(monkeypatch)
    start(client)

    location = callback(client, "not-the-state")

    assert location == "https://web.test/login?error=google_failed"
    assert ACCESS_TOKEN_COOKIE not in client.cookies


def test_callback_without_the_flow_cookie_is_refused(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_google(monkeypatch)
    state = start(client)
    client.cookies.clear()

    assert callback(client, state) == "https://web.test/login?error=google_failed"


def test_tampered_flow_cookie_is_refused(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_google(monkeypatch)
    state = start(client)
    flow_cookie = client.cookies.get(google.FLOW_COOKIE)
    client.cookies.clear()
    client.cookies.set(google.FLOW_COOKIE, f"{flow_cookie}x", path="/auth/google")

    assert callback(client, state) == "https://web.test/login?error=google_failed"


def test_callback_deletes_the_flow_cookie(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_google(monkeypatch)
    callback(client, start(client))

    assert google.FLOW_COOKIE not in client.cookies


def test_user_cancelling_on_google(client: TestClient) -> None:
    state = start(client)

    response = client.get(
        "/auth/google/callback",
        params={"error": "access_denied", "state": state},
        follow_redirects=False,
    )

    assert response.headers["location"] == (
        "https://web.test/login?error=google_cancelled"
    )


# --- ID token checks ---


@pytest.mark.parametrize(
    "claims",
    [
        {"aud": "another-app.apps.googleusercontent.com"},
        {"iss": "https://evil.example.com"},
        {"exp": datetime.now(UTC) - timedelta(minutes=5)},
        {"nonce": "another-nonce"},
        {"sub": None},
    ],
    ids=["audience", "issuer", "expired", "nonce", "no-subject"],
)
def test_bad_id_token_is_refused(claims: dict[str, Any]) -> None:
    token = id_token("the-nonce", **claims)

    with pytest.raises(google.GoogleSignInError):
        google.read_id_token(token, "the-nonce")


def test_issuer_without_https_is_accepted() -> None:
    identity = google.read_id_token(
        id_token("the-nonce", iss="accounts.google.com"), "the-nonce"
    )

    assert identity.subject == SUBJECT
    assert identity.email_verified is True
