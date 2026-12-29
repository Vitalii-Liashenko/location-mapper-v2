from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_port: int = 8080
    db_port: int = 5433
    db_username: str = "dev"
    db_password: SecretStr = SecretStr("dev")
    chroma_url: str = "http://localhost:8002"
    openai_api_key: SecretStr | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
