#
# EPITECH PROJECT, 2026
# Projects
# File description:
# security.py
#

from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from .config import settings

password_hash = PasswordHash.recommended()

# Name of the HttpOnly cookie that carries the access token for the web app.
ACCESS_TOKEN_COOKIE = "access_token"

# Used to spend the same time verifying when the user does not exist (timing attack mitigation).
DUMMY_HASH = password_hash.hash("dummy-password")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def create_access_token(subject: str, expires_delta: timedelta | None = None) -> str:
    expire = datetime.now(UTC) + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    payload = {"sub": subject, "exp": expire}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> str | None:
    """Return the token's subject, or None if the token is invalid or expired."""
    try:
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.algorithm]
        )
    except jwt.InvalidTokenError:
        return None
    return payload.get("sub")
