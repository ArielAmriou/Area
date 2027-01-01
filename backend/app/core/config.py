#
# EPITECH PROJECT, 2026
# Projects
# File description:
# config.py
#


from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Repository root .env (shared with docker-compose), found whatever the working directory.
_ROOT_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    """Application settings, read from environment variables or a .env file."""

    model_config = SettingsConfigDict(env_file=(_ROOT_ENV_FILE, ".env"), extra="ignore")

    algorithm: str = "HS384"
    secret_key: str = Field(min_length=48)
    access_token_expire_minutes: int = 30
    # Send the auth cookie over HTTPS only. Browsers also accept it on http://localhost.
    cookie_secure: bool = True

    postgres_user: str = "area"
    postgres_password: str
    postgres_host: str = "db"
    postgres_port: int = 5432
    postgres_db: str = "area"
    discord_webhook_url: str = ""
    telegram_bot_token: str = ""
    mistral_api_key: str = ""
    gemini_api_key: str = ""
    groq_api_key: str = ""


settings = Settings()
