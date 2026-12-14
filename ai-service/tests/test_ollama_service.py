"""Unit tests for Ollama generation and error handling."""

import asyncio
import json
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from app.services import ollama_service


OLLAMA_ENDPOINT = "http://localhost:11434/api/generate"


@pytest.fixture
def mock_post(monkeypatch):
    """Mock Ollama HTTP requests without calling the real service."""

    monkeypatch.setattr(
        ollama_service,
        "OLLAMA_URL",
        "http://localhost:11434",
    )
    monkeypatch.setattr(
        ollama_service,
        "OLLAMA_MODEL",
        "qwen3:4b-instruct",
    )
    monkeypatch.setattr(
        ollama_service,
        "SLM_TIMEOUT_SECONDS",
        8,
    )

    with patch.object(
        ollama_service.httpx,
        "AsyncClient",
    ) as mock_client:
        instance = (
            mock_client.return_value
            .__aenter__.return_value
        )

        instance.post = AsyncMock()

        yield instance.post


def make_response(status_code=200, **kwargs):
    """Create a real HTTP response for mocked requests."""

    return httpx.Response(
        status_code=status_code,
        request=httpx.Request(
            "POST",
            OLLAMA_ENDPOINT,
        ),
        **kwargs,
    )


def test_successful_generation(mock_post):
    mock_post.return_value = make_response(
        json={
            "response": "  Jawaban Ollama berhasil  "
        }
    )

    result = asyncio.run(
        ollama_service.generate_response_async(
            "Pertanyaan dummy"
        )
    )

    assert result == "Jawaban Ollama berhasil"

    mock_post.assert_awaited_once()

    args, kwargs = mock_post.call_args

    assert args[0] == OLLAMA_ENDPOINT

    payload = kwargs["json"]

    assert payload["model"] == "qwen3:4b-instruct"
    assert payload["prompt"] == "Pertanyaan dummy"
    assert payload["stream"] is False
    assert payload["keep_alive"] == "5m"

    assert payload["options"] == {
        "num_ctx": 4096,
        "num_predict": 128,
        "temperature": 0.3,
    }


@pytest.mark.parametrize(
    "status_code",
    [404, 503],
)
def test_http_error(mock_post, status_code):
    mock_post.return_value = make_response(
        status_code=status_code,
        json={"error": "Simulasi HTTP error"},
    )

    with pytest.raises(httpx.HTTPStatusError) as exc:
        asyncio.run(
            ollama_service.generate_response_async(
                "Pertanyaan dummy"
            )
        )

    assert exc.value.response.status_code == status_code

    mock_post.assert_awaited_once()


@pytest.mark.parametrize(
    "error_type",
    [
        httpx.ConnectError,
        httpx.ReadTimeout,
    ],
)
def test_network_error(mock_post, error_type):
    mock_post.side_effect = error_type(
        "Simulasi network error",
        request=httpx.Request(
            "POST",
            OLLAMA_ENDPOINT,
        ),
    )

    with pytest.raises(error_type):
        asyncio.run(
            ollama_service.generate_response_async(
                "Pertanyaan dummy"
            )
        )

    mock_post.assert_awaited_once()


@pytest.mark.parametrize(
    "response_body",
    [
        [],
        {},
        {"response": None},
        {"response": 123},
        {"response": ["Jawaban"]},
        {"response": ""},
        {"response": "   "},
    ],
)
def test_invalid_response(mock_post, response_body):
    mock_post.return_value = make_response(
        json=response_body,
    )

    with pytest.raises(RuntimeError):
        asyncio.run(
            ollama_service.generate_response_async(
                "Pertanyaan dummy"
            )
        )

    mock_post.assert_awaited_once()


def test_invalid_json(mock_post):
    mock_post.return_value = make_response(
        content=b"invalid-json",
        headers={
            "Content-Type": "application/json"
        },
    )

    with pytest.raises(json.JSONDecodeError):
        asyncio.run(
            ollama_service.generate_response_async(
                "Pertanyaan dummy"
            )
        )

    mock_post.assert_awaited_once()


def test_application_timeout(
    monkeypatch,
    mock_post,
):
    monkeypatch.setattr(
        ollama_service,
        "SLM_TIMEOUT_SECONDS",
        0.05,
    )

    cancelled = False

    async def slow_response(*args, **kwargs):
        nonlocal cancelled

        try:
            await asyncio.Future()
        except asyncio.CancelledError:
            cancelled = True
            raise

    mock_post.side_effect = slow_response

    with pytest.raises(TimeoutError):
        asyncio.run(
            ollama_service.generate_response_async(
                "Simulasi respons lambat"
            )
        )

    assert cancelled is True

    mock_post.assert_awaited_once()


@pytest.mark.parametrize(
    "variable, value",
    [
        ("OLLAMA_URL", None),
        ("OLLAMA_MODEL", None),
        ("SLM_TIMEOUT_SECONDS", 0),
        ("SLM_TIMEOUT_SECONDS", -1),
    ],
)
def test_invalid_configuration(
    monkeypatch,
    mock_post,
    variable,
    value,
):
    monkeypatch.setattr(
        ollama_service,
        variable,
        value,
    )

    with pytest.raises(ValueError):
        asyncio.run(
            ollama_service.generate_response_async(
                "Pertanyaan dummy"
            )
        )

    mock_post.assert_not_awaited()