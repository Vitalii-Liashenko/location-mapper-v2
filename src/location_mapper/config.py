from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    TomlConfigSettingsSource,
)
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", toml_file="config.toml", extra="ignore")

    app_host: str
    app_port: int
    db_host: str
    db_port: int
    db_name: str
    chroma_url: str
    embedding_model: str
    chat_model: str
    chat_temperature: float
    chat_max_tokens: int
    chat_timeout_seconds: float
    countries_csv_path: Path
    cities_csv_path: Path

    db_username: str
    db_password: SecretStr
    openai_api_key: SecretStr
    # Без ключа admin-ендпоінти вимкнені
    admin_api_key: SecretStr | None = None

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.db_username,
            password=self.db_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        # Порядок задає пріоритет: перше джерело перекриває наступні
        return (
            init_settings,
            env_settings,
            dotenv_settings,
            TomlConfigSettingsSource(settings_cls),
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
