"""Structured Gemini output integration for grounded SOP RAG."""

import asyncio
import json
from unittest.mock import AsyncMock, Mock

import pytest

from app.services import failover_service
from app.services.sop_document_service import SopChunk
from app.services.sop_generation_adapter import (
    SopGenerationAdapter,
    SopGenerationUnavailable,
)
from app.services.sop_grounding_service import (
    GroundedAnswer,
    parse_grounded_answer,
)
from app.services.sop_rag_service import SopRagService


PROMPT = "Test SOP prompt"
QUESTION = "Bagaimana prosedur membuka toko?"
QUOTE = "Tekan **Buka toko**."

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


def make_answer(quote=QUOTE):
    return json.dumps({
        "status": "answered",
        "answer": "Tekan Buka toko.",
        "evidence": [
            {
                "chunk_id": "SOP-002",
                "quote": quote,
            }
        ],
    })


def validate(raw):
    return parse_grounded_answer(raw, CHUNKS)


def mock_providers(monkeypatch, primary, secondary):
    gemini = AsyncMock()
    ollama = AsyncMock()

    if isinstance(primary, Exception):
        gemini.side_effect = primary
    else:
        gemini.return_value = primary

    if isinstance(secondary, Exception):
        ollama.side_effect = secondary
    else:
        ollama.return_value = secondary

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

    return gemini, ollama


def make_service():
    retrieval = Mock()
    retrieval.retrieve.return_value = CHUNKS

    return SopRagService(
        retrieval=retrieval,
        generate=SopGenerationAdapter(
            failover_service.generate_sop_with_failover
        ),
    )


def test_sop_pipeline_forwards_schema(monkeypatch):
    gemini, ollama = mock_providers(
        monkeypatch, make_answer(), make_answer()
    )

    result = asyncio.run(
        make_service().answer(QUESTION)
    )

    assert isinstance(result, GroundedAnswer)

    gemini.assert_awaited_once()

    kwargs = gemini.await_args.kwargs

    assert kwargs["response_json_schema"] == (
        failover_service.SOP_RESPONSE_JSON_SCHEMA
    )

    schema = kwargs["response_json_schema"]

    assert schema["additionalProperties"] is False

    evidence = schema["properties"]["evidence"]["items"]

    assert evidence["additionalProperties"] is False
    assert set(evidence["required"]) == {"chunk_id", "quote"}
    assert set(evidence["properties"]) == {"chunk_id", "quote"}

    ollama.assert_not_awaited()


def test_plain_failover_does_not_enable_schema(monkeypatch):
    gemini, ollama = mock_providers(
        monkeypatch, "Plain response", "Backup"
    )

    result = asyncio.run(
        failover_service.generate_with_failover(PROMPT)
    )

    assert result.engine == "gemini"

    gemini.assert_awaited_once_with(PROMPT)
    ollama.assert_not_awaited()


def test_invalid_structure_still_rejected(monkeypatch):
    invalid = json.dumps({
        "status": "answered",
        "answer": "Tekan Buka toko.",
        "evidence": [
            {
                "chunk_id": "SOP-002",
                "text": QUOTE,
            }
        ],
    })

    gemini, ollama = mock_providers(
        monkeypatch, invalid, make_answer()
    )

    result = asyncio.run(
        failover_service.generate_sop_with_failover(
            PROMPT,
            validator=validate,
        )
    )

    assert result.engine == "ollama"
    assert result.fallback is False

    gemini.assert_awaited_once()
    ollama.assert_awaited_once_with(
        PROMPT,
        response_json_schema=failover_service.SOP_RESPONSE_JSON_SCHEMA,
    )


def test_markdown_mismatch_still_rejected(monkeypatch):
    gemini, ollama = mock_providers(
        monkeypatch,
        make_answer("Tekan Buka toko."),
        make_answer(),
    )

    result = asyncio.run(
        failover_service.generate_sop_with_failover(
            PROMPT,
            validator=validate,
        )
    )

    assert result.engine == "ollama"

    gemini.assert_awaited_once()
    ollama.assert_awaited_once_with(
        PROMPT,
        response_json_schema=failover_service.SOP_RESPONSE_JSON_SCHEMA,
    )


def test_provider_failure_preserves_ollama_contract(monkeypatch):
    gemini, ollama = mock_providers(
        monkeypatch,
        TimeoutError("Simulated timeout"),
        make_answer(),
    )

    result = asyncio.run(
        failover_service.generate_sop_with_failover(
            PROMPT,
            validator=validate,
        )
    )

    assert result.engine == "ollama"

    gemini.assert_awaited_once()
    ollama.assert_awaited_once_with(
        PROMPT,
        response_json_schema=failover_service.SOP_RESPONSE_JSON_SCHEMA,
    )


def test_both_invalid_preserve_static_fallback(monkeypatch):
    gemini, ollama = mock_providers(
        monkeypatch,
        make_answer("FABRICATED"),
        "not JSON",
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

    gemini.assert_awaited_once()
    ollama.assert_awaited_once_with(
        PROMPT,
        response_json_schema=failover_service.SOP_RESPONSE_JSON_SCHEMA,
    )


def test_pipeline_propagates_generation_unavailable(monkeypatch):
    mock_providers(
        monkeypatch,
        TimeoutError("Simulated primary failure"),
        RuntimeError("Simulated backup failure"),
    )

    with pytest.raises(SopGenerationUnavailable):
        asyncio.run(
            make_service().answer(QUESTION)
        )


def test_valid_unavailable_does_not_trigger_backup(monkeypatch):
    raw = json.dumps({
        "status": "unavailable",
        "answer": "",
        "evidence": [],
    })

    gemini, ollama = mock_providers(
        monkeypatch, raw, make_answer()
    )

    result = asyncio.run(
        make_service().answer(QUESTION)
    )

    assert result is None

    gemini.assert_awaited_once()
    ollama.assert_not_awaited()


def test_sop_requires_callable_validator(monkeypatch):
    gemini, ollama = mock_providers(
        monkeypatch, make_answer(), make_answer()
    )

    with pytest.raises(TypeError):
        asyncio.run(
            failover_service.generate_sop_with_failover(
                PROMPT,
                validator=None,
            )
        )

    gemini.assert_not_awaited()
    ollama.assert_not_awaited()


def test_runtime_uses_sop_specific_failover():
    from app import main

    assert main.generate_sop_with_failover is (
        failover_service.generate_sop_with_failover
    )
