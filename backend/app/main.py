#
# EPITECH PROJECT, 2026
# Projects
# File description:
# main.py
#

from fastapi import FastAPI

from .routers import auth, health, users

app = FastAPI(title="AREA")

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(users.router)
