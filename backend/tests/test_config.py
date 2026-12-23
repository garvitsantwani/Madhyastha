"""Verify configuration loading without provider credentials or network calls."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from madhyastha.config import Settings

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def clean_llm_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for field_name in Settings.model_fields:
        monkeypatch.delenv(field_name.upper(), raising=False)


def test_example_supports_offline_setup() -> None:
    settings = Settings(_env_file=ROOT / ".env.example")

    assert settings.llm_provider == "fake"
    assert settings.llm_model is None
    assert settings.llm_api_key is None
    assert settings.llm_timeout_seconds == 30


def test_environment_overrides_dotenv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text(
        "LLM_PROVIDER=example-provider\nLLM_MODEL=file-model\nLLM_API_KEY=file-secret\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LLM_MODEL", "environment-model")
    monkeypatch.setenv("LLM_API_KEY", "environment-secret")

    settings = Settings()

    assert settings.llm_provider == "example-provider"
    assert settings.llm_model == "environment-model"
    assert settings.llm_api_key is not None
    assert settings.llm_api_key.get_secret_value() == "environment-secret"
    assert "environment-secret" not in repr(settings)
    assert "llm_api_key" not in settings.model_dump()


def test_invalid_timeout_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "0")

    with pytest.raises(ValidationError, match="llm_timeout_seconds"):
        Settings(_env_file=None)
