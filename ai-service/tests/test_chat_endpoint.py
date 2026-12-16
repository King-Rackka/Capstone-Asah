"""HTTP contract tests for AI-06 with injected routing dependency."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import config
from app.routers.chat import router
from app.schemas.chat import ChatResponse
from app.services.chat_service import ChatRoutingUnavailable
from app.services.sales_service import SalesDataUnavailable
from app.services.stock_service import StockDataUnavailable


TOKEN = "dummy-ai-service-token"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}
PAYLOAD = {"text": "  stok ayam berapa?  ", "user_role": "owner"}


@pytest.fixture
def endpoint(monkeypatch):
    monkeypatch.setattr(config, "AI_SERVICE_TOKEN", TOKEN)
    app = FastAPI()
    app.include_router(router)
    service = SimpleNamespace(answer=AsyncMock())
    app.state.chat_service = service
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client, service, app


@pytest.mark.parametrize("intent,source,fallback,answer", [
    ("cek_stok_potongan", "database", False, "Paha Atas di freezer tersisa 12 potong."),
    ("cek_omzet", "database", False, "Omzet Rp1.250.000 dengan 43 transaksi."),
    ("tanya_sop", "rag", False, "Ikuti dokumen SOP toko."),
    ("tanya_sop", "fallback", True, "Jawaban cadangan."),
    ("keluhan", "keluhan", False, "Keluhan diterima dan akan dicatat."),
    ("out_of_scope", "out_of_scope", False, "Maaf, di luar cakupan chatbot."),
])
def test_chat_success(endpoint, intent, source, fallback, answer):
    client, service, _ = endpoint
    confidence = None if intent == "out_of_scope" else 0.980123
    expected = ChatResponse(intent=intent, confidence=confidence, answer=answer,
                            source=source, fallback=fallback)
    service.answer.return_value = expected
    response = client.post("/chat", json=PAYLOAD, headers=HEADERS)
    assert response.status_code == 200
    assert response.json() == expected.model_dump()
    assert response.json()["confidence"] == (
        None if intent == "out_of_scope" else 0.9801
    )
    assert set(response.json()) == {"intent", "confidence", "answer", "source", "fallback"}
    service.answer.assert_awaited_once()
    payload = service.answer.await_args.args[0]
    assert payload.text == "stok ayam berapa?"
    assert payload.user_role == "owner"


@pytest.mark.parametrize("payload", [
    {}, {"text": "stok"}, {"user_role": "owner"},
    {"text": "", "user_role": "owner"},
    {"text": "   ", "user_role": "owner"},
    {"text": "a" * 2001, "user_role": "owner"},
    {"text": None, "user_role": "owner"},
    {"text": 123, "user_role": "owner"},
    {"text": "stok", "user_role": "kasir"},
    {"text": "stok", "user_role": "staf_dapur"},
    {"text": "stok", "user_role": "admin"},
])
def test_invalid_payload(endpoint, payload):
    client, service, _ = endpoint
    response = client.post("/chat", json=payload, headers=HEADERS)
    assert response.status_code == 422
    service.answer.assert_not_awaited()


@pytest.mark.parametrize("headers", [
    {}, {"Authorization": "Bearer wrong-token"},
    {"Authorization": "Basic ZHVtbXk="},
])
def test_authentication_rejected(endpoint, headers):
    client, service, _ = endpoint
    response = client.post("/chat", json=PAYLOAD, headers=headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    service.answer.assert_not_awaited()


def test_missing_server_token(endpoint, monkeypatch):
    client, service, _ = endpoint
    monkeypatch.setattr(config, "AI_SERVICE_TOKEN", "")
    response = client.post("/chat", json=PAYLOAD, headers=HEADERS)
    assert response.status_code == 503
    service.answer.assert_not_awaited()


def test_uninitialized_service(endpoint):
    client, service, app = endpoint
    del app.state.chat_service
    response = client.post("/chat", json=PAYLOAD, headers=HEADERS)
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "CHAT_UNAVAILABLE"
    service.answer.assert_not_awaited()


@pytest.mark.parametrize("error,code", [
    (StockDataUnavailable, "BACKEND_UNAVAILABLE"),
    (SalesDataUnavailable, "BACKEND_UNAVAILABLE"),
    (ChatRoutingUnavailable, "CHAT_UNAVAILABLE"),
])
def test_unavailable_is_not_oos_or_fake_success(endpoint, error, code):
    client, service, _ = endpoint
    service.answer.side_effect = error("private backend detail")
    response = client.post("/chat", json=PAYLOAD, headers=HEADERS)
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == code
    assert "private backend detail" not in response.text
    assert "intent" not in response.json()
    service.answer.assert_awaited_once()


def test_unexpected_error_not_exposed(endpoint):
    client, service, _ = endpoint
    service.answer.side_effect = RuntimeError("private internal detail")
    response = client.post("/chat", json=PAYLOAD, headers=HEADERS)
    assert response.status_code == 500
    assert "private internal detail" not in response.text


def test_openapi_contract(endpoint):
    client, _, _ = endpoint
    schema = client.get("/openapi.json").json()
    operation = schema["paths"]["/chat"]["post"]
    assert {"AIServiceBearer": []} in operation["security"]
    assert {"200", "401", "422", "503"} <= set(operation["responses"])
    assert operation["requestBody"]["content"]["application/json"]["schema"]["$ref"].endswith("/ChatRequest")
    assert operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"].endswith("/ChatResponse")


def test_c3_openapi_confidence_required_and_nullable(endpoint):
    client, _, _ = endpoint

    schema = client.get("/openapi.json").json()
    chat_response = schema["components"]["schemas"]["ChatResponse"]

    assert "confidence" in chat_response["required"]

    confidence = chat_response["properties"]["confidence"]
    alternatives = confidence["anyOf"]

    assert any(
        item.get("type") == "null"
        for item in alternatives
    )

    numeric = next(
        item for item in alternatives
        if item.get("type") == "number"
    )

    assert numeric["minimum"] == 0.0
    assert numeric["maximum"] == 1.0
