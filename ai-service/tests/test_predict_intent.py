"""API integration tests for POST /predict-intent (AI-05)."""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import app
from app.services.intent_service import IntentService


TEST_TOKEN = "local-test-token"
AUTH_HEADERS = {
    "Authorization": f"Bearer {TEST_TOKEN}"
}


@pytest.fixture(autouse=True)
def configure_test_token(monkeypatch):
    """Use an isolated dummy token for every test."""
    monkeypatch.setattr(
        config, "AI_SERVICE_TOKEN", TEST_TOKEN
    )


@pytest.fixture(scope="module")
def client():
    """Run application lifespan and reuse the loaded model."""
    assert not hasattr(app.state, "intent_service")

    with TestClient(app) as test_client:
        assert isinstance(
            app.state.intent_service,
            IntentService,
        )
        yield test_client

    assert not hasattr(app.state, "intent_service")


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
    client,
    text,
    expected_intent,
    expected_confidence,
):
    response = client.post(
        "/predict-intent",
        json={"text": text},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200

    assert response.json() == {
        "intent": expected_intent,
        "confidence": expected_confidence,
    }


@pytest.mark.parametrize(
    "payload",
    [
        {"text": ""},
        {"text": "   "},
        {"text": "\t\n"},
        {"text": "a" * 2001},
        {},
        {"text": None},
        {"text": 123},
        {"text": True},
        {"text": ["omzet"]},
        {"text": {"message": "omzet"}},
    ],
)
def test_invalid_request_returns_422(client, payload):
    response = client.post(
        "/predict-intent",
        json=payload,
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)


@pytest.mark.parametrize(
    "text",
    [
        "a",
        "a" * 2000,
        "  " + "a" * 2000 + "  ",
    ],
)
def test_valid_text_boundaries(client, text):
    response = client.post(
        "/predict-intent",
        json={"text": text},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["intent"] in {
        "cek_stok_potongan",
        "cek_omzet",
        "tanya_sop",
        "keluhan",
    }

    assert 0.0 <= data["confidence"] <= 1.0


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer wrong-token"},
        {"Authorization": "Basic wrong-token"},
        {"Authorization": "Bearer"},
    ],
)
def test_unauthorized_request(client, headers):
    response = client.post(
        "/predict-intent",
        json={"text": "Berapa omzet hari ini?"},
        headers=headers,
    )

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "headers",
    [{}, AUTH_HEADERS],
)
def test_unconfigured_server_token(
    client,
    monkeypatch,
    headers,
):
    monkeypatch.setattr(
        config, "AI_SERVICE_TOKEN", ""
    )

    response = client.post(
        "/predict-intent",
        json={"text": "Berapa omzet hari ini?"},
        headers=headers,
    )

    assert response.status_code == 503


def test_preprocessing_consistency(client):
    texts = [
        "Berapa omzet hari ini?",
        "BERAPA OMZET HARI INI?",
        "   Berapa   omzet   hari ini?   ",
        "Berapa\tomzet\nhari ini?",
    ]

    results = []

    for text in texts:
        response = client.post(
            "/predict-intent",
            json={"text": text},
            headers=AUTH_HEADERS,
        )

        assert response.status_code == 200
        results.append(response.json())

    assert all(
        result == results[0]
        for result in results
    )


def test_low_confidence_is_rounded(client):
    """Low confidence must not trigger rejection in AI-05."""
    service = app.state.intent_service

    with patch.object(
        service,
        "predict",
        return_value=("keluhan", 0.57212345),
    ):
        response = client.post(
            "/predict-intent",
            json={"text": "Contoh keluhan operasional"},
            headers=AUTH_HEADERS,
        )

    assert response.status_code == 200

    assert response.json() == {
        "intent": "keluhan",
        "confidence": 0.5721,
    }


def test_model_instance_is_reused(client):
    service = app.state.intent_service

    for _ in range(3):
        response = client.post(
            "/predict-intent",
            json={"text": "Berapa omzet hari ini?"},
            headers=AUTH_HEADERS,
        )

        assert response.status_code == 200
        assert app.state.intent_service is service


def test_swagger_and_openapi(client):
    response = client.get("/docs")
    assert response.status_code == 200

    response = client.get("/openapi.json")
    assert response.status_code == 200

    schema = response.json()
    operation = schema["paths"]["/predict-intent"]["post"]

    security_scheme = schema[
        "components"
    ]["securitySchemes"]["AIServiceBearer"]

    assert security_scheme["type"] == "http"
    assert security_scheme["scheme"] == "bearer"

    assert {
        "AIServiceBearer": []
    } in operation["security"]

    for status_code in ["200", "401", "422", "503"]:
        assert status_code in operation["responses"]
