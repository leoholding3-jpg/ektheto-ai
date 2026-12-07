import os
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Ektheto API"
    app_version: str = "1.4.0"
    environment: str = "development"
    cors_origins: str = "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5500,http://127.0.0.1:5500"
    database_url: str = os.getenv(
        "DATABASE_URL",
        "sqlite:////" + os.getenv("RENDER_SQLITE_DIR", "/tmp/ektheto").strip("/") + "/ektheto.db"
        if os.getenv("RENDER_EXTERNAL_HOSTNAME") else "sqlite:///./ektheto.db",
    )
    founder_name: str = "Leopoldino Pinto Alfredo"
    model_artifacts_dir: str = "model-artifacts"
    api_auth_required: bool = False
    api_key_salt: str = "local-development-only"
    data_encryption_key: str = ""
    sightengine_user: str = ""
    sightengine_secret: str = ""
    local_media_mode: str = "auto"
    ektheto_model_cache: str = ""
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"
    openai_api_key: str = ""
    openai_model: str = "gpt-6-luna"
    newsdata_api_key: str = ""
    gnews_api_key: str = ""
    newsapi_api_key: str = ""
    news_cache_ttl: int = 300
    news_request_timeout: float = 10.0
    news_auto_refresh_interval: int = 600
    news_concurrency: int = 5

    model_config = SettingsConfigDict(
        env_file=(".env", ".env.database"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
