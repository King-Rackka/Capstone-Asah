import asyncio
import json
import threading

from unittest.mock import (
    AsyncMock,
    Mock,
)

import pytest

from app.services.sop_document_service import (
    SopChunk,
)

from app.services.sop_grounding_service import (
    DRAFT_NOTICE,
    CONFIRMATION_NOTICE,
    GroundedAnswer,
    InvalidGroundedAnswer,
)

from app.services.sop_rag_service import (
    SopRagService,
)


QUESTION = (
    "Bagaimana prosedur transaksi?"
)

SOURCE_QUOTE = (
    "Kasir memilih menu dan jumlah pesanan."
)


def make_answer(
    chunk_id="SOP-001",
    quote=SOURCE_QUOTE,
):
    return json.dumps({
        "status": "answered",
        "answer": quote,
        "evidence": [
            {
                "chunk_id": chunk_id,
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


@pytest.fixture
def rag_fixture():

    chunks = [
        SopChunk(
            chunk_id="SOP-001",
            title="Prosedur transaksi",
            text=SOURCE_QUOTE,
            source="synthetic-test.md",
            section_index=1,
            requires_partner_confirmation=False,
        ),
        SopChunk(
            chunk_id="SOP-002",
            title="Prosedur koreksi stok",
            text="Koreksi dilakukan oleh owner.",
            source="synthetic-test.md",
            section_index=2,
            requires_partner_confirmation=True,
        ),
    ]

    retrieval = Mock()

    retrieval.retrieve.return_value = chunks

    generate = AsyncMock(
        return_value=make_answer()
    )

    service = SopRagService(
        retrieval=retrieval,
        generate=generate,
    )

    return (
        service,
        retrieval,
        generate,
        chunks,
    )


def test_successful_grounded_answer(
    rag_fixture,
):
    service, retrieval, generate, _ = (
        rag_fixture
    )

    result = asyncio.run(
        service.answer(QUESTION)
    )

    assert isinstance(
        result,
        GroundedAnswer,
    )

    assert result.answer == SOURCE_QUOTE

    assert DRAFT_NOTICE in (
        result.render_answer()
    )

    retrieval.retrieve.assert_called_once_with(
        QUESTION,
        top_k=3,
    )

    generate.assert_awaited_once()

    prompt, validator = (
        generate.await_args.args
    )

    assert QUESTION in prompt
    assert "SOP-001" in prompt
    assert SOURCE_QUOTE in prompt
    assert callable(validator)


def test_unavailable_response(
    rag_fixture,
):
    service, _, generate, _ = (
        rag_fixture
    )

    generate.return_value = (
        make_unavailable()
    )

    result = asyncio.run(
        service.answer(QUESTION)
    )

    assert result is None

    generate.assert_awaited_once()


def test_empty_context_blocks_generation(
    rag_fixture,
):
    service, retrieval, generate, _ = (
        rag_fixture
    )

    retrieval.retrieve.return_value = []

    with pytest.raises(
        RuntimeError,
        match="SOP retrieval returned no context",
    ):
        asyncio.run(
            service.answer(QUESTION)
        )

    generate.assert_not_awaited()


@pytest.mark.parametrize(
    "question",
    [
        None,
        "",
        "   ",
        "a" * 2001,
    ],
)
def test_invalid_input_blocks_pipeline(
    rag_fixture,
    question,
):
    service, retrieval, generate, _ = (
        rag_fixture
    )

    with pytest.raises(ValueError):
        asyncio.run(
            service.answer(question)
        )

    retrieval.retrieve.assert_not_called()

    generate.assert_not_awaited()


def test_retrieval_failure_propagates(
    rag_fixture,
):
    service, retrieval, generate, _ = (
        rag_fixture
    )

    retrieval.retrieve.side_effect = (
        RuntimeError("Retrieval failed")
    )

    with pytest.raises(
        RuntimeError,
        match="Retrieval failed",
    ):
        asyncio.run(
            service.answer(QUESTION)
        )

    generate.assert_not_awaited()


def test_generation_failure_propagates(
    rag_fixture,
):
    service, _, generate, _ = (
        rag_fixture
    )

    generate.side_effect = (
        RuntimeError("Generation failed")
    )

    with pytest.raises(
        RuntimeError,
        match="Generation failed",
    ):
        asyncio.run(
            service.answer(QUESTION)
        )


def test_fabricated_evidence_rejected(
    rag_fixture,
):
    service, _, generate, _ = (
        rag_fixture
    )

    generate.return_value = make_answer(
        quote="Informasi palsu."
    )

    with pytest.raises(
        InvalidGroundedAnswer
    ):
        asyncio.run(
            service.answer(QUESTION)
        )


def test_confirmation_notice_preserved(
    rag_fixture,
):
    service, _, generate, _ = (
        rag_fixture
    )

    generate.return_value = make_answer(
        chunk_id="SOP-002",
        quote="Koreksi dilakukan oleh owner.",
    )

    result = asyncio.run(
        service.answer(
            "Siapa yang melakukan koreksi stok?"
        )
    )

    assert result.requires_partner_confirmation

    assert DRAFT_NOTICE in (
        result.render_answer()
    )

    assert CONFIRMATION_NOTICE in (
        result.render_answer()
    )


def test_retrieval_runs_outside_event_loop(
    rag_fixture,
):
    service, retrieval, _, chunks = (
        rag_fixture
    )

    threads = {}

    def retrieve(
        question,
        top_k,
    ):
        threads["retrieval"] = (
            threading.get_ident()
        )

        return chunks

    retrieval.retrieve.side_effect = retrieve

    async def run():
        threads["event_loop"] = (
            threading.get_ident()
        )

        return await service.answer(
            QUESTION
        )

    result = asyncio.run(run())

    assert result is not None

    assert (
        threads["retrieval"]
        != threads["event_loop"]
    )


def test_generation_can_validate_candidates(
    rag_fixture,
):
    service, _, generate, _ = (
        rag_fixture
    )

    async def simulated_generation(
        prompt,
        validator,
    ):
        # Invalid first candidate.
        with pytest.raises(
            InvalidGroundedAnswer
        ):
            validator(
                make_answer(
                    quote="Kutipan palsu."
                )
            )

        # Valid second candidate.
        raw = make_answer()

        validated = validator(raw)

        assert isinstance(
            validated,
            GroundedAnswer,
        )

        return raw

    generate.side_effect = (
        simulated_generation
    )

    result = asyncio.run(
        service.answer(QUESTION)
    )

    assert result.answer == SOURCE_QUOTE