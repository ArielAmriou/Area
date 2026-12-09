#
# EPITECH PROJECT, 2026
# Projects
# File description:
# main.py
#

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .modules import auth, health, users
from .modules.connectors import discord

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://localhost:8081"
    ).split(",")
    if origin.strip()
]

app = FastAPI(title="AREA")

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
app.include_router(discord.router)
