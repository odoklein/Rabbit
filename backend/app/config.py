"""Application configuration, loaded from environment / .env via pydantic-settings."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    # Core
    rabbit_env: str = "production"
    app_version: str = "1.0.0"
    rabbit_domain: str = ""

    # Database (container-side URL used by the backend)
    database_url: str = "postgresql+psycopg://rabbit:rabbit@postgres:5432/rabbit"

    # Auth / JWT
    jwt_secret: str = "insecure-dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 720
    admin_email: str = "admin@rabbit.local"
    admin_password: str = "admin"
    cors_origins: str = "*"

    # Scrapyd
    scrapyd_url: str = "http://host.docker.internal:6800"
    scrapyd_project: str = "rabbit"
    scrapyd_spider: str = "gmaps"

    # Scraper defaults (also stored in DB settings; these seed the first row)
    proxy_url: str = ""
    proxy_rotation: bool = True
    concurrency: int = 4
    download_timeout: int = 60
    retries: int = 3
    google_delay: float = 2.0
    playwright_headless: bool = True
    user_agent: str = (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    )
    workers: int = 2

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
