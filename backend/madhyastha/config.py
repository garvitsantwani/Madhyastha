"""Load backend settings from environment variables and a local .env file."""

from typing import Annotated, Literal

from pydantic import Field, HttpUrl, PositiveInt, SecretStr, StringConstraints, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Settings(BaseSettings):
    """Offline defaults allow configuration and testing without credentials."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8-sig",
        env_ignore_empty=True,
        extra="ignore",
        hide_input_in_errors=True,
    )

    llm_provider: NonEmptyText = "fake"
    llm_model: NonEmptyText | None = None
    llm_api_key: SecretStr | None = Field(default=None, exclude=True)
    llm_timeout_seconds: PositiveInt = 30
    llm_base_url: HttpUrl | None = None
    llm_structured_output_method: Literal['json_schema', 'function_calling'] | None = None

    @field_validator("llm_base_url")
    @classmethod
    def require_https(cls, value: HttpUrl | None) -> HttpUrl | None:
        if value is not None and value.scheme != "https":
            raise ValueError("the hosted LLM base URL must use HTTPS")
        return value
