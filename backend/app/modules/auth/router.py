#
# EPITECH PROJECT, 2026
# Projects
# File description:
# auth.py
#


from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.security import (
    ACCESS_TOKEN_COOKIE,
    DUMMY_HASH,
    create_access_token,
    hash_password,
    verify_password,
)
from app.dependencies import DbSession
from app.models import User
from app.schemas.token import Token
from app.schemas.users import (
    PASSWORD_MAX_LENGTH,
    UserCreate,
    UserRead,
    normalize_email,
)

router = APIRouter(prefix="/auth", tags=["auth"])


# HttpOnly: page scripts cannot read the cookie, so an XSS cannot steal the token.
# SameSite=Lax: the browser does not send it on cross-site POST/PUT/DELETE
# requests, which blocks CSRF. Secure: HTTPS only (and http://localhost).
# set and clear must use the same attributes, or the browser keeps the old cookie.
def set_access_token_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=ACCESS_TOKEN_COOKIE,
        value=token,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )


def clear_access_token_cookie(response: Response) -> None:
    response.delete_cookie(
        key=ACCESS_TOKEN_COOKIE,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(user_in: UserCreate, db: DbSession) -> User:
    existing = db.scalar(select(User).where(User.email == user_in.email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
        )

    user = User(email=user_in.email, hashed_password=hash_password(user_in.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # Another request registered the same email between our check and this commit.
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
        ) from None
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DbSession,
    response: Response,
) -> Token:
    """Log in. The token is set as an HttpOnly cookie (web app) and also
    returned in the body (mobile app, which sends it as a Bearer header)."""
    login_failed = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect email or password",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # No account can have a password this long (registration refuses it),
    # so don't spend time hashing it.
    if len(form_data.password) > PASSWORD_MAX_LENGTH:
        raise login_failed

    # OAuth2 forms call the field "username"; here it holds the email.
    email = normalize_email(form_data.username)
    user = db.scalar(select(User).where(User.email == email))

    if user is None:
        verify_password(form_data.password, DUMMY_HASH)
        authenticated = False
    else:
        authenticated = verify_password(form_data.password, user.hashed_password)

    if user is None or not authenticated or not user.is_active:
        raise login_failed

    token = create_access_token(subject=str(user.id))
    set_access_token_cookie(response, token)
    return Token(access_token=token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    """Remove the auth cookie. The JWT itself stays valid until it expires:
    clients holding it in a Bearer header must drop it themselves."""
    clear_access_token_cookie(response)
