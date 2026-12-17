from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_api_key: SecretStr = Field(min_length=1)
    llm_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    llm_model: str = "gemini-2.5-flash"
    llm_max_retries: int = Field(default=3, ge=0)
    llm_request_timeout_seconds: float = Field(default=60, gt=0)
    llm_max_rpm: int = Field(default=10, ge=1)
    redis_url: str = Field(min_length=1)
