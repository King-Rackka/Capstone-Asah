
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from app.services.sentiment_service import SentimentService


@pytest.fixture
def model():
    model = Mock()
    model.classes_ = ["negatif", "positif"]
    model.predict.return_value = ["positif"]
    model.predict_proba.return_value = [[0.03, 0.97]]
    return model


@pytest.mark.parametrize(
    "text, label, probabilities, confidence",
    [
        (
            "Ayamnya enak",
            "positif",
            [0.03, 0.97],
            0.97,
        ),
        (
            "Pelayanan sangat lambat",
            "negatif",
            [0.92, 0.08],
            0.92,
        ),
    ],
)
def test_analyze_sentiment(
    model, text, label, probabilities, confidence
):
    model.predict.return_value = [label]
    model.predict_proba.return_value = [probabilities]

    service = SentimentService(model)
    result = service.analyze(text)

    assert result.label == label
    assert result.confidence == pytest.approx(confidence)


def test_reversed_class_order(model):
    model.classes_ = ["positif", "negatif"]
    model.predict.return_value = ["negatif"]
    model.predict_proba.return_value = [[0.15, 0.85]]

    service = SentimentService(model)
    result = service.analyze("Ayamnya dingin")

    assert result.label == "negatif"
    assert result.confidence == pytest.approx(0.85)


def test_confidence_matches_predicted_label(model):
    model.predict.return_value = ["positif"]
    model.predict_proba.return_value = [[0.60, 0.40]]

    service = SentimentService(model)
    result = service.analyze("Ulasan pelanggan")

    assert result.label == "positif"
    assert result.confidence == pytest.approx(0.40)


def test_analyze_trims_text(model):
    service = SentimentService(model)

    service.analyze("   Ayamnya enak   ")

    model.predict.assert_called_once_with(
        ["Ayamnya enak"]
    )

    model.predict_proba.assert_called_once_with(
        ["Ayamnya enak"]
    )


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        None,
        123,
        True,
        "a" * 2001,
    ],
)
def test_analyze_invalid_text(model, text):
    service = SentimentService(model)

    with pytest.raises(ValidationError):
        service.analyze(text)

    model.predict.assert_not_called()
    model.predict_proba.assert_not_called()


@pytest.mark.parametrize(
    "classes",
    [
        [],
        ["positif"],
        ["positif", "netral"],
        ["positif", "negatif", "netral"],
    ],
)
def test_invalid_model_classes(model, classes):
    model.classes_ = classes

    with pytest.raises(ValueError):
        SentimentService(model)


@pytest.mark.parametrize(
    "method",
    ["predict", "predict_proba"],
)
def test_invalid_model_interface(model, method):
    setattr(model, method, None)

    with pytest.raises(ValueError):
        SentimentService(model)


@pytest.mark.parametrize(
    "predictions",
    [
        [],
        ["positif", "negatif"],
        ["netral"],
    ],
)
def test_invalid_model_prediction(model, predictions):
    model.predict.return_value = predictions

    service = SentimentService(model)

    with pytest.raises(ValueError):
        service.analyze("Ulasan pelanggan")


@pytest.mark.parametrize(
    "probability_rows",
    [
        [],
        [[0.03, 0.97], [0.92, 0.08]],
    ],
)
def test_invalid_probability_rows(model, probability_rows):
    model.predict_proba.return_value = probability_rows

    service = SentimentService(model)

    with pytest.raises(ValueError):
        service.analyze("Ulasan pelanggan")


@pytest.mark.parametrize(
    "probabilities",
    [
        [],
        [1.0],
        [0.2, 0.3, 0.5],
        [-0.1, 1.1],
        [float("nan"), 0.5],
        [float("inf"), 0.0],
        [0.4, 0.4],
        [0.8, 0.8],
    ],
)
def test_invalid_model_probabilities(model, probabilities):
    model.predict_proba.return_value = [probabilities]

    service = SentimentService(model)

    with pytest.raises(ValueError):
        service.analyze("Ulasan pelanggan")
