from fastapi import APIRouter

from . import discord_hook

router = APIRouter(prefix="/discord", tags=["discord"])
router.include_router(discord_hook.router)
