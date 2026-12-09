from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings, read from environment variables."""

    postgres_user: str = "area"
    postgres_password: str
    postgres_host: str = "db"
    postgres_port: int = 5432
    postgres_db: str = "area"
    discord_webhook_url: str = ""


settings = Settings()
