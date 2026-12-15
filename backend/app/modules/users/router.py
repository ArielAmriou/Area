#
# EPITECH PROJECT, 2026
# Projects
# File description:
# users.py
#


from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.dependencies import CurrentSuperuser, CurrentUser, DbSession
from app.models import User
from app.schemas.users import UserRead

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/", response_model=list[UserRead])
def read_users(
    _admin: CurrentSuperuser,
    db: DbSession,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> Sequence[User]:
    """List users, ordered by id. Admins only."""
    return db.scalars(select(User).order_by(User.id).offset(skip).limit(limit)).all()


@router.get("/me", response_model=UserRead)
def read_me(current_user: CurrentUser) -> User:
    return current_user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(current_user: CurrentUser, db: DbSession) -> None:
    """Delete the logged-in user's account. Its tokens stop working."""
    db.delete(current_user)
    db.commit()


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, _admin: CurrentSuperuser, db: DbSession) -> None:
    """Delete any user's account. Admins only."""
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    db.delete(user)
    db.commit()
