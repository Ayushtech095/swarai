from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_SECRET = "dev-only-change-me"


class Settings(BaseSettings):
    """All settings come from env vars prefixed with SWARAI_ (or a .env file)."""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="SWARAI_", extra="ignore")

    app_name: str = "SwarAI API"
    environment: str = "development"  # development | test | production
    database_url: str = "sqlite:///./swarai.db"

    jwt_secret: str = DEV_SECRET
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60 * 24 * 7

    cors_origins: list[str] = ["http://localhost:8000", "http://127.0.0.1:8000"]
    frontend_dir: str | None = None  # when set, the API also serves the web app at /
    seed_melodies: bool = True

    @model_validator(mode="after")
    def _refuse_dev_secret_in_production(self) -> "Settings":
        if self.environment == "production" and (self.jwt_secret == DEV_SECRET or len(self.jwt_secret) < 32):
            raise ValueError("Set SWARAI_JWT_SECRET to a random string of 32+ characters in production.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
