import json

import pytest

from app.services.sop_document_service import (
    SopChunk,
)

from app.services.sop_grounding_service import (
    DRAFT_NOTICE,
    CONFIRMATION_NOTICE,
    GroundedAnswer,
    InvalidGroundedAnswer,
    build_sop_prompt,
    parse_grounded_answer,
)


@pytest.fixture
def chunks():
    return [
        SopChunk(
            chunk_id="SOP-001",
            title="Prosedur pengujian transaksi",
            text=(
                "## Prosedur pengujian transaksi\n"
                "Kasir memilih menu dan jumlah pesanan."
            ),
            source="synthetic-test.md",
            section_index=1,
            requires_partner_confirmation=False,
        ),
        SopChunk(
            chunk_id="SOP-002",
            title="Prosedur pengujian koreksi",
            text=(
                "## Prosedur pengujian koreksi\n"
                "Koreksi dilakukan oleh owner."
            ),
            source="synthetic-test.md",
            section_index=2,
            requires_partner_confirmation=True,
        ),
    ]


def answered_payload(
    chunk_id="SOP-001",
    quote="Kasir memilih menu dan jumlah pesanan.",
):
    return {
        "status": "answered",
        "answer": quote,
        "evidence": [
            {
                "chunk_id": chunk_id,
                "quote": quote,
            },
        ],
    }


def test_prompt_contains_question_and_context(
    chunks,
):
    question = "Bagaimana prosedur transaksi?"

    prompt = build_sop_prompt(
        question,
        chunks,
    )

    assert question in prompt
    assert "SOP-001" in prompt
    assert "SOP-002" in prompt
    assert "Kasir memilih menu" in prompt
    assert "unavailable" in prompt

    assert (
        "Jangan menggunakan pengetahuan eksternal"
        in prompt
    )


def test_valid_grounded_answer(chunks):
    raw = json.dumps(
        answered_payload()
    )

    result = parse_grounded_answer(
        raw,
        chunks,
    )

    assert isinstance(
        result,
        GroundedAnswer,
    )

    assert result.answer == (
        "Kasir memilih menu dan jumlah pesanan."
    )

    assert result.evidence[0].chunk_id == (
        "SOP-001"
    )

    assert not (
        result.requires_partner_confirmation
    )

    assert DRAFT_NOTICE in (
        result.render_answer()
    )

    assert CONFIRMATION_NOTICE not in (
        result.render_answer()
    )


def test_pending_confirmation_notice(chunks):
    raw = json.dumps(
        answered_payload(
            chunk_id="SOP-002",
            quote="Koreksi dilakukan oleh owner.",
        )
    )

    result = parse_grounded_answer(
        raw,
        chunks,
    )

    assert result.requires_partner_confirmation

    rendered = result.render_answer()

    assert DRAFT_NOTICE in rendered
    assert CONFIRMATION_NOTICE in rendered


def test_unavailable_response(chunks):
    raw = json.dumps({
        "status": "unavailable",
        "answer": "",
        "evidence": [],
    })

    result = parse_grounded_answer(
        raw,
        chunks,
    )

    assert result is None


@pytest.mark.parametrize(
    "raw",
    [
        "not JSON",
        "```json\n{}\n```",
        "[]",
        (
            '{"status":"answered",'
            '"status":"unavailable",'
            '"answer":"","evidence":[]}'
        ),
        json.dumps({
            "status": "unknown",
            "answer": "",
            "evidence": [],
        }),
        json.dumps({
            **answered_payload(),
            "extra": "unexpected",
        }),
        json.dumps({
            **answered_payload(),
            "answer": "   ",
        }),
        json.dumps({
            **answered_payload(),
            "evidence": [],
        }),
        json.dumps(
            answered_payload(
                chunk_id="SOP-999",
            )
        ),
        json.dumps(
            answered_payload(
                quote="Kutipan tidak ada dalam SOP.",
            )
        ),
        json.dumps({
            "status": "unavailable",
            "answer": "Jawaban tidak konsisten.",
            "evidence": [],
        }),
        json.dumps({
            "status": "unavailable",
            "answer": "",
            "evidence": [
                {
                    "chunk_id": "SOP-001",
                    "quote": "Kasir memilih menu",
                },
            ],
        }),
    ],
)
def test_invalid_generated_output(
    chunks,
    raw,
):
    with pytest.raises(
        InvalidGroundedAnswer
    ):
        parse_grounded_answer(
            raw,
            chunks,
        )


@pytest.mark.parametrize(
    "question",
    [
        None,
        "   ",
        "a" * 2001,
    ],
)
def test_invalid_question(
    chunks,
    question,
):
    with pytest.raises(ValueError):
        build_sop_prompt(
            question,
            chunks,
        )


def test_empty_context():
    with pytest.raises(
        ValueError,
        match="SOP context must not be empty",
    ):
        build_sop_prompt(
            "Pertanyaan pengujian",
            [],
        )


def test_duplicate_context(chunks):
    with pytest.raises(
        ValueError,
        match="Duplicate SOP context ID",
    ):
        build_sop_prompt(
            "Pertanyaan pengujian",
            chunks + [chunks[0]],
        )