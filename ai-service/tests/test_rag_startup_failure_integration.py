"""Optional RAG startup failure isolation through actual HTTP runtime."""

import logging
from datetime import date
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi.testclient import TestClient

from app import config, main
from app.services import chat_runtime as runtime
from app.services import sales_service, sop_runtime
from app.services.backend_client import create_backend_client
from app.services.guardrail_service import GuardrailService
from app.services.sop_service import (
    SOP_PROVIDER_UNAVAILABLE_ANSWER,
)


HEADERS = {
    "Authorization": "Bearer dummy-rag-isolation-token",
}

INTERNAL_TOKEN = "dummy-rag-isolation-internal-token"

TODAY = date(2026, 12, 16)

SAFE_WARNING = (
    "SOP RAG initialization failed; "
    "continuing without SOP RAG provider."
)

SYNTHETIC_SECRET = "SYNTHETIC_SECRET_RAG_STARTUP"


@pytest.fixture
def isolated_runtime(monkeypatch):
    """Use actual classifier, guardrail, lifespan, and mocked backend I/O."""

    monkeypatch.setattr(
        runtime,
        "load_dotenv",
        lambda **kwargs: None,
    )

    monkeypatch.setenv(
        "BACKEND_URL",
        "https://backend.test",
    )

    monkeypatch.setenv(
        "INTERNAL_SERVICE_TOKEN",
        INTERNAL_TOKEN,
    )

    monkeypatch.setenv(
        "INTERNAL_REQUEST_TIMEOUT_MS",
        "2000",
    )

    monkeypatch.setattr(
        config,
        "AI_SERVICE_TOKEN",
        "dummy-rag-isolation-token",
    )

    monkeypatch.setattr(
        main,
        "CHROMA_PATH",
        "synthetic-index-path",
    )

    monkeypatch.setattr(
        sales_service,
        "wib_today",
        lambda: TODAY,
    )

    monkeypatch.delattr(
        main.app.state,
        "chat_guardrail",
        raising=False,
    )

    monkeypatch.delattr(
        main.app.state,
        "chat_rag_provider",
        raising=False,
    )

    calls = []
    clients = []
    decisions = []

    generation = AsyncMock(
        side_effect=AssertionError(
            "Generation must not run without a RAG provider."
        )
    )

    monkeypatch.setattr(
        main,
        "generate_sop_with_failover",
        generation,
    )

    original_evaluate = GuardrailService.evaluate

    def observe_evaluate(self, *args, **kwargs):
        decision = original_evaluate(
            self,
            *args,
            **kwargs,
        )

        decisions.append(decision)

        return decision

    monkeypatch.setattr(
        GuardrailService,
        "evaluate",
        observe_evaluate,
    )

    def handler(request):

        assert request.method == "GET"

        assert request.headers["Authorization"] == (
            f"Bearer {INTERNAL_TOKEN}"
        )

        endpoint = request.url.path

        calls.append(
            (
                endpoint,
                request.url.params.get("date"),
            )
        )

        if endpoint == "/api/v1/internal/stock-summary":

            return httpx.Response(
                200,
                json={
                    "success": True,
                    "data": {
                        "as_of": "2026-12-16T03:00:00Z",
                        "business_date": "2026-12-16",
                        "items": [
                            {
                                "product_id": "test-a",
                                "product_name": "Paha Atas",
                                "kategori": "potongan_ayam",
                                "location": "freezer",
                                "qty": 12,
                                "unit": "potong",
                                "min_stock": None,
                                "is_below_min": False,
                                "track_stock": True,
                            }
                        ],
                        "paket_availability": [],
                    },
                },
            )

        if endpoint == "/api/v1/internal/sales-summary":

            assert request.url.params["date"] == (
                TODAY.isoformat()
            )

            return httpx.Response(
                200,
                json={
                    "success": True,
                    "data": {
                        "business_date": TODAY.isoformat(),
                        "timezone": "Asia/Jakarta",
                        "total_omzet": 1250000,
                        "jumlah_transaksi": 43,
                    },
                },
            )

        pytest.fail(
            f"Unexpected backend endpoint: {endpoint}"
        )

    def factory(url, token, timeout_ms):

        client = create_backend_client(
            url,
            token,
            timeout_ms,
            transport=httpx.MockTransport(handler),
        )

        clients.append(client)

        return client

    monkeypatch.setattr(
        runtime,
        "create_backend_client",
        factory,
    )

    return calls, clients, decisions, generation


