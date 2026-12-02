from typing import TYPE_CHECKING

import pydantic
import pytest

from pipeline.settings import EdgarSettings, McpSettings

if TYPE_CHECKING:
    from pathlib import Path


def test_the_edgar_user_agent_is_read_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("EDGAR_USER_AGENT", "Jane Doe jane@example.com")

    # pydantic-settings fills the field from env vars
    settings = EdgarSettings()  # type: ignore[call-arg]

    assert settings.edgar_user_agent == "Jane Doe jane@example.com"


def test_a_missing_edgar_user_agent_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("EDGAR_USER_AGENT", raising=False)

    with pytest.raises(pydantic.ValidationError, match="edgar_user_agent"):
        # pydantic-settings fills the field from env vars
        EdgarSettings()  # type: ignore[call-arg]


def test_an_empty_edgar_user_agent_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EDGAR_USER_AGENT", "")

    with pytest.raises(pydantic.ValidationError, match="edgar_user_agent"):
        # pydantic-settings fills the field from env vars
        EdgarSettings()  # type: ignore[call-arg]


def test_the_api_base_url_is_read_from_the_environment(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("API_BASE_URL", "http://localhost:8011")

    assert McpSettings().api_base_url == "http://localhost:8011"


def test_the_api_base_url_defaults_to_the_api_s_host_port(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("API_BASE_URL", raising=False)

    assert McpSettings().api_base_url == "http://localhost:8001"


def test_the_api_base_url_is_read_from_the_dotenv_file_of_the_working_directory(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("API_BASE_URL", raising=False)
    (tmp_path / ".env").write_text("API_PORT=8011\nAPI_BASE_URL=http://localhost:8011\n")

    assert McpSettings().api_base_url == "http://localhost:8011"
