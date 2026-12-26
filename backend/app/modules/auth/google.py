#
# EPITECH PROJECT, 2026
# Projects
# File description:
# google.py
#

"""Sign in with Google: the OpenID Connect authorization code flow (ADR-0015).

Docs: https://developers.google.com/identity/openid-connect/openid-connect
Endpoints come from https://accounts.google.com/.well-known/openid-configuration
"""

import base64
import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlencode

import httpx
import jwt

from app.core.config import settings

PROVIDER = "google"
AUTHORIZATION_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
ISSUERS = ["https://accounts.google.com", "accounts.google.com"]

# HttpOnly cookie that keeps state, nonce and PKCE verifier between /login and /callback.
FLOW_COOKIE = "google_oidc_flow"
FLOW_COOKIE_PATH = "/auth/google"
FLOW_LIFETIME = timedelta(minutes=10)
# Stops an access token from being accepted as a flow cookie, and the reverse.
FLOW_TOKEN_TYPE = "google_oidc_flow"


class GoogleSignInError(Exception):
    """The sign-in failed. `code` is sent to the web client as ?error=<code>."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class FlowState:
    """Random values of one sign-in attempt, kept in the signed flow cookie."""

    state: str
    nonce: str
    code_verifier: str


@dataclass(frozen=True)
class GoogleIdentity:
    """What the ID token says about the user."""

    subject: str
    email: str | None
    email_verified: bool


def is_configured() -> bool:
    return bool(settings.google_client_id and settings.google_client_secret)


def new_flow() -> FlowState:
    return FlowState(
        state=secrets.token_urlsafe(32),
        nonce=secrets.token_urlsafe(32),
        code_verifier=secrets.token_urlsafe(64),
    )


def encode_flow(flow: FlowState) -> str:
    """Sign the flow, so the browser can keep it but not change it."""
    payload = {
        "typ": FLOW_TOKEN_TYPE,
        "state": flow.state,
        "nonce": flow.nonce,
        "code_verifier": flow.code_verifier,
        "exp": datetime.now(UTC) + FLOW_LIFETIME,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_flow(token: str | None) -> FlowState:
    if token is None:
        raise GoogleSignInError("google_failed")
    try:
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.algorithm]
        )
    except jwt.InvalidTokenError:
        raise GoogleSignInError("google_failed") from None
    if payload.get("typ") != FLOW_TOKEN_TYPE:
        raise GoogleSignInError("google_failed")
    return FlowState(
        state=str(payload["state"]),
        nonce=str(payload["nonce"]),
        code_verifier=str(payload["code_verifier"]),
    )


def authorization_url(flow: FlowState) -> str:
    """Google's sign-in page, for this attempt."""
    # PKCE (RFC 7636), S256 as listed in Google's discovery document.
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(flow.code_verifier.encode()).digest())
        .rstrip(b"=")
        .decode()
    )
    params = {
        "response_type": "code",
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_redirect_uri,
        "scope": "openid email",
        "state": flow.state,
        "nonce": flow.nonce,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "prompt": "select_account",
    }
    return f"{AUTHORIZATION_ENDPOINT}?{urlencode(params)}"


async def exchange_code(code: str, flow: FlowState) -> GoogleIdentity:
    """Trade the authorization code for an ID token and read the user from it."""
    data = {
        "code": code,
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        "redirect_uri": settings.google_redirect_uri,
        "grant_type": "authorization_code",
        "code_verifier": flow.code_verifier,
    }
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(TOKEN_ENDPOINT, data=data)
            response.raise_for_status()
            id_token = response.json()["id_token"]
    except httpx.HTTPError, ValueError, KeyError:
        raise GoogleSignInError("google_failed") from None
    return read_id_token(id_token, flow.nonce)


def read_id_token(id_token: str, nonce: str) -> GoogleIdentity:
    """Check the ID token's claims and return the user it describes.

    The signature is not checked: the token comes straight from Google's token
    endpoint over HTTPS, in answer to a request authenticated with our client
    secret. Google's docs say this is enough to trust it (OIDC Core 3.1.3.7
    allows it too). Never use this for an ID token received any other way.
    The issuer, audience, expiry and nonce are still checked.
    """
    try:
        claims: dict[str, Any] = jwt.decode(
            id_token,
            options={
                "verify_signature": False,
                "verify_exp": True,
                "verify_iat": True,
                "verify_aud": True,
                "verify_iss": True,
                "require": ["iss", "aud", "exp", "iat", "sub"],
            },
            audience=settings.google_client_id,
            issuer=ISSUERS,
        )
    except jwt.InvalidTokenError:
        raise GoogleSignInError("google_failed") from None

    if not secrets.compare_digest(str(claims.get("nonce", "")), nonce):
        raise GoogleSignInError("google_failed")

    email = claims.get("email")
    # Google's example ID token has "email_verified": "true", as a string.
    email_verified = claims.get("email_verified") in (True, "true")
    return GoogleIdentity(
        subject=str(claims["sub"]),
        email=str(email) if email else None,
        email_verified=email_verified,
    )
