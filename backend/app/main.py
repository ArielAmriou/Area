from fastapi import FastAPI

from .modules import health

app = FastAPI(title="AREA")

app.include_router(health.router)
