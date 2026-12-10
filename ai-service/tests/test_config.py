import runpy
from pathlib import Path

import pytest


CONFIG_PATH = (
    Path(__file__).resolve().parents[1]
    / "app"
    / "config.py"
)

BASE_DIR = CONFIG_PATH.parent.parent


@pytest.fixture
def isolated_config(monkeypatch):
    # Prevent tests from reading the real local .env.
    monkeypatch.setattr(
        "dotenv.load_dotenv",
        lambda *args, **kwargs: False,
    )

    for variable in (
        "GEMINI_TIMEOUT_SECONDS",
        "SLM_TIMEOUT_SECONDS",
        "CHROMA_PATH",
        "AI_SERVICE_TOKEN",
    ):
        monkeypatch.delenv(variable, raising=False)

    return lambda: runpy.run_path(str(CONFIG_PATH))


# ==================================================
# Existing configuration tests (AI-03)
# ==================================================


def test_missing_config_uses_defaults(isolated_config):
    config = isolated_config()

    assert config["GEMINI_TIMEOUT_SECONDS"] == 8
    assert config["SLM_TIMEOUT_SECONDS"] == 8
    assert config["CHROMA_PATH"] == BASE_DIR / "chroma_db"


@pytest.mark.parametrize("value", ["", "   "])
def test_blank_config_uses_defaults(
    monkeypatch, isolated_config, value
):
    monkeypatch.setenv("GEMINI_TIMEOUT_SECONDS", value)
    monkeypatch.setenv("SLM_TIMEOUT_SECONDS", value)
    monkeypatch.setenv("CHROMA_PATH", value)

    config = isolated_config()

    assert config["GEMINI_TIMEOUT_SECONDS"] == 8
    assert config["SLM_TIMEOUT_SECONDS"] == 8
    assert config["CHROMA_PATH"] == BASE_DIR / "chroma_db"


def test_custom_config_is_preserved(
    monkeypatch, isolated_config
):
    monkeypatch.setenv("GEMINI_TIMEOUT_SECONDS", "5")
    monkeypatch.setenv("SLM_TIMEOUT_SECONDS", "7")
    monkeypatch.setenv("CHROMA_PATH", "./custom_chroma")

    config = isolated_config()

    assert config["GEMINI_TIMEOUT_SECONDS"] == 5
    assert config["SLM_TIMEOUT_SECONDS"] == 7
    assert config["CHROMA_PATH"] == BASE_DIR / "custom_chroma"


@pytest.mark.parametrize(
    "variable",
    ["GEMINI_TIMEOUT_SECONDS", "SLM_TIMEOUT_SECONDS"],
)
def test_invalid_timeout_raises_error(
    monkeypatch, isolated_config, variable
):
    monkeypatch.setenv(variable, "invalid")

    with pytest.raises(ValueError):
        isolated_config()


# ==================================================
# Service token configuration tests (AI-05)
# ==================================================


def test_missing_ai_service_token(isolated_config):
    config = isolated_config()

    assert config["AI_SERVICE_TOKEN"] == ""


@pytest.mark.parametrize(
    "value",
    ["", "   ", "\t\n"],
)
def test_blank_ai_service_token(
    monkeypatch,
    isolated_config,
    value,
):
    monkeypatch.setenv(
        "AI_SERVICE_TOKEN",
        value,
    )

    config = isolated_config()

    assert config["AI_SERVICE_TOKEN"] == ""


def test_custom_ai_service_token(
    monkeypatch,
    isolated_config,
):
    monkeypatch.setenv(
        "AI_SERVICE_TOKEN",
        "local-test-token",
    )

    config = isolated_config()

    assert (
        config["AI_SERVICE_TOKEN"]
        == "local-test-token"
    )


def test_ai_service_token_whitespace(
    monkeypatch,
    isolated_config,
):
    monkeypatch.setenv(
        "AI_SERVICE_TOKEN",
        "   local-test-token   ",
    )

    config = isolated_config()

    assert (
        config["AI_SERVICE_TOKEN"]
        == "local-test-token"
    )
