"""Lifecycle and application-level integration tests for AI-06."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import httpx
import pytest
from fastapi.testclient import TestClient

from app import config, main
from app.schemas.chat import ChatRequest
from app.services import chat_runtime as runtime
from app.services.backend_client import create_backend_client
from app.services.sop_service import SopResult, SOP_UNAVAILABLE_ANSWER


@pytest.fixture
def deps(monkeypatch):
    # Ignore developer-local .env and never contact a real service.
    monkeypatch.setattr(runtime, "load_dotenv", lambda **kwargs: None)
    monkeypatch.setenv("BACKEND_URL", "https://backend.test")
    monkeypatch.setenv("INTERNAL_SERVICE_TOKEN", "dummy-internal-token")
    monkeypatch.setenv("INTERNAL_REQUEST_TIMEOUT_MS", "2000")
    monkeypatch.setattr(config, "AI_SERVICE_TOKEN", "dummy-ai-token")
    model = Mock()
    model.predict.return_value = ("cek_stok_potongan", 0.980123)
    guardrail = Mock()
    guardrail.evaluate.return_value = SimpleNamespace(accepted=True, reason="test_only")
    provider = SimpleNamespace(answer=AsyncMock(return_value=SopResult("SOP simulasi.", "rag", False)))
    calls = []
    clients = []

    def handler(request):
        calls.append(request)
        assert request.headers["Authorization"] == "Bearer dummy-internal-token"
        if request.url.path == "/api/v1/internal/sales-summary":
            return httpx.Response(200, json={"success": True, "data": {
                "business_date": request.url.params["date"], "timezone": "Asia/Jakarta",
                "total_omzet": 1250000, "jumlah_transaksi": 43,
            }})
        assert request.url.path == "/api/v1/internal/stock-summary"
        return httpx.Response(200, json={"success": True, "data": {
            "as_of": "2026-12-10T03:00:00Z", "business_date": "2026-12-10",
            "items": [{"product_id": "a", "product_name": "Paha Atas",
                       "kategori": "potongan_ayam", "location": "freezer", "qty": 12,
                       "unit": "potong", "min_stock": None, "is_below_min": False,
                       "track_stock": True}], "paket_availability": [],
        }})

    def factory(url, token, timeout_ms):
        client = create_backend_client(url, token, timeout_ms, transport=httpx.MockTransport(handler))
        clients.append(client)
        return client

    monkeypatch.setattr(runtime, "create_backend_client", factory)
    monkeypatch.setattr(main, "IntentService", Mock(return_value=model))
    return SimpleNamespace(model=model, guardrail=guardrail, provider=provider, calls=calls, clients=clients)


@pytest.mark.parametrize("key,value", [
    ("BACKEND_URL", ""), ("BACKEND_URL", "not-a-url"),
    ("INTERNAL_SERVICE_TOKEN", ""), ("INTERNAL_SERVICE_TOKEN", "   "),
    ("INTERNAL_REQUEST_TIMEOUT_MS", "invalid"),
    ("INTERNAL_REQUEST_TIMEOUT_MS", "0"), ("INTERNAL_REQUEST_TIMEOUT_MS", "2001"),
])
def test_invalid_config_disables_chat(deps, monkeypatch, key, value):
    monkeypatch.setenv(key, value)

    async def run():
        async with runtime.chat_runtime(deps.model, guardrail=deps.guardrail) as service:
            assert service is None

    asyncio.run(run())
    assert not deps.clients and not deps.calls


def test_missing_guardrail_disables_chat(deps):
    async def run():
        async with runtime.chat_runtime(deps.model) as service:
            assert service is None

    asyncio.run(run())
    assert not deps.clients and not deps.calls


def test_client_closed_after_runtime(deps):
    async def run():
        async with runtime.chat_runtime(deps.model, guardrail=deps.guardrail) as service:
            assert service is not None
            assert not deps.clients[0].is_closed
            assert not deps.calls
        assert deps.clients[0].is_closed

    asyncio.run(run())


def test_client_closed_on_exception(deps):
    async def run():
        with pytest.raises(RuntimeError, match="test shutdown"):
            async with runtime.chat_runtime(deps.model, guardrail=deps.guardrail):
                raise RuntimeError("test shutdown")
        assert deps.clients[0].is_closed

    asyncio.run(run())


def test_f47_03_optional_rag_uses_provider_unavailable_fallback(
    deps,
):
    """Keep chat runtime available while reporting an absent SOP provider."""

    deps.model.predict.return_value = (
        "tanya_sop",
        0.9,
    )

    async def run():

        async with runtime.chat_runtime(
            deps.model,
            guardrail=deps.guardrail,
        ) as service:

            assert service is not None

            response = await service.answer(
                ChatRequest(
                    text="cara bersihkan alat",
                    user_role="owner",
                )
            )

            assert response.intent == "tanya_sop"
            assert response.confidence == 0.9

            assert response.answer == (
                "Maaf, layanan SOP sementara belum tersedia. "
                "Silakan coba kembali beberapa saat lagi."
            )

            assert response.source == "fallback"
            assert response.fallback is True

            assert (
                response.answer
                != SOP_UNAVAILABLE_ANSWER
            )

    asyncio.run(run())


HEADERS = {"Authorization": "Bearer dummy-ai-token"}


def test_main_without_guardrail_keeps_root_and_intent(deps, monkeypatch):
    monkeypatch.setattr(main.app.state, "chat_guardrail", None, raising=False)
    with TestClient(main.app) as client:
        assert client.get("/").status_code == 200
        assert client.post("/predict-intent", json={"text": "stok"}, headers=HEADERS).status_code == 200
        response = client.post("/chat", json={"text": "stok", "user_role": "owner"}, headers=HEADERS)
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "CHAT_UNAVAILABLE"
    assert not deps.clients
    assert not hasattr(main.app.state, "chat_service")
    assert not hasattr(main.app.state, "intent_service")


@pytest.mark.parametrize("intent,text,accepted,source,answer", [
    ("cek_stok_potongan", "stok paha atas di freezer", True, "database", "12 potong"),
    ("cek_omzet", "omzet 2024-11-25", True, "database", "Rp1.250.000"),
    ("tanya_sop", "cara bersihkan alat", True, "rag", "SOP simulasi."),
    ("keluhan", "stok selisih", True, "keluhan", "keluhan Anda"),
    ("keluhan", "topik di luar toko", False, "out_of_scope", "luar cakupan"),
])
def test_main_with_injected_dependencies(deps, monkeypatch, intent, text, accepted, source, answer):
    deps.model.predict.return_value = (intent, 0.980123)
    deps.guardrail.evaluate.return_value = SimpleNamespace(accepted=accepted, reason="test_only")
    monkeypatch.setattr(main.app.state, "chat_guardrail", deps.guardrail, raising=False)
    monkeypatch.setattr(main.app.state, "chat_rag_provider", deps.provider, raising=False)
    with TestClient(main.app) as client:
        assert len(deps.clients) == 1
        assert not deps.calls
        for _ in range(2):
            response = client.post("/chat", json={"text": text, "user_role": "owner"}, headers=HEADERS)
            assert response.status_code == 200
            body = response.json()
            assert body["intent"] == (intent if accepted else "out_of_scope")
            assert body["source"] == source and body["fallback"] is False
            assert body["confidence"] == (0.9801 if accepted else None)
            assert answer in body["answer"]
        assert len(deps.clients) == 1
        assert len(deps.calls) == (4 if intent == "cek_omzet" else 2)
        assert deps.model.predict.call_count == 2
        assert deps.guardrail.evaluate.call_count == 2
        assert deps.provider.answer.await_count == (2 if intent == "tanya_sop" else 0)
        assert deps.guardrail.evaluate.call_args.kwargs["confidence"] == 0.980123
        assert client.post("/chat", json={"text": text, "user_role": "owner"}).status_code == 401
        assert deps.model.predict.call_count == 2
    assert deps.clients[0].is_closed
    assert not hasattr(main.app.state, "chat_service")
    assert not hasattr(main.app.state, "intent_service")
    main.IntentService.assert_called_once()

# ============================================================
# AI-06 — F47-03: Missing RAG Provider HTTP Integration
# ============================================================


@pytest.mark.parametrize(
    "intent, text, accepted, source, fallback, answer",
    [
        (
            "tanya_sop",
            "cara bersihkan alat",
            True,
            "fallback",
            True,
            (
                "Maaf, layanan SOP sementara belum tersedia. "
                "Silakan coba kembali beberapa saat lagi."
            ),
        ),
        (
            "cek_stok_potongan",
            "stok paha atas di freezer",
            True,
            "database",
            False,
            "12 potong",
        ),
        (
            "cek_omzet",
            "omzet 2024-11-25",
            True,
            "database",
            False,
            "Rp1.250.000",
        ),
        (
            "keluhan",
            "stok selisih",
            True,
            "keluhan",
            False,
            "keluhan Anda",
        ),
        (
            "keluhan",
            "topik di luar toko",
            False,
            "out_of_scope",
            False,
            "luar cakupan",
        ),
    ],
    ids=[
        "sop_provider_unavailable",
        "stock_routing_preserved",
        "sales_routing_preserved",
        "complaint_routing_preserved",
        "out_of_scope_preserved",
    ],
)
def test_f47_03_http_without_rag_provider(
    deps,
    monkeypatch,
    intent,
    text,
    accepted,
    source,
    fallback,
    answer,
):
    """Keep all chat routes available without an injected RAG provider."""

    deps.model.predict.return_value = (
        intent,
        0.980123,
    )

    deps.guardrail.evaluate.return_value = SimpleNamespace(
        accepted=accepted,
        reason="test_only",
    )

    monkeypatch.setattr(
        main.app.state,
        "chat_guardrail",
        deps.guardrail,
        raising=False,
    )

    monkeypatch.setattr(
        main.app.state,
        "chat_rag_provider",
        None,
        raising=False,
    )

    with TestClient(main.app) as client:

        assert len(deps.clients) == 1
        assert not deps.clients[0].is_closed
        assert not deps.calls

        assert main.app.state.chat_service is not None

        response = client.post(
            "/chat",
            json={
                "text": text,
                "user_role": "owner",
            },
            headers=HEADERS,
        )

        assert response.status_code == 200, response.text

        body = response.json()

        assert set(body) == {
            "intent",
            "confidence",
            "answer",
            "source",
            "fallback",
        }

        expected_intent = (
            intent if accepted else "out_of_scope"
        )

        assert body["intent"] == expected_intent
        assert body["confidence"] == (0.9801 if accepted else None)
        assert body["source"] == source
        assert body["fallback"] is fallback

        if intent == "tanya_sop" and accepted:
            assert body["answer"] == answer
            assert body["answer"] != SOP_UNAVAILABLE_ANSWER
        else:
            assert answer in body["answer"]

        expected_paths = [
            "/api/v1/internal/stock-summary"
        ]

        if intent == "cek_omzet" and accepted:
            expected_paths.append(
                "/api/v1/internal/sales-summary"
            )

        assert [
            request.url.path
            for request in deps.calls
        ] == expected_paths

        deps.model.predict.assert_called_once_with(
            text
        )

        deps.guardrail.evaluate.assert_called_once_with(
            text=text,
            predicted_intent=intent,
            confidence=0.980123,
            product_names=["paha atas"],
        )

        # The fixture's provider is deliberately not injected.
        deps.provider.answer.assert_not_awaited()

        # Missing RAG must not bypass authentication.
        unauthorized = client.post(
            "/chat",
            json={
                "text": text,
                "user_role": "owner",
            },
        )

        assert unauthorized.status_code == 401

        assert deps.model.predict.call_count == 1
        assert deps.guardrail.evaluate.call_count == 1

        assert [
            request.url.path
            for request in deps.calls
        ] == expected_paths

        deps.provider.answer.assert_not_awaited()

    # Verify runtime resource cleanup.
    assert len(deps.clients) == 1
    assert deps.clients[0].is_closed

    assert not hasattr(
        main.app.state,
        "chat_service",
    )

    assert not hasattr(
        main.app.state,
        "intent_service",
    )

    main.IntentService.assert_called_once()
