#
# EPITECH PROJECT, 2026
# Projects
# File description:
# dependencies.py
#


from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyCookie, OAuth2PasswordBearer
from sqlalchemy.orm import Session

from .core.database import get_db
from .core.security import ACCESS_TOKEN_COOKIE, decode_access_token
from .models import User

# Two ways to send the access token: the Authorization header (mobile app, API
# clients) or the HttpOnly cookie set by /auth/login (web app). auto_error=False
# so a missing one is not an error by itself: get_current_user checks both.
# tokenUrl must match the login route path.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)
cookie_scheme = APIKeyCookie(name=ACCESS_TOKEN_COOKIE, auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    bearer_token: Annotated[str | None, Depends(oauth2_scheme)],
    cookie_token: Annotated[str | None, Depends(cookie_scheme)],
    db: DbSession,
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # An explicit Authorization header wins over the cookie.
    token = bearer_token or cookie_token
    if token is None:
        raise credentials_exception

    subject = decode_access_token(token)
    if subject is None or not subject.isdigit():
        raise credentials_exception

    user = db.get(User, int(subject))
    if user is None or not user.is_active:
        raise credentials_exception
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_current_superuser(current_user: CurrentUser) -> User:
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return current_user


CurrentSuperuser = Annotated[User, Depends(get_current_superuser)]
