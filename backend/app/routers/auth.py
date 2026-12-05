#
# EPITECH PROJECT, 2026
# Projects
# File description:
# auth.py
#


from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select

from ..core.security import (
    DUMMY_HASH,
    create_access_token,
    hash_password,
    verify_password,
)
from ..dependencies import DbSession
from ..models import User
from ..schemas.token import Token
from ..schemas.users import UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(user_in: UserCreate, db: DbSession) -> User:
    existing = db.scalar(select(User).where(User.email == user_in.email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
        )

    user = User(email=user_in.email, hashed_password=hash_password(user_in.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession
) -> Token:
    # OAuth2 forms call the field "username"; here it holds the email.
    user = db.scalar(select(User).where(User.email == form_data.username))

    if user is None:
        verify_password(form_data.password, DUMMY_HASH)
        authenticated = False
    else:
        authenticated = verify_password(form_data.password, user.hashed_password)

    if user is None or not authenticated or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return Token(access_token=create_access_token(subject=str(user.id)))
