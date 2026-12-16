"""AI-06 HTTP integration with the real E13 model, simulated external services.

Manual smoke prompts only; no training, validation or final OOS dataset access.
The guardrail decision and RAG answer are controlled test doubles, not AI-09/07
acceptance evidence. No real backend or generation network calls are made.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import httpx
import pytest
from fastapi.testclient import TestClient

from app import config, main
from app.services import chat_runtime as runtime
from app.services.backend_client import create_backend_client
from app.services.sop_service import SopResult


HEADERS = {"Authorization": "Bearer dummy-ai-integration-token"}
STOCK_TEXT = "Paha atas di freezer sisa berapa?"
SALES_TEXT = "Berapa omzet toko hari ini?"
SOP_TEXT = "Bagaimana cara membersihkan peralatan dapur sesuai SOP?"
COMPLAINT_TEXT = "Stok ayam di sistem sering berbeda dengan stok fisik."
OOS_TEXT = "Siapa penulis novel ini?"


@pytest.fixture
def integration(monkeypatch):
    """Start the real application lifespan; keep all external I/O simulated."""
    monkeypatch.setattr(runtime, "load_dotenv", lambda **kwargs: None)
    monkeypatch.setenv("BACKEND_URL", "https://backend.test")
    monkeypatch.setenv("INTERNAL_SERVICE_TOKEN", "dummy-internal-integration-token")
    monkeypatch.setenv("INTERNAL_REQUEST_TIMEOUT_MS", "2000")
    monkeypatch.setattr(config, "AI_SERVICE_TOKEN", "dummy-ai-integration-token")
    guardrail = Mock()
    guardrail.evaluate.return_value = SimpleNamespace(accepted=True, reason="integration_test_only")
    provider = SimpleNamespace(answer=AsyncMock(return_value=SopResult("SOP simulasi.", "rag", False)))
    monkeypatch.setattr(main.app.state, "chat_guardrail", guardrail, raising=False)
    monkeypatch.setattr(main.app.state, "chat_rag_provider", provider, raising=False)
    calls = []
    clients = []
    statuses = {"stock-summary": 200, "sales-summary": 200}

    def handler(request):
        calls.append(request)
        assert request.method == "GET"
        assert request.headers["Authorization"] == "Bearer dummy-internal-integration-token"
        path = request.url.path
        if path == "/api/v1/internal/stock-summary":
            if statuses["stock-summary"] != 200:
                return httpx.Response(statuses["stock-summary"])
            return httpx.Response(200, json={"success": True, "data": {
                "as_of": "2026-12-10T03:00:00Z", "business_date": "2026-12-10",
                "items": [{"product_id": "test-a", "product_name": "Paha Atas",
                           "kategori": "potongan_ayam", "location": "freezer", "qty": 12,
                           "unit": "potong", "min_stock": None, "is_below_min": False,
                           "track_stock": True}], "paket_availability": [],
            }})
        if path == "/api/v1/internal/sales-summary":
            if statuses["sales-summary"] != 200:
                return httpx.Response(statuses["sales-summary"])
            return httpx.Response(200, json={"success": True, "data": {
                "business_date": request.url.params["date"], "timezone": "Asia/Jakarta",
                "total_omzet": 1250000, "jumlah_transaksi": 43,
            }})
        pytest.fail(f"Unexpected backend endpoint: {path}")

    def factory(url, token, timeout_ms):
        client = create_backend_client(url, token, timeout_ms, transport=httpx.MockTransport(handler))
        clients.append(client)
        return client

    monkeypatch.setattr(runtime, "create_backend_client", factory)
    # Important: do NOT replace main.IntentService or its inference output.
    with TestClient(main.app) as client:
        assert len(clients) == 1
        assert not calls
        model = main.app.state.intent_service
        assert isinstance(model, main.IntentService)
        yield SimpleNamespace(client=client, model=model, guardrail=guardrail,
                              provider=provider, calls=calls, statuses=statuses)
    assert clients[0].is_closed
    assert not hasattr(main.app.state, "chat_service")
    assert not hasattr(main.app.state, "intent_service")


def post_chat(env, text, headers=HEADERS):
    return env.client.post("/chat", json={"text": text, "user_role": "owner"}, headers=headers)


@pytest.mark.parametrize("text,intent,source,answer", [
    (STOCK_TEXT, "cek_stok_potongan", "database", "12 potong"),
    (SALES_TEXT, "cek_omzet", "database", "Rp1.250.000"),
    (SOP_TEXT, "tanya_sop", "rag", "SOP simulasi."),
    (COMPLAINT_TEXT, "keluhan", "keluhan", "keluhan Anda"),
])
def test_real_classifier_to_chat(integration, text, intent, source, answer):
    env = integration
    expected_intent, raw_confidence = env.model.predict(text)
    assert expected_intent == intent, "Manual smoke prompt classification mismatch; inspect E13, not guardrail tuning."
    baseline = env.client.post("/predict-intent", json={"text": text}, headers=HEADERS)
    assert baseline.status_code == 200
    assert baseline.json() == {"intent": intent, "confidence": round(raw_confidence, 4)}
    assert not env.calls
    assert not env.guardrail.evaluate.called
    with patch.object(env.model, "predict", wraps=env.model.predict) as spy:
        response = post_chat(env, text)
        spy.assert_called_once_with(text)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["intent"] == intent and result["source"] == source
    assert result["confidence"] == baseline.json()["confidence"]
    assert result["fallback"] is False and answer in result["answer"]
    env.guardrail.evaluate.assert_called_once_with(
        text=text, predicted_intent=intent, confidence=raw_confidence, product_names=["paha atas"],
    )
    assert [r.url.path.rsplit("/", 1)[-1] for r in env.calls] == (
        ["stock-summary", "sales-summary"] if intent == "cek_omzet" else ["stock-summary"]
    )
    assert env.provider.answer.await_count == (1 if intent == "tanya_sop" else 0)
    assert main.app.state.intent_service is env.model


def test_c3_simulated_rejection_returns_null_confidence(integration):
    env = integration
    label, confidence = env.model.predict(OOS_TEXT)
    env.guardrail.evaluate.return_value = SimpleNamespace(accepted=False, reason="test_only_rejection")
    response = post_chat(env, OOS_TEXT)
    assert response.status_code == 200
    result = response.json()
    assert result["intent"] == result["source"] == "out_of_scope"
    assert result["confidence"] is None
    assert result["fallback"] is False
    assert env.guardrail.evaluate.call_args.kwargs["predicted_intent"] == label
    assert env.guardrail.evaluate.call_args.kwargs["confidence"] == confidence

    baseline = env.client.post(
        "/predict-intent",
        json={"text": OOS_TEXT},
        headers=HEADERS,
    )
    assert baseline.status_code == 200
    assert baseline.json() == {
        "intent": label,
        "confidence": round(confidence, 4),
    }
    env.guardrail.evaluate.assert_called_once()
    assert len(env.calls) == 1
    env.provider.answer.assert_not_awaited()


def test_unavailable_catalog_and_guardrail_not_oos(integration):
    env = integration
    env.statuses["stock-summary"] = 503
    env.guardrail.evaluate.return_value = SimpleNamespace(accepted=None, reason="product_context_unavailable")
    response = post_chat(env, STOCK_TEXT)
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "CHAT_UNAVAILABLE"
    assert env.guardrail.evaluate.call_args.kwargs["product_names"] is None
    assert len(env.calls) == 1
    env.provider.answer.assert_not_awaited()


@pytest.mark.parametrize("text,failed_endpoint,expected_calls", [
    (STOCK_TEXT, "stock-summary", ["stock-summary"]),
    (SALES_TEXT, "sales-summary", ["stock-summary", "sales-summary"]),
])
def test_backend_failure_no_fabricated_success(integration, text, failed_endpoint, expected_calls):
    env = integration
    env.statuses[failed_endpoint] = 503
    response = post_chat(env, text)
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "BACKEND_UNAVAILABLE"
    assert [r.url.path.rsplit("/", 1)[-1] for r in env.calls] == expected_calls
    env.provider.answer.assert_not_awaited()


def test_auth_and_invalid_role_do_not_start_pipeline(integration):
    env = integration
    with patch.object(env.model, "predict", wraps=env.model.predict) as spy:
        assert post_chat(env, STOCK_TEXT, headers={}).status_code == 401
        assert env.client.post("/chat", json={"text": STOCK_TEXT, "user_role": "kasir"}, headers=HEADERS).status_code == 422
        spy.assert_not_called()
    assert not env.calls
    env.guardrail.evaluate.assert_not_called()
    env.provider.answer.assert_not_awaited()
