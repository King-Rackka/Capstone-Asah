
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.services.classification_service import (
    ClassificationService,
)

from app.services.intent_service import IntentService


@pytest.fixture
def classifier():

    service = Mock()

    service.predict.return_value = (
        "cek_stok_potongan",
        0.92345678,
    )

    return service


@pytest.fixture
def guardrail():

    service = Mock()

    service.evaluate.return_value = SimpleNamespace(
        accepted=True,
        reason="accepted",
    )

    return service


@pytest.fixture
def classification_service(
    classifier,
    guardrail,
):

    return ClassificationService(
        intent_service=classifier,
        guardrail_service=guardrail,
    )


@pytest.mark.parametrize(
    "intent",
    [
        "cek_stok_potongan",
        "cek_omzet",
        "tanya_sop",
        "keluhan",
    ],
)
def test_accepted_intent_routing(
    intent,
    classifier,
    guardrail,
    classification_service,
):

    classifier.predict.return_value = (
        intent,
        0.92345678,
    )

    result = classification_service.classify(
        text="Pertanyaan operasional toko",
        product_names=["Paha Atas"],
    )

    assert result.predicted_intent == intent
    assert result.routing_intent == intent
    assert result.confidence == 0.92345678
    assert result.accepted is True
    assert result.reason == "accepted"

    classifier.predict.assert_called_once_with(
        "Pertanyaan operasional toko"
    )

    guardrail.evaluate.assert_called_once_with(
        text="Pertanyaan operasional toko",
        predicted_intent=intent,
        confidence=0.92345678,
        product_names=["Paha Atas"],
    )


def test_out_of_scope_routing(
    classifier,
    guardrail,
    classification_service,
):

    classifier.predict.return_value = (
        "keluhan",
        0.91,
    )

    guardrail.evaluate.return_value = SimpleNamespace(
        accepted=False,
        reason="no_operational_evidence",
    )

    result = classification_service.classify(
        text="Bagaimana cara bermain gitar?",
        product_names=["Paha Atas"],
    )

    assert result.predicted_intent == "keluhan"
    assert result.routing_intent == "out_of_scope"
    assert result.confidence == 0.91
    assert result.accepted is False

    assert result.reason == (
        "no_operational_evidence"
    )


def test_product_context_unavailable(
    guardrail,
    classification_service,
):

    guardrail.evaluate.return_value = SimpleNamespace(
        accepted=None,
        reason="product_context_unavailable",
    )

    result = classification_service.classify(
        text="Produk ini masih ada?",
        product_names=None,
    )

    assert result.accepted is None
    assert result.routing_intent is None

    assert result.reason == (
        "product_context_unavailable"
    )

    assert (
        guardrail.evaluate.call_args.kwargs[
            "product_names"
        ]
        is None
    )


def test_empty_catalog_is_preserved(
    guardrail,
    classification_service,
):

    classification_service.classify(
        text="Berapa omzet hari ini?",
        product_names=[],
    )

    assert (
        guardrail.evaluate.call_args.kwargs[
            "product_names"
        ]
        == []
    )


def test_text_is_trimmed(
    classifier,
    guardrail,
    classification_service,
):

    classification_service.classify(
        text="   Berapa stok ayam?   ",
        product_names=[],
    )

    classifier.predict.assert_called_once_with(
        "Berapa stok ayam?"
    )

    assert (
        guardrail.evaluate.call_args.kwargs["text"]
        == "Berapa stok ayam?"
    )


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        None,
        123,
        "a" * 2001,
    ],
)
def test_invalid_text(
    text,
    classifier,
    guardrail,
    classification_service,
):

    with pytest.raises(ValueError):

        classification_service.classify(
            text=text,
            product_names=[],
        )

    classifier.predict.assert_not_called()
    guardrail.evaluate.assert_not_called()


@pytest.mark.parametrize(
    "intent",
    [
        "out_of_scope",
        "unknown_intent",
        None,
    ],
)
def test_invalid_classifier_intent(
    intent,
    classifier,
    guardrail,
    classification_service,
):

    classifier.predict.return_value = (
        intent,
        0.90,
    )

    with pytest.raises(
        RuntimeError,
        match="unsupported intent",
    ):

        classification_service.classify(
            text="Pertanyaan toko",
            product_names=[],
        )

    guardrail.evaluate.assert_not_called()


