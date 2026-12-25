from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "DBMS"
    app_env: str = "development"
    debug: bool = False
    database_url: str
    log_level: str = "INFO"
    jwt_secret_key: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    admin_password: str | None = None  # only read by the password migration
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.1-flash-lite"
    llm_temperature: float = 0.3
    llm_top_p: float = 0.9
    llm_max_output_tokens: int = 1024
    llm_timeout_seconds: float = 30

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()