#
# EPITECH PROJECT, 2026
# Projects
# File description:
# config.py
#


from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from environment variables or a .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    algorithm: str = "HS384"
    secret_key: str = Field(min_length=48)
    access_token_expire_minutes: int = 30

    postgres_user: str = "area"
    postgres_password: str
    postgres_host: str = "db"
    postgres_port: int = 5432
    postgres_db: str = "area"


settings = Settings()
