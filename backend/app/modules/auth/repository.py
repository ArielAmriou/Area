#
# EPITECH PROJECT, 2026
# Projects
# File description:
# repository.py
#

"""Queries on the user_identities table, and the users they sign in."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User, UserIdentity


def get_identity(db: Session, provider: str, subject: str) -> UserIdentity | None:
    return db.scalar(
        select(UserIdentity).where(
            UserIdentity.provider == provider, UserIdentity.subject == subject
        )
    )


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def create_user_without_password(db: Session, email: str) -> User:
    """A user created through an external provider: it has no password."""
    user = User(email=email, hashed_password=None)
    db.add(user)
    db.flush()
    return user


def add_identity(
    db: Session, user_id: int, provider: str, subject: str, email: str | None
) -> UserIdentity:
    identity = UserIdentity(
        user_id=user_id, provider=provider, subject=subject, email=email
    )
    db.add(identity)
    db.flush()
    return identity