def post_chat(client, text):

    response = client.post(
        "/chat",
        headers=HEADERS,
        json={
            "text": text,
            "user_role": "owner",
        },
    )

    assert response.status_code == 200

    return response.json()


@pytest.mark.parametrize(
    "mode",
    [
        pytest.param(
            "R4C",
            id="r4c-missing-optional-dependency",
        ),
        pytest.param(
            "bogus",
            id="invalid-retriever-mode",
        ),
    ],
)
def test_optional_rag_failure_preserves_mandatory_endpoints(
    isolated_runtime,
    monkeypatch,
    caplog,
    mode,
):
    """FI-01/FI-02: Mandatory HTTP paths survive failed RAG startup."""

    calls, clients, decisions, generation = isolated_runtime

    monkeypatch.setenv(
        "SOP_RETRIEVER_MODE",
        mode,
    )

    dense_attempts = []

    def dense_factory(path):

        dense_attempts.append(path)

        if mode != "R4C":
            pytest.fail(
                "Invalid mode must not initialize dense retrieval."
            )

        raise ModuleNotFoundError(
            SYNTHETIC_SECRET
        )

    def forbidden_bm25(*args, **kwargs):
        pytest.fail(
            "Failure isolation must not silently switch to R3."
        )

    monkeypatch.setattr(
        sop_runtime.SopRetrievalService,
        "from_existing_index",
        staticmethod(dense_factory),
    )

    monkeypatch.setattr(
        sop_runtime.SopBM25RetrievalService,
        "from_documents",
        staticmethod(forbidden_bm25),
    )

    with caplog.at_level(
        logging.WARNING,
        logger=main.__name__,
    ):

        with TestClient(main.app) as client:

            # Startup completed with actual E13 and C2-R4B.

            assert isinstance(
                main.app.state.intent_service,
                main.IntentService,
            )

            assert main.app.state.chat_service is not None

            assert len(clients) == 1
            assert not calls
            assert not decisions

            generation.assert_not_awaited()

            # FI-03: Exactly one safe application warning.

            records = [
                record
                for record in caplog.records
                if record.name == main.__name__
                and record.levelno == logging.WARNING
            ]

            assert len(records) == 1

            assert records[0].getMessage() == SAFE_WARNING

            assert records[0].exc_info is None

            assert SYNTHETIC_SECRET not in caplog.text

            # FI-04: Actual intent classifier remains available.

            prediction = client.post(
                "/predict-intent",
                headers=HEADERS,
                json={
                    "text": (
                        "Paha atas di freezer sisa berapa?"
                    ),
                },
            )

            assert prediction.status_code == 200

            predicted = prediction.json()

            assert predicted["intent"] == (
                "cek_stok_potongan"
            )

            assert 0 <= predicted["confidence"] <= 1

            # FI-06: Health remains available.

            health = client.get(
                "/health",
                headers=HEADERS,
            )

            assert health.status_code == 200

            # Prediction and health do not need chat backend I/O.

            assert not calls
            assert not decisions

            # FI-05: SOP uses the existing provider-unavailable fallback.

            sop = post_chat(
                client,
                "Bagaimana cara membersihkan peralatan dapur sesuai SOP?",
            )

            assert sop["intent"] == "tanya_sop"
            assert sop["source"] == "fallback"
            assert sop["fallback"] is True
            assert sop["answer"] == SOP_PROVIDER_UNAVAILABLE_ANSWER

            assert calls == [
                (
                    "/api/v1/internal/stock-summary",
                    None,
                ),
            ]

            assert decisions[-1].accepted is True

            calls.clear()

            # FI-07A: Stock remains available.

            stock = post_chat(
                client,
                "Paha atas di freezer sisa berapa?",
            )

            assert stock["intent"] == (
                "cek_stok_potongan"
            )

            assert stock["source"] == "database"
            assert stock["fallback"] is False
            assert "12 potong" in stock["answer"]

            assert calls == [
                (
                    "/api/v1/internal/stock-summary",
                    None,
                ),
            ]

            calls.clear()

            # FI-07B: Sales remains available.

            sales = post_chat(
                client,
                "Berapa omzet toko hari ini?",
            )

            assert sales["intent"] == "cek_omzet"
            assert sales["source"] == "database"
            assert sales["fallback"] is False

            assert "Rp1.250.000" in sales["answer"]

            assert calls == [
                (
                    "/api/v1/internal/stock-summary",
                    None,
                ),
                (
                    "/api/v1/internal/sales-summary",
                    TODAY.isoformat(),
                ),
            ]

            calls.clear()

            # Complaint routing also remains available.

            complaint = post_chat(
                client,
                "Stok ayam di sistem sering berbeda dengan stok fisik.",
            )

            assert complaint["intent"] == "keluhan"
            assert complaint["source"] == "keluhan"
            assert complaint["fallback"] is False

            assert calls == [
                (
                    "/api/v1/internal/stock-summary",
                    None,
                ),
            ]

            calls.clear()

            # Guardrail rejection is not bypassed.

            oos = post_chat(
                client,
                "Siapa penulis novel ini?",
            )

            assert oos["intent"] == "out_of_scope"
            assert oos["confidence"] is None
            assert oos["source"] == "out_of_scope"
            assert oos["fallback"] is False

            assert calls == [
                (
                    "/api/v1/internal/stock-summary",
                    None,
                ),
            ]

            assert len(decisions) == 5

            assert [
                decision.accepted
                for decision in decisions
            ] == [
                True,
                True,
                True,
                True,
                False,
            ]

            assert all(
                decision.threshold == 0.39
                for decision in decisions
            )

            generation.assert_not_awaited()

        assert clients[0].is_closed

    assert not hasattr(
        main.app.state,
        "intent_service",
    )

    assert not hasattr(
        main.app.state,
        "chat_service",
    )

    assert not hasattr(
        main.app.state,
        "chat_rag_provider",
    )

    if mode == "R4C":
        assert dense_attempts == [
            "synthetic-index-path",
        ]
    else:
        assert dense_attempts == []

    assert SYNTHETIC_SECRET not in caplog.text

    generation.assert_not_awaited()


def test_missing_guardrail_still_fails_closed(
    isolated_runtime,
    monkeypatch,
):
    """FI-08: Optional RAG handling must not weaken guardrail C4."""

    calls, clients, decisions, generation = isolated_runtime

    monkeypatch.setattr(
        main.app.state,
        "chat_guardrail",
        None,
        raising=False,
    )

    rag_factory = AsyncMock(
        side_effect=AssertionError(
            "RAG must not initialize without guardrail."
        )
    )

    monkeypatch.setattr(
        main,
        "build_sop_rag_provider",
        rag_factory,
    )

    with TestClient(main.app) as client:

        response = client.post(
            "/chat",
            headers=HEADERS,
            json={
                "text": "cek stok dong",
                "user_role": "owner",
            },
        )

        assert response.status_code == 503

        assert response.json()["detail"]["code"] == (
            "CHAT_UNAVAILABLE"
        )

        rag_factory.assert_not_awaited()

        assert not calls
        assert not clients
        assert not decisions

        generation.assert_not_awaited()

    assert not hasattr(
        main.app.state,
        "intent_service",
    )

    assert not hasattr(
        main.app.state,
        "chat_service",
    )
