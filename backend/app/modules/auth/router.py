#
# EPITECH PROJECT, 2026
# Projects
# File description:
# auth.py
#


import secrets
from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import RedirectResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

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

from . import google, repository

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

    if user is None or user.hashed_password is None:
        # No account, or an account created with Google (no password): same time
        # spent and same answer as a wrong password.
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


# --- Sign in with Google (OIDC, ADR-0015) ---


def _web_login_error(code: str) -> RedirectResponse:
    """Back to the web client's login page, which shows the error."""
    query = urlencode({"error": code})
    return RedirectResponse(
        f"{settings.web_url}/login?{query}", status.HTTP_303_SEE_OTHER
    )


def _sign_in_google_user(db: Session, identity: google.GoogleIdentity) -> User:
    """Find the local user of a Google account, linking or creating it if needed.

    - Google account already linked: its user.
    - Not linked yet: only with an email Google has verified. It is linked to the
      local user with that email if there is one, otherwise a new user without a
      password is created. An unverified email is refused: anyone could claim it.
    """
    linked = repository.get_identity(db, google.PROVIDER, identity.subject)
    if linked is not None:
        user = db.get(User, linked.user_id)
        if user is None or not user.is_active:
            raise google.GoogleSignInError("account_disabled")
        return user

    if identity.email is None or not identity.email_verified:
        raise google.GoogleSignInError("email_not_verified")
    email = normalize_email(identity.email)

    user = repository.get_user_by_email(db, email)
    if user is not None and not user.is_active:
        raise google.GoogleSignInError("account_disabled")
    if user is None:
        user = repository.create_user_without_password(db, email)
    repository.add_identity(db, user.id, google.PROVIDER, identity.subject, email)
    try:
        db.commit()
    except IntegrityError:
        # The same Google account or email was linked by another request meanwhile.
        db.rollback()
        raise google.GoogleSignInError("google_failed") from None
    db.refresh(user)
    return user


@router.get(
    "/google/login",
    response_class=RedirectResponse,
    status_code=status.HTTP_307_TEMPORARY_REDIRECT,
)
def google_login() -> RedirectResponse:
    """Start signing in with Google: the browser goes to Google's sign-in page.

    The web client links to this route; it is not called with fetch.
    """
    if not google.is_configured():
        return _web_login_error("google_unavailable")

    flow = google.new_flow()
    response = RedirectResponse(
        google.authorization_url(flow), status.HTTP_307_TEMPORARY_REDIRECT
    )
    # SameSite=Lax: sent back when Google redirects the browser to /callback
    # (a top-level GET navigation). Path: only the Google routes receive it.
    response.set_cookie(
        key=google.FLOW_COOKIE,
        value=google.encode_flow(flow),
        max_age=int(google.FLOW_LIFETIME.total_seconds()),
        path=google.FLOW_COOKIE_PATH,
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )
    return response


@router.get(
    "/google/callback",
    response_class=RedirectResponse,
    status_code=status.HTTP_303_SEE_OTHER,
)
async def google_callback(
    db: DbSession,
    flow_cookie: Annotated[str | None, Cookie(alias=google.FLOW_COOKIE)] = None,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
) -> RedirectResponse:
    """Google sends the browser back here. On success, set the auth cookie and
    go to the web client; on failure, go to its login page with ?error=<code>.

    Error codes: google_cancelled, google_failed, google_unavailable,
    email_not_verified, account_disabled.
    """
    try:
        if not google.is_configured():
            raise google.GoogleSignInError("google_unavailable")
        if error is not None:
            # The user closed or refused Google's consent screen.
            raise google.GoogleSignInError(
                "google_cancelled" if error == "access_denied" else "google_failed"
            )
        flow = google.decode_flow(flow_cookie)
        # state ties this answer to the attempt this browser started (CSRF).
        if (
            code is None
            or state is None
            or not secrets.compare_digest(state, flow.state)
        ):
            raise google.GoogleSignInError("google_failed")
        identity = await google.exchange_code(code, flow)
        # The database session is synchronous: don't block the event loop with it.
        user = await run_in_threadpool(_sign_in_google_user, db, identity)
    except google.GoogleSignInError as sign_in_error:
        response = _web_login_error(sign_in_error.code)
    else:
        response = RedirectResponse(settings.web_url, status.HTTP_303_SEE_OTHER)
        set_access_token_cookie(response, create_access_token(subject=str(user.id)))

    # One attempt per flow: the state and nonce can't be replayed.
    response.delete_cookie(
        key=google.FLOW_COOKIE,
        path=google.FLOW_COOKIE_PATH,
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )
    return response
