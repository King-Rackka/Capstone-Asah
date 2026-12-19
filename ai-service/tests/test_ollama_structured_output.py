"""Offline tests for structured Ollama generation and SOP failover."""

import asyncio
import json
from unittest.mock import AsyncMock

import httpx
import pytest

from app.services import failover_service, ollama_service
from app.services.sop_document_service import SopChunk
from app.services.sop_grounding_service import (
    parse_grounded_answer,
)

PROMPT = "Bagaimana prosedur membuka toko?"
QUOTE = "Tekan **Buka toko**."

SCHEMA = failover_service.SOP_RESPONSE_JSON_SCHEMA

CHUNKS = [
    SopChunk(
        chunk_id="SOP-002",
        title="Prosedur membuka toko",
        text=QUOTE,
        source="synthetic-test.md",
        section_index=1,
        requires_partner_confirmation=False,
    )
]


def make_answer(quote=QUOTE, chunk_id="SOP-002"):
    return json.dumps({
        "status": "answered",
        "answer": "Tekan Buka toko.",
        "evidence": [
            {
                "chunk_id": chunk_id,
                "quote": quote,
            }
        ],
    })


def validate(raw):
    return parse_grounded_answer(raw, CHUNKS)


@pytest.fixture
def mock_transport(monkeypatch):
    monkeypatch.setattr(
        ollama_service, "OLLAMA_URL",
        "http://127.0.0.1:11434"
    )
    monkeypatch.setattr(
        ollama_service, "OLLAMA_MODEL",
        "test-model"
    )
    monkeypatch.setattr(
        ollama_service, "SLM_TIMEOUT_SECONDS", 8
    )

    state = {
        "requests": [],
        "answer": make_answer(),
        "status_code": 200,
        "timeout": None,
    }

    def handler(request):
        state["requests"].append(request)

        return httpx.Response(
            state["status_code"],
            json={
                "response": state["answer"],
                "done": True,
                "done_reason": "stop",
            },
        )

    original_client = httpx.AsyncClient

    def factory(*args, **kwargs):
        state["timeout"] = kwargs.get("timeout")
        kwargs["transport"] = httpx.MockTransport(handler)
        kwargs["trust_env"] = False

        return original_client(*args, **kwargs)

    monkeypatch.setattr(
        ollama_service.httpx, "AsyncClient", factory
    )

    return state


def get_payload(state):
    assert len(state["requests"]) == 1

    request = state["requests"][0]

    assert request.method == "POST"
    assert str(request.url) == (
        "http://127.0.0.1:11434/api/generate"
    )

    return json.loads(request.content)


def test_plain_generation_preserves_payload(mock_transport):
    result = asyncio.run(
        ollama_service.generate_response_async(PROMPT)
    )

    payload = get_payload(mock_transport)

    assert "format" not in payload

    assert payload == {
        "model": "test-model",
        "prompt": PROMPT,
        "stream": False,
        "keep_alive": "5m",
        "options": {
            "num_ctx": 4096,
            "num_predict": 128,
            "temperature": 0.3,
        },
    }

    assert mock_transport["timeout"] == 8
    assert result == mock_transport["answer"]


def test_structured_generation_payload(mock_transport):
    result = asyncio.run(
        ollama_service.generate_response_async(
            PROMPT,
            response_json_schema=SCHEMA,
        )
    )

    payload = get_payload(mock_transport)

    assert payload["format"] == SCHEMA
    assert payload["options"] == {
        "num_ctx": 4096,
        "num_predict": 256,
        "temperature": 0.3,
    }

    assert payload["model"] == "test-model"
    assert payload["prompt"] == PROMPT
    assert payload["stream"] is False
    assert payload["keep_alive"] == "5m"
    assert mock_transport["timeout"] == 8
    assert result == mock_transport["answer"]


def test_structured_generation_does_not_repair_output(
    mock_transport,
):
    raw = make_answer("Tekan Buka toko.")
    mock_transport["answer"] = raw

    result = asyncio.run(
        ollama_service.generate_response_async(
            PROMPT,
            response_json_schema=SCHEMA,
        )
    )

    assert result == raw


def test_structured_http_error(mock_transport):
    mock_transport["status_code"] = 500

    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(
            ollama_service.generate_response_async(
                PROMPT,
                response_json_schema=SCHEMA,
            )
        )

    assert len(mock_transport["requests"]) == 1


@pytest.fixture
def failed_gemini(monkeypatch):
    gemini = AsyncMock(
        side_effect=TimeoutError("Simulated Gemini timeout")
    )

    monkeypatch.setattr(
        failover_service.gemini_service,
        "generate_response_async",
        gemini,
    )

    return gemini


