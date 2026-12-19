
"""Unit tests for Gemini and Ollama health checks."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from app.services import health_service


OLLAMA_TAGS_URL = "http://localhost:11434/api/tags"


@pytest.fixture(autouse=True)
def mock_config(monkeypatch):
    config = SimpleNamespace(
        GEMINI_API_KEY="dummy-key",
        GEMINI_MODEL="dummy-gemini-model",
        OLLAMA_URL="http://localhost:11434",
        OLLAMA_MODEL="qwen3:4b-instruct",
        OLLAMA_AUTH_USERNAME=None,
        OLLAMA_AUTH_PASSWORD=None,
    )

    monkeypatch.setattr(
        health_service,
        "config",
        config,
    )

    return config


@pytest.fixture
def mock_gemini():
    with patch.object(
        health_service.genai,
        "Client",
    ) as mock_client:
        instance = (
            mock_client.return_value.aio
            .__aenter__.return_value
        )

        instance.models.get = AsyncMock()

        yield mock_client, instance.models.get


@pytest.fixture
def mock_ollama():
    with patch.object(
        health_service.httpx,
        "AsyncClient",
    ) as mock_client:
        instance = (
            mock_client.return_value
            .__aenter__.return_value
        )

        instance.get = AsyncMock()

        yield mock_client, instance.get


def make_response(status_code=200, **kwargs):
    return httpx.Response(
        status_code=status_code,
        request=httpx.Request(
            "GET",
            OLLAMA_TAGS_URL,
        ),
        **kwargs,
    )


# ==========================================
# Gemini health check
# ==========================================


def test_gemini_up(mock_gemini):
    _, get_model = mock_gemini

    get_model.return_value = SimpleNamespace(
        name="models/dummy-gemini-model"
    )

    result = asyncio.run(
        health_service.check_gemini()
    )

    assert result == "up"

    get_model.assert_awaited_once_with(
        model="dummy-gemini-model"
    )


def test_gemini_invalid_metadata(mock_gemini):
    _, get_model = mock_gemini

    get_model.return_value = SimpleNamespace(
        name=None
    )

    result = asyncio.run(
        health_service.check_gemini()
    )

    assert result == "down"


@pytest.mark.parametrize(
    "variable",
    [
        "GEMINI_API_KEY",
        "GEMINI_MODEL",
    ],
)
def test_gemini_missing_configuration(
    mock_config,
    mock_gemini,
    variable,
):
    mock_client, get_model = mock_gemini

    setattr(mock_config, variable, None)

    result = asyncio.run(
        health_service.check_gemini()
    )

    assert result == "unknown"

    mock_client.assert_not_called()
    get_model.assert_not_awaited()


def test_gemini_provider_error(mock_gemini):
    _, get_model = mock_gemini

    get_model.side_effect = RuntimeError(
        "Simulasi Gemini gagal"
    )

    result = asyncio.run(
        health_service.check_gemini()
    )

    assert result == "down"


def test_gemini_health_timeout(
    monkeypatch,
    mock_gemini,
):
    _, get_model = mock_gemini

    monkeypatch.setattr(
        health_service,
        "HEALTH_TIMEOUT_SECONDS",
        0.05,
    )

    async def slow_response(*args, **kwargs):
        await asyncio.Future()

    get_model.side_effect = slow_response

    result = asyncio.run(
        health_service.check_gemini()
    )

    assert result == "down"

    get_model.assert_awaited_once()


# ==========================================
# Ollama health check
# ==========================================


@pytest.mark.parametrize(
    "model_field",
    ["name", "model"],
)
def test_ollama_up(
    mock_ollama,
    model_field,
):
    _, get_tags = mock_ollama

    get_tags.return_value = make_response(
        json={
            "models": [
                {
                    model_field: "qwen3:4b-instruct"
                }
            ]
        }
    )

    result = asyncio.run(
        health_service.check_ollama()
    )

    assert result == "up"

    get_tags.assert_awaited_once_with(
        OLLAMA_TAGS_URL
    )


@pytest.mark.parametrize(
    "response_body",
    [
        [],
        {},
        {"models": None},
        {"models": []},
        {
            "models": [
                {"name": "other-model"}
            ]
        },
    ],
)
def test_ollama_invalid_or_missing_model(
    mock_ollama,
    response_body,
):
    _, get_tags = mock_ollama

    get_tags.return_value = make_response(
        json=response_body,
    )

    result = asyncio.run(
        health_service.check_ollama()
    )

    assert result == "down"


@pytest.mark.parametrize(
    "variable",
    [
        "OLLAMA_URL",
        "OLLAMA_MODEL",
    ],
)
def test_ollama_missing_configuration(
    mock_config,
    mock_ollama,
    variable,
):
    mock_client, get_tags = mock_ollama

    setattr(mock_config, variable, None)

    result = asyncio.run(
        health_service.check_ollama()
    )

    assert result == "unknown"

    mock_client.assert_not_called()
    get_tags.assert_not_awaited()


def test_ollama_http_error(mock_ollama):
    _, get_tags = mock_ollama

    get_tags.return_value = make_response(
        status_code=503,
        json={
            "error": "Service unavailable"
        },
    )

    result = asyncio.run(
        health_service.check_ollama()
    )

    assert result == "down"


def test_ollama_connection_error(mock_ollama):
    _, get_tags = mock_ollama

    get_tags.side_effect = httpx.ConnectError(
        "Simulasi koneksi gagal",
        request=httpx.Request(
            "GET",
            OLLAMA_TAGS_URL,
        ),
    )

    result = asyncio.run(
        health_service.check_ollama()
    )

    assert result == "down"


def test_ollama_health_timeout(
    monkeypatch,
    mock_ollama,
):
    _, get_tags = mock_ollama

    monkeypatch.setattr(
        health_service,
        "HEALTH_TIMEOUT_SECONDS",
        0.05,
    )

    async def slow_response(*args, **kwargs):
        await asyncio.Future()

    get_tags.side_effect = slow_response

    result = asyncio.run(
        health_service.check_ollama()
    )

    assert result == "down"

    get_tags.assert_awaited_once()