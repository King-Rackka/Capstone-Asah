"""Automated tests for chatbot request and response schemas."""

import pytest
from pydantic import ValidationError

from app.schemas.chat import ChatRequest, ChatResponse


def valid_response_data() -> dict:
    """Return a valid chatbot response fixture."""

    return {
        "intent": "cek_stok_potongan",
        "confidence": 0.9801,
        "answer": "Paha Atas di freezer tersisa 12 potong.",
        "source": "database",
        "fallback": False,
    }


# ============================================================
# CHAT REQUEST VALIDATION
# ============================================================


def test_valid_chat_request():

    request = ChatRequest(
        text="Paha atas di freezer sisa berapa?",
        user_role="owner",
    )

    assert request.text == (
        "Paha atas di freezer sisa berapa?"
    )

    assert request.user_role == "owner"


def test_chat_request_trims_whitespace():

    request = ChatRequest(
        text="  Berapa omzet hari ini?  ",
        user_role="owner",
    )

    assert request.text == "Berapa omzet hari ini?"


@pytest.mark.parametrize(
    "text",
    [
        "a",
        "a" * 2000,
        "  " + ("a" * 2000) + "  ",
    ],
)
def test_valid_chat_text_boundaries(text):

    request = ChatRequest(
        text=text,
        user_role="owner",
    )

    assert request.text == text.strip()

    assert 1 <= len(request.text) <= 2000


@pytest.mark.parametrize(
    "invalid_text",
    [
        "",
        "   ",
        "\n\t",
        None,
        123,
        True,
        [],
        {},
        "a" * 2001,
    ],
)
def test_invalid_chat_text(invalid_text):

    with pytest.raises(ValidationError):

        ChatRequest(
            text=invalid_text,
            user_role="owner",
        )


@pytest.mark.parametrize(
    "invalid_role",
    [
        "kasir",
        "staf_dapur",
        "admin",
        "customer",
        "OWNER",
        "",
        None,
        123,
    ],
)
def test_invalid_chat_user_role(invalid_role):

    with pytest.raises(ValidationError):

        ChatRequest(
            text="Berapa stok ayam?",
            user_role=invalid_role,
        )


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"text": "Berapa stok ayam?"},
        {"user_role": "owner"},
    ],
)
def test_missing_required_request_fields(payload):

    with pytest.raises(ValidationError):

        ChatRequest.model_validate(payload)


# ============================================================
# CHAT RESPONSE VALIDATION
# ============================================================


@pytest.mark.parametrize(
    "intent, source, fallback",
    [
        ("cek_stok_potongan", "database", False),
        ("cek_omzet", "database", False),
        ("tanya_sop", "rag", False),
        ("tanya_sop", "fallback", True),
        ("keluhan", "keluhan", False),
        ("out_of_scope", "out_of_scope", False),
    ],
)
def test_valid_chat_response_routes(
    intent,
    source,
    fallback,
):

    response = ChatResponse(
        intent=intent,
        confidence=None if intent == "out_of_scope" else 0.912345,
        answer="Jawaban simulasi.",
        source=source,
        fallback=fallback,
    )

    assert response.intent == intent

    assert response.source == source

    assert response.fallback is fallback

    expected = None if intent == "out_of_scope" else 0.9123
    assert response.confidence == expected


@pytest.mark.parametrize(
    "confidence, expected",
    [
        (0.0, 0.0),
        (0.39, 0.39),
        (0.980123456, 0.9801),
        (0.123456, 0.1235),
        (1.0, 1.0),
    ],
)
def test_valid_response_confidence(
    confidence,
    expected,
):

    payload = valid_response_data()

    payload["confidence"] = confidence

    response = ChatResponse.model_validate(payload)

    assert response.confidence == expected


@pytest.mark.parametrize(
    "invalid_confidence",
    [
        -0.01,
        1.01,
        float("nan"),
        float("inf"),
        float("-inf"),
        True,
        "0.98",
        None,
    ],
)
def test_invalid_response_confidence(
    invalid_confidence,
):

    payload = valid_response_data()

    payload["confidence"] = invalid_confidence

    with pytest.raises(ValidationError):

        ChatResponse.model_validate(payload)


@pytest.mark.parametrize(
    "invalid_intent",
    [
        "unknown",
        "cek_prediksi",
        "",
        None,
    ],
)
def test_invalid_response_intent(invalid_intent):

    payload = valid_response_data()

    payload["intent"] = invalid_intent

    with pytest.raises(ValidationError):

        ChatResponse.model_validate(payload)


@pytest.mark.parametrize(
    "invalid_source",
    [
        "gemini",
        "ollama",
        "unknown",
        "",
        None,
    ],
)
def test_invalid_response_source(invalid_source):

    payload = valid_response_data()

    payload["source"] = invalid_source

    with pytest.raises(ValidationError):

        ChatResponse.model_validate(payload)


