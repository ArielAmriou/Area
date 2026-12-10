#
# EPITECH PROJECT, 2026
# Projects
# File description:
# init.py
#

"""All database tables. Import each new model here so Alembic sees it."""

from app.models.user import User

__all__ = ["User"]
