#
# EPITECH PROJECT, 2026
# Projects
# File description:
# users.py
#


from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field

PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128


def normalize_email(email: str) -> str:
    """Emails are stored and compared in lowercase, so they are case-insensitive."""
    return email.strip().lower()


# EmailStr checks the address is valid (max 254 characters), then we lowercase it.
Email = Annotated[EmailStr, AfterValidator(normalize_email)]


class UserCreate(BaseModel):
    email: Email
    password: str = Field(
        min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH
    )


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    is_active: bool
    is_superuser: bool
    created_at: datetime
