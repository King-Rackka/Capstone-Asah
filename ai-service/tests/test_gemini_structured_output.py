import asyncio
from unittest.mock import AsyncMock, MagicMock

from app.services import gemini_service


SCHEMA = {
    "type": "object",
    "properties": {
        "status": {
            "type": "string",
            "enum": ["answered", "unavailable"],
        },
        "answer": {"type": "string"},
        "evidence": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "chunk_id": {"type": "string"},
                    "quote": {"type": "string"},
                },
                "required": ["chunk_id", "quote"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["status", "answer", "evidence"],
    "additionalProperties": False,
}


def mock_gemini(monkeypatch):
    monkeypatch.setattr(
        gemini_service, "GEMINI_API_KEY", "test-only-key"
    )
    monkeypatch.setattr(
        gemini_service, "GEMINI_MODEL", "test-model"
    )
    monkeypatch.setattr(
        gemini_service, "GEMINI_TIMEOUT_SECONDS", 8
    )

    client = MagicMock()
    aio = MagicMock()

    client.aio.__aenter__ = AsyncMock(return_value=aio)
    client.aio.__aexit__ = AsyncMock(return_value=False)

    response = MagicMock()
    response.text = '{"status":"unavailable","answer":"","evidence":[]}'

    aio.models.generate_content = AsyncMock(
        return_value=response
    )

    factory = MagicMock(return_value=client)

    monkeypatch.setattr(
        gemini_service.genai, "Client", factory
    )

    return aio.models.generate_content, factory


def test_plain_generation_preserves_existing_call(monkeypatch):
    generate, _ = mock_gemini(monkeypatch)

    result = asyncio.run(
        gemini_service.generate_response_async("test prompt")
    )

    generate.assert_awaited_once_with(
        model="test-model",
        contents="test prompt",
    )

    assert result


def test_structured_generation_passes_json_schema(monkeypatch):
    generate, _ = mock_gemini(monkeypatch)

    result = asyncio.run(
        gemini_service.generate_response_async(
            "test prompt",
            response_json_schema=SCHEMA,
        )
    )

    generate.assert_awaited_once()

    kwargs = generate.await_args.kwargs

    assert kwargs["model"] == "test-model"
    assert kwargs["contents"] == "test prompt"

    config = kwargs["config"]

    assert config.response_mime_type == "application/json"
    assert config.response_json_schema == SCHEMA
    assert config.response_schema is None
    assert result


def test_structured_generation_preserves_timeout_and_retry(monkeypatch):
    _, factory = mock_gemini(monkeypatch)

    asyncio.run(
        gemini_service.generate_response_async(
            "test prompt",
            response_json_schema=SCHEMA,
        )
    )

    options = factory.call_args.kwargs["http_options"]

    assert options.timeout == 8000
    assert options.retry_options.attempts == 1
    assert options.headers["X-Server-Timeout"] == "10"


def test_structured_generation_does_not_rewrite_response(monkeypatch):
    generate, _ = mock_gemini(monkeypatch)

    raw = '{"status":"answered","answer":"test","evidence":[{"text":"invalid"}]}'

    generate.return_value.text = raw

    result = asyncio.run(
        gemini_service.generate_response_async(
            "test prompt",
            response_json_schema=SCHEMA,
        )
    )

    assert result == raw
