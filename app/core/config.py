from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    APP_NAME: str = "LLM Gateway"
    APP_ENV: str = "development"
    DEBUG: bool = False

    # Provider keys — LiteLLM reads these automatically from env
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./gateway.db"

    # Logging
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache
def get_settings() -> Settings:
    return Settings()