@pytest.mark.parametrize(
    "confidence",
    [
        -0.01,
        1.01,
        float("nan"),
        float("inf"),
        float("-inf"),
        True,
        "0.90",
        None,
    ],
)
def test_invalid_classifier_confidence(
    confidence,
    classifier,
    guardrail,
    classification_service,
):

    classifier.predict.return_value = (
        "cek_omzet",
        confidence,
    )

    with pytest.raises(RuntimeError):

        classification_service.classify(
            text="Berapa omzet hari ini?",
            product_names=[],
        )

    guardrail.evaluate.assert_not_called()


@pytest.mark.parametrize(
    "confidence",
    [
        0.0,
        0.39,
        0.8,
        1.0,
    ],
)
def test_valid_confidence_forwarded_without_threshold(
    confidence,
    classifier,
    guardrail,
    classification_service,
):

    classifier.predict.return_value = (
        "cek_omzet",
        confidence,
    )

    result = classification_service.classify(
        text="Berapa omzet hari ini?",
        product_names=[],
    )

    assert result.confidence == confidence

    assert (
        guardrail.evaluate.call_args.kwargs[
            "confidence"
        ]
        == confidence
    )


@pytest.mark.parametrize(
    "decision",
    [
        "accepted",
        1,
        0,
    ],
)
def test_invalid_guardrail_decision(
    decision,
    guardrail,
    classification_service,
):

    guardrail.evaluate.return_value = SimpleNamespace(
        accepted=decision,
        reason="invalid_decision",
    )

    with pytest.raises(
        RuntimeError,
        match="invalid decision",
    ):

        classification_service.classify(
            text="Pertanyaan toko",
            product_names=[],
        )


@pytest.mark.parametrize(
    "reason",
    [
        "",
        "   ",
        None,
    ],
)
def test_invalid_guardrail_reason(
    reason,
    guardrail,
    classification_service,
):

    guardrail.evaluate.return_value = SimpleNamespace(
        accepted=True,
        reason=reason,
    )

    with pytest.raises(
        RuntimeError,
        match="invalid reason",
    ):

        classification_service.classify(
            text="Pertanyaan toko",
            product_names=[],
        )


def test_classifier_failure_is_propagated(
    classifier,
    guardrail,
    classification_service,
):

    classifier.predict.side_effect = RuntimeError(
        "Simulated classifier failure"
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated classifier failure",
    ):

        classification_service.classify(
            text="Pertanyaan toko",
            product_names=[],
        )

    guardrail.evaluate.assert_not_called()


def test_guardrail_failure_is_propagated(
    guardrail,
    classification_service,
):

    guardrail.evaluate.side_effect = RuntimeError(
        "Simulated guardrail failure"
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated guardrail failure",
    ):

        classification_service.classify(
            text="Pertanyaan toko",
            product_names=[],
        )


@pytest.fixture(scope="module")
def real_intent_service():

    return IntentService()


@pytest.mark.parametrize(
    "text",
    [
        "Berapa omzet toko hari ini?",
        "Berapa stok potongan ayam sekarang?",
        "Bagaimana SOP membersihkan dapur?",
        "Stok ayam di freezer tidak sesuai catatan",
    ],
)
def test_real_e13_classification_integration(
    text,
    real_intent_service,
    guardrail,
):

    expected_intent, expected_confidence = (
        real_intent_service.predict(text)
    )

    service = ClassificationService(
        intent_service=real_intent_service,
        guardrail_service=guardrail,
    )

    result = service.classify(
        text=text,
        product_names=["Paha Atas", "Dada Atas"],
    )

    assert result.predicted_intent == expected_intent

    assert result.routing_intent == expected_intent

    assert result.confidence == pytest.approx(
        expected_confidence,
        abs=1e-12,
    )

    assert result.accepted is True

    guardrail.evaluate.assert_called_once_with(
        text=text,
        predicted_intent=expected_intent,
        confidence=result.confidence,
        product_names=["Paha Atas", "Dada Atas"],
    )
