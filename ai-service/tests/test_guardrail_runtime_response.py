"""Regression tests for the AI-09 OOS response contract."""

from app.services.static_response_service import (
    COMPLAINT_ANSWER,
    build_complaint_response,
    build_out_of_scope_response,
)


def test_oos_response_encourages_rephrasing():
    result = build_out_of_scope_response()

    assert result.answer.startswith("Maaf,")
    assert "di luar cakupan chatbot" in result.answer
    assert "Coba tanyakan kembali dengan kata lain" in result.answer

    for topic in (
        "stok",
        "omzet per tanggal",
        "SOP",
        "keluhan operasional",
    ):
        assert topic in result.answer


def test_oos_response_preserves_api_contract():
    result = build_out_of_scope_response()

    assert result.intent == "out_of_scope"
    assert result.source == "out_of_scope"
    assert result.confidence is None
    assert result.fallback is False


def test_complaint_response_remains_unchanged():
    result = build_complaint_response(0.95)

    assert result.intent == "keluhan"
    assert result.source == "keluhan"
    assert result.confidence == 0.95
    assert result.answer == COMPLAINT_ANSWER
    assert result.fallback is False
