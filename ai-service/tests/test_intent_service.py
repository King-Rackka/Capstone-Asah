"""Tests for the locked E13 intent classification service (AI-05)."""

import math
from unittest.mock import patch

import pytest

from app.services.intent_service import (
    IntentService,
    MODEL_PATH,
    SUPPORTED_INTENTS,
    preprocess_text,
)


@pytest.fixture(scope="module")
def intent_service():
    """Load the verified model once for this test module."""
    return IntentService()


def test_model_artifact_exists():
    assert MODEL_PATH.is_file()


def test_model_loading(intent_service):
    assert isinstance(intent_service, IntentService)


def test_supported_intents():
    assert SUPPORTED_INTENTS == {
        "cek_stok_potongan",
        "cek_omzet",
        "tanya_sop",
        "keluhan",
    }


@pytest.mark.parametrize(
    "raw_text, expected",
    [
        ("Berapa omzet hari ini?", "berapa omzet hari ini?"),
        ("BERAPA OMZET HARI INI?", "berapa omzet hari ini?"),
        (
            "   Berapa   omzet   hari ini?   ",
            "berapa omzet hari ini?",
        ),
        (
            "Berapa\tomzet\nhari ini?",
            "berapa omzet hari ini?",
        ),
        ("", ""),
        ("   \t\n   ", ""),
    ],
)
def test_preprocess_text(raw_text, expected):
    assert preprocess_text(raw_text) == expected


@pytest.mark.parametrize(
    "text, expected_intent, expected_confidence",
    [
        (
            "Berapa jumlah dada atas yang tersedia di freezer?",
            "cek_stok_potongan",
            0.9012,
        ),
        (
            "Berapa omzet toko hari ini?",
            "cek_omzet",
            0.9669,
        ),
        (
            "Bagaimana cara melakukan penutupan kasir?",
            "tanya_sop",
            0.9456,
        ),
        (
            "Kemasan pesanan pelanggan rusak",
            "keluhan",
            0.8301,
        ),
    ],
)
def test_predict_four_intents(
    intent_service,
    text,
    expected_intent,
    expected_confidence,
):
    intent, confidence = intent_service.predict(text)

    assert intent == expected_intent
    assert isinstance(confidence, float)
    assert math.isfinite(confidence)
    assert 0.0 <= confidence <= 1.0
    assert round(confidence, 4) == expected_confidence


def test_prediction_preprocessing_consistency(intent_service):
    texts = [
        "Berapa omzet hari ini?",
        "BERAPA OMZET HARI INI?",
        "   Berapa   omzet   hari ini?   ",
        "Berapa\tomzet\nhari ini?",
    ]

    expected_intent, expected_confidence = (
        intent_service.predict(texts[0])
    )

    for text in texts[1:]:
        intent, confidence = intent_service.predict(text)

        assert intent == expected_intent
        assert confidence == pytest.approx(
            expected_confidence,
            abs=1e-12,
        )


@pytest.mark.parametrize(
    "text",
    ["", "   ", "\t\n"],
)
def test_predict_rejects_empty_text(intent_service, text):
    with pytest.raises(ValueError, match="Text must not be empty"):
        intent_service.predict(text)


def test_missing_model_file(tmp_path):
    missing_path = tmp_path / "missing_model.joblib"

    with pytest.raises(
        FileNotFoundError,
        match="model was not found",
    ):
        IntentService(model_path=missing_path)


def test_invalid_model_checksum(tmp_path):
    invalid_path = tmp_path / "invalid_model.joblib"
    invalid_path.write_bytes(b"invalid model artifact")

    with patch(
        "app.services.intent_service.joblib.load"
    ) as mock_load:

        with pytest.raises(
            RuntimeError,
            match="checksum mismatch",
        ):
            IntentService(model_path=invalid_path)

        mock_load.assert_not_called()
