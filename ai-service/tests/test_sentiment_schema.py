
import pytest

from pydantic import ValidationError

from app.schemas.sentiment import (
    SentimentRequest,
    SentimentResponse,
)


def test_valid_sentiment_request():
    request = SentimentRequest(text="Ayamnya enak")

    assert request.text == "Ayamnya enak"


def test_sentiment_request_trim():
    request = SentimentRequest(
        text="   Pelayanan ramah   "
    )

    assert request.text == "Pelayanan ramah"


@pytest.mark.parametrize("text", ["a", "a" * 2000])
def test_sentiment_request_valid_length(text):
    request = SentimentRequest(text=text)

    assert request.text == text


def test_sentiment_request_length_after_trim():
    request = SentimentRequest(
        text="   " + "a" * 2000 + "   "
    )

    assert len(request.text) == 2000


@pytest.mark.parametrize(
    "text",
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
def test_invalid_sentiment_request(text):
    with pytest.raises(ValidationError):
        SentimentRequest(text=text)


def test_missing_sentiment_text():
    with pytest.raises(ValidationError):
        SentimentRequest()


@pytest.mark.parametrize(
    "label",
    ["positif", "negatif"],
)
def test_valid_sentiment_response(label):
    response = SentimentResponse(
        label=label,
        confidence=0.95,
    )

    assert response.label == label
    assert response.confidence == 0.95


@pytest.mark.parametrize(
    "label",
    ["netral", "positive", "negative", ""],
)
def test_invalid_sentiment_label(label):
    with pytest.raises(ValidationError):
        SentimentResponse(
            label=label,
            confidence=0.95,
        )


@pytest.mark.parametrize(
    "confidence",
    [0.0, 0.5, 1.0],
)
def test_valid_sentiment_confidence(confidence):
    response = SentimentResponse(
        label="positif",
        confidence=confidence,
    )

    assert response.confidence == confidence


@pytest.mark.parametrize(
    "confidence",
    [
        -0.01,
        1.01,
        float("nan"),
        float("inf"),
        float("-inf"),
        None,
    ],
)
def test_invalid_sentiment_confidence(confidence):
    with pytest.raises(ValidationError):
        SentimentResponse(
            label="positif",
            confidence=confidence,
        )
