"""Tests for deterministic AI-06 complaint and OOS response builders."""

import pytest
from pydantic import ValidationError

from app.schemas.chat import ChatResponse
from app.services.static_response_service import (
    build_complaint_response,
    build_out_of_scope_response,
)


@pytest.mark.parametrize(
    "builder, intent, expected_answer",
    [
        (
            build_complaint_response,
            "keluhan",
            "Terima kasih, keluhan Anda telah diterima dan akan dicatat "
            "dalam riwayat chatbot untuk ditinjau.",
        ),
        (
            build_out_of_scope_response,
            "out_of_scope",
            "Maaf, pertanyaan tersebut berada di luar cakupan chatbot. "
            "Coba tanyakan kembali dengan kata lain, misalnya mengenai "
            "pengecekan stok, omzet per tanggal, informasi SOP toko, "
            "atau keluhan operasional.",
        ),
    ],
)
@pytest.mark.parametrize(
    "confidence, expected_confidence",
    [(0.0, 0.0), (0.39, 0.39), (0.38996, 0.39), (0.980123, 0.9801), (1.0, 1.0)],
)
def test_static_response_contract(
    builder, intent, expected_answer, confidence, expected_confidence
):
    response = (
        builder()
        if intent == "out_of_scope"
        else builder(confidence)
    )
    assert isinstance(response, ChatResponse)
    assert response.model_dump() == {
        "intent": intent,
        "confidence": (
            None if intent == "out_of_scope"
            else expected_confidence
        ),
        "answer": expected_answer,
        "source": intent,
        "fallback": False,
    }


@pytest.mark.parametrize(
    "confidence", [-0.1, 1.1, float("nan"), float("inf"), -float("inf"), True, "0.5", None]
)
def test_invalid_confidence_rejected(confidence):
    with pytest.raises(ValidationError):
        build_complaint_response(confidence)


def test_complaint_does_not_claim_persistence_completed():
    answer = build_complaint_response(0.75).answer
    assert "akan dicatat" in answer
    assert "telah dicatat" not in answer


def test_out_of_scope_describes_supported_topics():
    answer = build_out_of_scope_response().answer
    for topic in ("stok", "omzet per tanggal", "SOP toko", "keluhan operasional"):
        assert topic in answer


def test_c3_oos_builder_rejects_classifier_argument():
    with pytest.raises(TypeError):
        build_out_of_scope_response(0.95)
