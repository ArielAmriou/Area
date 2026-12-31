#
# EPITECH PROJECT, 2026
# Projects
# File description:
# main.py
#

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.scheduler import create_scheduler
from .core.worker import Workers
from .modules import auth, connectors, health, users, workflow_editor, workflows

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://localhost:8081"
    ).split(",")
    if origin.strip()
]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Run the hook workers and scheduler for as long as the API runs.

    Workers start first and stop last, so no queued check is left without one.
    Before them, the runs a stopped server left `running` are marked `dead`.
    """
    workflows.mark_interrupted_runs()
    workers = Workers()
    workers.start()
    scheduler = create_scheduler()
    scheduler.start()
    yield
    scheduler.shutdown()
    workers.stop()


app = FastAPI(title="AREA", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(connectors.router)
app.include_router(connectors.ai_router)
app.include_router(workflows.router)
app.include_router(workflow_editor.router)
