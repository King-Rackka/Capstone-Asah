
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import app
from app.routers import sentiment as sentiment_router
from app.services.sentiment_model_loader import (
    SentimentModelUnavailableError,
)
from app.services.sentiment_service import SentimentService


client = TestClient(app)

AUTH_HEADERS = {
    "Authorization": "Bearer dummy-service-token"
}


@pytest.fixture(autouse=True)
def configure_token(monkeypatch):
    monkeypatch.setattr(
        config,
        "AI_SERVICE_TOKEN",
        "dummy-service-token",
    )


@pytest.fixture
def model():
    model = Mock()
    model.classes_ = ["negatif", "positif"]
    model.predict.return_value = ["positif"]
    model.predict_proba.return_value = [[0.03, 0.97]]

    return model


@pytest.fixture
def mock_loader(monkeypatch, model):
    loader = Mock(
        return_value=SentimentService(model)
    )

    monkeypatch.setattr(
        sentiment_router,
        "get_sentiment_service",
        loader,
    )

    return loader


def test_positive_sentiment(mock_loader):
    response = client.post(
        "/analyze-sentiment",
        json={"text": "Ayamnya enak"},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200
    assert response.json() == {
        "label": "positif",
        "confidence": 0.97,
    }

    mock_loader.assert_called_once()


def test_negative_sentiment(mock_loader, model):
    model.predict.return_value = ["negatif"]
    model.predict_proba.return_value = [[0.92, 0.08]]

    response = client.post(
        "/analyze-sentiment",
        json={"text": "Pelayanan lambat"},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200
    assert response.json() == {
        "label": "negatif",
        "confidence": 0.92,
    }


def test_trimmed_review(mock_loader, model):
    response = client.post(
        "/analyze-sentiment",
        json={"text": "   Ayamnya enak   "},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200

    model.predict.assert_called_once_with(
        ["Ayamnya enak"]
    )


@pytest.mark.parametrize(
    "text",
    ["a", "a" * 2000, "  " + "a" * 2000 + "  "],
)
def test_valid_text_length(mock_loader, text):
    response = client.post(
        "/analyze-sentiment",
        json={"text": text},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"text": ""},
        {"text": "   "},
        {"text": "\n\t"},
        {"text": None},
        {"text": 123},
        {"text": True},
        {"text": []},
        {"text": {}},
        {"text": "a" * 2001},
    ],
)
def test_invalid_request(mock_loader, payload):
    response = client.post(
        "/analyze-sentiment",
        json=payload,
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 422

    mock_loader.assert_not_called()


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer wrong-token"},
        {"Authorization": "Basic dummy-service-token"},
        {"Authorization": "Bearer"},
    ],
)
def test_unauthorized_request(mock_loader, headers):
    response = client.post(
        "/analyze-sentiment",
        json={"text": "Ayamnya enak"},
        headers=headers,
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"

    mock_loader.assert_not_called()


def test_missing_server_token(
    mock_loader, monkeypatch
):
    monkeypatch.setattr(
        config,
        "AI_SERVICE_TOKEN",
        "",
    )

    response = client.post(
        "/analyze-sentiment",
        json={"text": "Ayamnya enak"},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 503

    mock_loader.assert_not_called()


def test_model_unavailable(mock_loader):
    mock_loader.side_effect = (
        SentimentModelUnavailableError(
            "Model is missing"
        )
    )

    response = client.post(
        "/analyze-sentiment",
        json={"text": "Ayamnya enak"},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Sentiment model is unavailable"
    }


def test_model_inference_failure(mock_loader, model):
    model.predict.side_effect = RuntimeError(
        "Internal prediction error"
    )

    response = client.post(
        "/analyze-sentiment",
        json={"text": "Ayamnya enak"},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 500
    assert response.json() == {
        "detail": "Sentiment analysis failed"
    }


def test_invalid_model_output(mock_loader, model):
    model.predict.return_value = ["netral"]

    response = client.post(
        "/analyze-sentiment",
        json={"text": "Ulasan pelanggan"},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 500


def test_sentiment_endpoint_in_openapi():
    response = client.get("/openapi.json")

    assert response.status_code == 200

    schema = response.json()

    assert "/analyze-sentiment" in schema["paths"]

    operation = schema["paths"][
        "/analyze-sentiment"
    ]["post"]

    assert operation["security"]

    for code in ["200", "401", "422", "500", "503"]:
        assert code in operation["responses"]


def test_swagger_accessible():
    response = client.get("/docs")

    assert response.status_code == 200


def test_root_still_accessible():
    response = client.get("/")

    assert response.status_code == 200

    assert response.json() == {
        "message": "MFC AI Service is running"
    }