@pytest.mark.parametrize(
    "invalid_answer",
    [
        "",
        "   ",
        "\n\t",
        None,
        123,
    ],
)
def test_invalid_response_answer(invalid_answer):

    payload = valid_response_data()

    payload["answer"] = invalid_answer

    with pytest.raises(ValidationError):

        ChatResponse.model_validate(payload)


def test_response_answer_trims_whitespace():

    payload = valid_response_data()

    payload["answer"] = "  Jawaban simulasi.  "

    response = ChatResponse.model_validate(payload)

    assert response.answer == "Jawaban simulasi."


@pytest.mark.parametrize(
    "invalid_fallback",
    [
        "true",
        "false",
        1,
        0,
        None,
    ],
)
def test_invalid_response_fallback(
    invalid_fallback,
):

    payload = valid_response_data()

    payload["fallback"] = invalid_fallback

    with pytest.raises(ValidationError):

        ChatResponse.model_validate(payload)


# ============================================================
# ROUTING CONSISTENCY
# ============================================================


@pytest.mark.parametrize(
    "intent, source, fallback",
    [
        ("cek_stok_potongan", "rag", False),
        ("cek_stok_potongan", "fallback", True),
        ("cek_stok_potongan", "database", True),
        ("cek_omzet", "rag", False),
        ("cek_omzet", "fallback", True),
        ("cek_omzet", "database", True),
        ("tanya_sop", "database", False),
        ("tanya_sop", "rag", True),
        ("tanya_sop", "fallback", False),
        ("keluhan", "database", False),
        ("keluhan", "keluhan", True),
        ("out_of_scope", "database", False),
        ("out_of_scope", "out_of_scope", True),
    ],
)
def test_inconsistent_routing_response(
    intent,
    source,
    fallback,
):

    with pytest.raises(ValidationError):

        ChatResponse(
            intent=intent,
            confidence=None if intent == "out_of_scope" else 0.90,
            answer="Jawaban simulasi.",
            source=source,
            fallback=fallback,
        )


# ============================================================
# REQUIRED RESPONSE FIELDS AND SERIALIZATION
# ============================================================


@pytest.mark.parametrize(
    "missing_field",
    [
        "intent",
        "confidence",
        "answer",
        "source",
        "fallback",
    ],
)
def test_missing_response_field(missing_field):

    payload = valid_response_data()

    payload.pop(missing_field)

    with pytest.raises(ValidationError):

        ChatResponse.model_validate(payload)


def test_chat_response_contract():

    payload = valid_response_data()

    response = ChatResponse.model_validate(payload)

    assert response.model_dump() == payload

    assert set(response.model_dump()) == {
        "intent",
        "confidence",
        "answer",
        "source",
        "fallback",
    }


def test_chat_request_contract():

    request = ChatRequest(
        text="Berapa omzet hari ini?",
        user_role="owner",
    )

    assert request.model_dump() == {
        "text": "Berapa omzet hari ini?",
        "user_role": "owner",
    }


# ============================================================
# AI-06 - C3 Confidence Contract
# ============================================================


@pytest.mark.parametrize(
    "confidence",
    [0.0, 0.39, 0.980123, 1.0],
)
def test_c3_oos_rejects_numeric_confidence(confidence):
    payload = valid_response_data()
    payload.update(
        intent="out_of_scope",
        source="out_of_scope",
        confidence=confidence,
    )

    with pytest.raises(ValidationError):
        ChatResponse.model_validate(payload)


@pytest.mark.parametrize(
    "intent,source,fallback",
    [
        ("cek_stok_potongan", "database", False),
        ("cek_omzet", "database", False),
        ("tanya_sop", "rag", False),
        ("tanya_sop", "fallback", True),
        ("keluhan", "keluhan", False),
    ],
)
def test_c3_valid_intents_reject_null(
    intent, source, fallback,
):
    payload = valid_response_data()
    payload.update(
        intent=intent,
        source=source,
        fallback=fallback,
        confidence=None,
    )

    with pytest.raises(ValidationError):
        ChatResponse.model_validate(payload)


def test_c3_oos_serializes_explicit_null():
    import json

    payload = valid_response_data()
    payload.update(
        intent="out_of_scope",
        source="out_of_scope",
        confidence=None,
    )

    response = ChatResponse.model_validate(payload)

    body = json.loads(response.model_dump_json())

    assert "confidence" in body
    assert body["confidence"] is None
    assert body == payload


def test_c3_oos_confidence_is_required():
    payload = valid_response_data()
    payload.update(
        intent="out_of_scope",
        source="out_of_scope",
    )

    payload.pop("confidence")

    with pytest.raises(ValidationError):
        ChatResponse.model_validate(payload)