def test_gemini_failure_uses_structured_ollama(
    mock_transport, failed_gemini,
):
    result = asyncio.run(
        failover_service.generate_sop_with_failover(
            PROMPT,
            validator=validate,
        )
    )

    payload = get_payload(mock_transport)

    assert payload["format"] == SCHEMA
    assert payload["options"]["num_predict"] == 256

    failed_gemini.assert_awaited_once_with(
        PROMPT,
        response_json_schema=SCHEMA,
    )

    assert result.engine == "ollama"
    assert result.source == "rag"
    assert result.fallback is False
    assert validate(result.answer) is not None


@pytest.mark.parametrize(
    "raw",
    [
        make_answer("Tekan Buka toko."),
        make_answer("FABRICATED"),
        make_answer(chunk_id="UNKNOWN"),
        '{"status":"answered"',
        '{"status":"answered","answer":"test","evidence":[]}',
    ],
    ids=[
        "markdown_removed",
        "fabricated_quote",
        "unknown_chunk",
        "invalid_json",
        "missing_evidence",
    ],
)
def test_invalid_ollama_grounding_uses_fallback(
    mock_transport, failed_gemini, raw,
):
    mock_transport["answer"] = raw

    result = asyncio.run(
        failover_service.generate_sop_with_failover(
            PROMPT,
            validator=validate,
        )
    )

    assert result.engine is None
    assert result.source == "fallback"
    assert result.fallback is True
    assert result.answer == failover_service.FALLBACK_RESPONSE

    assert get_payload(mock_transport)["format"] == SCHEMA


def test_ollama_unavailable_preserves_contract(
    mock_transport, failed_gemini,
):
    mock_transport["answer"] = json.dumps({
        "status": "unavailable",
        "answer": "",
        "evidence": [],
    })

    result = asyncio.run(
        failover_service.generate_sop_with_failover(
            PROMPT,
            validator=validate,
        )
    )

    assert result.engine == "ollama"
    assert result.source == "rag"
    assert result.fallback is False
    assert validate(result.answer) is None

    assert get_payload(mock_transport)["format"] == SCHEMA


def test_ordinary_failover_preserves_ollama_contract(
    mock_transport, failed_gemini,
):
    result = asyncio.run(
        failover_service.generate_with_failover(PROMPT)
    )

    payload = get_payload(mock_transport)

    assert result.engine == "ollama"
    assert result.fallback is False
    assert "format" not in payload
    assert payload["options"]["num_predict"] == 128

    failed_gemini.assert_awaited_once_with(PROMPT)


def test_structured_timeout_uses_static_fallback(
    monkeypatch, failed_gemini,
):
    monkeypatch.setattr(
        ollama_service, "OLLAMA_URL",
        "http://127.0.0.1:11434"
    )
    monkeypatch.setattr(
        ollama_service, "OLLAMA_MODEL",
        "test-model"
    )
    monkeypatch.setattr(
        ollama_service, "SLM_TIMEOUT_SECONDS", 0.05
    )

    calls = []
    cancelled = []

    async def handler(request):
        calls.append(request)

        try:
            await asyncio.sleep(10)
        except asyncio.CancelledError:
            cancelled.append(True)
            raise

    original_client = httpx.AsyncClient

    def factory(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        kwargs["trust_env"] = False

        return original_client(*args, **kwargs)

    monkeypatch.setattr(
        ollama_service.httpx, "AsyncClient", factory
    )

    result = asyncio.run(
        failover_service.generate_sop_with_failover(
            PROMPT,
            validator=validate,
        )
    )

    assert result.source == "fallback"
    assert result.fallback is True
    assert result.engine is None
    assert result.answer == failover_service.FALLBACK_RESPONSE
    assert len(calls) == 1
    assert cancelled == [True]


def test_provider_errors_do_not_leak_details(
    monkeypatch, caplog,
):
    secret = "SYNTHETIC-SECRET-NOT-REAL"

    gemini = AsyncMock(
        side_effect=RuntimeError(secret)
    )

    ollama = AsyncMock(
        side_effect=RuntimeError(secret)
    )

    monkeypatch.setattr(
        failover_service.gemini_service,
        "generate_response_async",
        gemini,
    )

    monkeypatch.setattr(
        failover_service.ollama_service,
        "generate_response_async",
        ollama,
    )

    result = asyncio.run(
        failover_service.generate_sop_with_failover(
            PROMPT,
            validator=validate,
        )
    )

    assert result.source == "fallback"
    assert secret not in caplog.text
    assert secret not in result.answer

    gemini.assert_awaited_once_with(
        PROMPT,
        response_json_schema=SCHEMA,
    )

    ollama.assert_awaited_once_with(
        PROMPT,
        response_json_schema=SCHEMA,
    )
