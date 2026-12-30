"""Catalogue of the services, actions and REActions, read from the registry.

The front uses it to list what a user can pick, and `params_schema` (JSON Schema
of the parameters) to build the form. Nothing is listed by hand here: a new
entry in `ACTIONS` or `REACTIONS` shows up on its own.

`/actions` and `/reactions` need a login. `/about.json` is public: it is the
service discovery of the subject, the same data grouped by service.
"""

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from app.dependencies import CurrentUser
from app.models.edge import DEFAULT_BRANCH

from .registry import ACTIONS, REACTIONS

router = APIRouter(tags=["connectors"])


class CatalogItem(BaseModel):
    key: str
    service: str
    name: str
    description: str
    params_schema: dict[str, Any]
    branches: list[str]
    """The outputs the next steps can hang from (ADR-0015): `["out"]` for most.
    A trigger always has `["out"]`. A condition (`logic.if`) has
    `["true", "false"]` with no `else_ifs`, and `else_if_1`, `else_if_2`... in
    between, one per item of `else_ifs` (ADR-0016)."""


def _catalog(entries: dict[str, Any]) -> list[CatalogItem]:
    """One item per entry, sorted by key. Both registries have the same fields."""
    return [
        CatalogItem(
            key=key,
            service=entry.service,
            name=entry.name,
            description=entry.description,
            params_schema=entry.model.model_json_schema(),
            branches=list(getattr(entry, "branches", (DEFAULT_BRANCH,))),
        )
        for key, entry in sorted(entries.items())
    ]


class ServiceEntry(BaseModel):
    name: str
    actions: list[CatalogItem]
    reactions: list[CatalogItem]


class About(BaseModel):
    version: int
    services: list[ServiceEntry]


ABOUT_VERSION = 1
"""Version of the shape of `/about.json`. Raise it when the shape changes."""


@router.get("/about.json")
def about() -> About:
    """Service discovery: every service with its actions and REActions."""
    actions = _catalog(ACTIONS)
    reactions = _catalog(REACTIONS)
    names = sorted({item.service for item in actions + reactions})
    return About(
        version=ABOUT_VERSION,
        services=[
            ServiceEntry(
                name=name,
                actions=[item for item in actions if item.service == name],
                reactions=[item for item in reactions if item.service == name],
            )
            for name in names
        ],
    )


@router.get("/actions")
def list_actions(_user: CurrentUser) -> list[CatalogItem]:
    """The actions (triggers) a workflow can start from."""
    return _catalog(ACTIONS)


@router.get("/reactions")
def list_reactions(_user: CurrentUser) -> list[CatalogItem]:
    """The REActions a workflow can run."""
    return _catalog(REACTIONS)
