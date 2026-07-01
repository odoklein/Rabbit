from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql+asyncpg://rabbit:rabbit@localhost:5432/rabbit"
    scrapyd_url: str = "http://127.0.0.1:6800"
    proxy_pool_url: str = ""
    secret_key: str = "dev-secret-change-me"


settings = Settings()
