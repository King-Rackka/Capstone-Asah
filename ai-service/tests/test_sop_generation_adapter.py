"""Tests for the AI-07 validator-aware generation adapter."""

import asyncio
import json

from dataclasses import dataclass
from unittest.mock import AsyncMock, Mock

import pytest

from app.services.sop_document_service import SopChunk
from app.services.sop_generation_adapter import (
    SopGenerationAdapter,
    SopGenerationUnavailable,
)
from app.services.sop_grounding_service import (
    DRAFT_NOTICE,
    GroundedAnswer,
    InvalidGroundedAnswer,
    parse_grounded_answer,
)
from app.services.sop_rag_service import SopRagService


QUESTION = "Bagaimana prosedur transaksi?"

SOURCE_QUOTE = "Kasir memilih menu dan jumlah pesanan."

STATIC_FALLBACK = (
    "Mohon maaf, layanan AI sedang mengalami gangguan. "
    "Silakan coba kembali beberapa saat lagi."
)


@dataclass(frozen=True)
class FakeGenerationResult:
    answer: str
    source: str = "rag"
    fallback: bool = False
    engine: str | None = "gemini"


@pytest.fixture
def chunks():
    return [
        SopChunk(
            chunk_id="SOP-001",
            title="Prosedur transaksi",
            text=SOURCE_QUOTE,
            source="synthetic-test.md",
            section_index=1,
            requires_partner_confirmation=False,
        ),
    ]


def make_answer(quote=SOURCE_QUOTE):
    return json.dumps({
        "status": "answered",
        "answer": quote,
        "evidence": [
            {
                "chunk_id": "SOP-001",
                "quote": quote,
            }
        ],
    })


def make_unavailable():
    return json.dumps({
        "status": "unavailable",
        "answer": "",
        "evidence": [],
    })


@pytest.mark.parametrize(
    "engine",
    ["gemini", "ollama"],
)
def test_valid_generation_result(chunks, engine):

    raw = make_answer()

    failover = AsyncMock(
        return_value=FakeGenerationResult(
            answer=raw,
            engine=engine,
        )
    )

    validator = Mock(
        side_effect=lambda value: parse_grounded_answer(
            value,
            chunks,
        )
    )

    adapter = SopGenerationAdapter(failover)

    result = asyncio.run(
        adapter("Test prompt", validator)
    )

    assert result == raw

    failover.assert_awaited_once_with(
        "Test prompt",
        validator=validator,
    )

    validator.assert_called_once_with(raw)


def test_valid_unavailable_is_not_failure(chunks):

    failover = AsyncMock(
        return_value=FakeGenerationResult(
            answer=make_unavailable(),
        )
    )

    retrieval = Mock()
    retrieval.retrieve.return_value = chunks

    service = SopRagService(
        retrieval=retrieval,
        generate=SopGenerationAdapter(failover),
    )

    result = asyncio.run(
        service.answer(QUESTION)
    )

    assert result is None

    failover.assert_awaited_once()


def test_static_fallback_is_not_parsed_as_json():

    failover = AsyncMock(
        return_value=FakeGenerationResult(
            answer=STATIC_FALLBACK,
            source="fallback",
            fallback=True,
            engine=None,
        )
    )

    validator = Mock()

    adapter = SopGenerationAdapter(failover)

    with pytest.raises(SopGenerationUnavailable) as exc:

        asyncio.run(
            adapter("Test prompt", validator)
        )

    assert exc.value.answer == STATIC_FALLBACK

    validator.assert_not_called()

    failover.assert_awaited_once()


@pytest.mark.parametrize(
    "result",
    [
        FakeGenerationResult(
            answer="",
        ),
        FakeGenerationResult(
            answer="response",
            source="invalid",
        ),
        FakeGenerationResult(
            answer="response",
            source="rag",
            fallback=True,
        ),
        FakeGenerationResult(
            answer="response",
            engine=None,
        ),
        FakeGenerationResult(
            answer="response",
            source="fallback",
            fallback=True,
            engine="gemini",
        ),
        FakeGenerationResult(
            answer="response",
            fallback=1,
        ),
    ],
)
def test_invalid_failover_contract_rejected(result):

    failover = AsyncMock(
        return_value=result
    )

    validator = Mock()

    adapter = SopGenerationAdapter(failover)

    with pytest.raises(RuntimeError):

        asyncio.run(
            adapter("Test prompt", validator)
        )

    validator.assert_not_called()


@pytest.mark.parametrize(
    "raw",
    [
        "not JSON",
        make_answer("FABRICATED-EVIDENCE"),
    ],
)
def test_invalid_final_candidate_rejected(chunks, raw):

    failover = AsyncMock(
        return_value=FakeGenerationResult(
            answer=raw,
        )
    )

    adapter = SopGenerationAdapter(failover)

    def validator(value):
        return parse_grounded_answer(
            value,
            chunks,
        )

    with pytest.raises(InvalidGroundedAnswer):

        asyncio.run(
            adapter("Test prompt", validator)
        )


@pytest.mark.parametrize(
    "error",
    [
        TimeoutError,
        asyncio.CancelledError,
        RuntimeError,
    ],
)
def test_provider_errors_propagate(error):

    failover = AsyncMock(
        side_effect=error("Simulated failure")
    )

    validator = Mock()

    adapter = SopGenerationAdapter(failover)

    with pytest.raises(error):

        asyncio.run(
            adapter("Test prompt", validator)
        )

    validator.assert_not_called()


@pytest.mark.parametrize(
    "prompt",
    [None, "", "   "],
)
def test_invalid_prompt_blocks_provider(prompt):

    failover = AsyncMock()

    adapter = SopGenerationAdapter(failover)

    with pytest.raises(ValueError):

        asyncio.run(
            adapter(prompt, Mock())
        )

    failover.assert_not_awaited()


def test_rag_with_simulated_candidate_failover(chunks):

    attempts = []

    async def fake_failover(prompt, *, validator):

        attempts.append("gemini")

        # Synthetic primary candidate with invalid evidence.
        with pytest.raises(InvalidGroundedAnswer):

            validator(
                make_answer("FABRICATED-EVIDENCE")
            )

        attempts.append("ollama")

        raw = make_answer()

        validated = validator(raw)

        assert isinstance(
            validated,
            GroundedAnswer,
        )

        return FakeGenerationResult(
            answer=raw,
            engine="ollama",
        )

    retrieval = Mock()

    retrieval.retrieve.return_value = chunks

    service = SopRagService(
        retrieval=retrieval,
        generate=SopGenerationAdapter(fake_failover),
    )

    result = asyncio.run(
        service.answer(QUESTION)
    )

    assert isinstance(
        result,
        GroundedAnswer,
    )

    assert result.answer == SOURCE_QUOTE

    assert DRAFT_NOTICE in result.render_answer()

    assert attempts == [
        "gemini",
        "ollama",
    ]

    retrieval.retrieve.assert_called_once_with(
        QUESTION,
        top_k=3,
    )
