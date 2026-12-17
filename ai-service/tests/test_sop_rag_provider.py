"""Tests for the AI-07 to AI-06 SOP provider adapter."""

import asyncio

from dataclasses import dataclass
from unittest.mock import Mock

import pytest

from app.services.sop_generation_adapter import (
    SopGenerationUnavailable,
)

from app.services.sop_grounding_service import (
    CONFIRMATION_NOTICE,
    DRAFT_NOTICE,
    GroundedAnswer,
    InvalidGroundedAnswer,
    SopEvidence,
)

from app.services.sop_rag_provider import (
    SopRagProvider,
)

from app.services.sop_rag_service import (
    SopRagService,
)


QUESTION = "Bagaimana prosedur transaksi?"

SOURCE_QUOTE = "Kasir memilih menu dan jumlah pesanan."

STATIC_FALLBACK = (
    "Mohon maaf, layanan AI sedang mengalami gangguan. "
    "Silakan coba kembali beberapa saat lagi."
)


@dataclass(frozen=True)
class FakeSopResult:
    answer: str
    source: str
    fallback: bool


def make_grounded(confirmation=False):

    return GroundedAnswer(
        answer=SOURCE_QUOTE,
        evidence=(
            SopEvidence(
                chunk_id="SOP-001",
                quote=SOURCE_QUOTE,
            ),
        ),
        requires_partner_confirmation=confirmation,
    )


@pytest.fixture
def provider_fixture():

    rag = Mock(spec=SopRagService)

    provider = SopRagProvider(
        rag_service=rag,
        result_factory=FakeSopResult,
    )

    return provider, rag


@pytest.mark.parametrize(
    "confirmation",
    [False, True],
)
def test_grounded_result_mapping(
    provider_fixture,
    confirmation,
):

    provider, rag = provider_fixture

    rag.answer.return_value = make_grounded(
        confirmation
    )

    result = asyncio.run(
        provider.answer(QUESTION)
    )

    assert isinstance(
        result,
        FakeSopResult,
    )

    assert result.source == "rag"
    assert result.fallback is False
    assert SOURCE_QUOTE in result.answer
    assert DRAFT_NOTICE in result.answer

    assert (
        CONFIRMATION_NOTICE in result.answer
    ) == confirmation

    rag.answer.assert_awaited_once_with(
        QUESTION
    )


def test_unavailable_preserved(
    provider_fixture,
):

    provider, rag = provider_fixture

    rag.answer.return_value = None

    result = asyncio.run(
        provider.answer(QUESTION)
    )

    assert result is None

    rag.answer.assert_awaited_once_with(
        QUESTION
    )


def test_generation_failure_maps_to_fallback(
    provider_fixture,
):

    provider, rag = provider_fixture

    rag.answer.side_effect = (
        SopGenerationUnavailable(
            STATIC_FALLBACK
        )
    )

    result = asyncio.run(
        provider.answer(QUESTION)
    )

    assert isinstance(
        result,
        FakeSopResult,
    )

    assert result.answer == STATIC_FALLBACK
    assert result.source == "fallback"
    assert result.fallback is True

    assert DRAFT_NOTICE not in result.answer

    rag.answer.assert_awaited_once_with(
        QUESTION
    )


@pytest.mark.parametrize(
    "error",
    [
        TimeoutError,
        asyncio.CancelledError,
        RuntimeError,
        InvalidGroundedAnswer,
    ],
)
def test_unexpected_errors_propagate(
    provider_fixture,
    error,
):

    provider, rag = provider_fixture

    rag.answer.side_effect = error(
        "Simulated error"
    )

    with pytest.raises(error):

        asyncio.run(
            provider.answer(QUESTION)
        )

    rag.answer.assert_awaited_once_with(
        QUESTION
    )
