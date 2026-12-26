#
# EPITECH PROJECT, 2026
# Projects
# File description:
# init.py
#

"""All database tables. Import each new model here so Alembic sees it."""

from app.models.hook import Hook
from app.models.node import Node
from app.models.user import User
from app.models.user_identity import UserIdentity
from app.models.workflow import Workflow, WorkflowArchive

__all__ = ["Hook", "Node", "User", "UserIdentity", "Workflow", "WorkflowArchive"]
