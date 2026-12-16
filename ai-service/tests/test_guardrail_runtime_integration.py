"""Actual E13 and C2-R4B HTTP integration.

External backend I/O is simulated. Manual smoke prompts are used.
No official validation, OOS test, or blind dataset is accessed.
"""

from types import SimpleNamespace
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

from app import config, main
from app.services import chat_runtime as runtime
from app.services.backend_client import create_backend_client
from app.services.guardrail_service import GuardrailService
from app.services.sop_service import (
    SOP_PROVIDER_UNAVAILABLE_ANSWER,
)


HEADERS = {
    "Authorization": "Bearer dummy-ai-guardrail-token",
}

STOCK_TEXT = "Paha atas di freezer sisa berapa?"
SALES_TEXT = "Berapa omzet toko hari ini?"
SOP_TEXT = "Bagaimana cara membersihkan peralatan dapur sesuai SOP?"
COMPLAINT_TEXT = "Stok ayam di sistem sering berbeda dengan stok fisik."
OOS_TEXT = "Siapa penulis novel ini?"


@pytest.fixture
def backend_setup(monkeypatch):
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
        "dummy-internal-guardrail-token",
    )
    monkeypatch.setenv(
        "INTERNAL_REQUEST_TIMEOUT_MS",
        "2000",
    )

    monkeypatch.setattr(
        config,
        "AI_SERVICE_TOKEN",
        "dummy-ai-guardrail-token",
    )

    # Exercise the production default, not injected test decisions.
    monkeypatch.delattr(
        main.app.state,
        "chat_guardrail",
        raising=False,
    )

    monkeypatch.setattr(
        main.app.state,
        "chat_rag_provider",
        None,
        raising=False,
    )

    calls = []
    clients = []

    statuses = {
        "stock-summary": 200,
        "sales-summary": 200,
    }

    def handler(request):
        calls.append(request)

        assert request.method == "GET"

        assert request.headers["Authorization"] == (
            "Bearer dummy-internal-guardrail-token"
        )

        endpoint = request.url.path

        if endpoint == "/api/v1/internal/stock-summary":

            if statuses["stock-summary"] != 200:
                return httpx.Response(
                    statuses["stock-summary"]
                )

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

            if statuses["sales-summary"] != 200:
                return httpx.Response(
                    statuses["sales-summary"]
                )

            return httpx.Response(
                200,
                json={
                    "success": True,
                    "data": {
                        "business_date": request.url.params["date"],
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

    return SimpleNamespace(
        calls=calls,
        clients=clients,
        statuses=statuses,
    )


@pytest.fixture
def integration(backend_setup):
    env = backend_setup

    decisions = []

    original_evaluate = GuardrailService.evaluate

    def observe_evaluate(self, *args, **kwargs):
        decision = original_evaluate(
            self,
            *args,
            **kwargs,
        )

        decisions.append(decision)
        return decision

    # Observe the actual decision without changing its value.
    with patch.object(
        GuardrailService,
        "evaluate",
        observe_evaluate,
    ):
        with TestClient(main.app) as client:

            assert len(env.clients) == 1
            assert not env.calls
            assert not decisions

            model = main.app.state.intent_service

            assert isinstance(
                model,
                main.IntentService,
            )

            assert not hasattr(
                main.app.state,
                "chat_guardrail",
            )

            yield SimpleNamespace(
                client=client,
                model=model,
                calls=env.calls,
                clients=env.clients,
                decisions=decisions,
                statuses=env.statuses,
            )

    assert env.clients[0].is_closed

    assert not hasattr(
        main.app.state,
        "chat_service",
    )

    assert not hasattr(
        main.app.state,
        "intent_service",
    )


def post_chat(env, text, headers=HEADERS):
    return env.client.post(
        "/chat",
        json={
            "text": text,
            "user_role": "owner",
        },
        headers=headers,
    )


@pytest.mark.parametrize(
    "text,intent,source,fallback,answer,expected_calls",
    [
        pytest.param(
            STOCK_TEXT,
            "cek_stok_potongan",
            "database",
            False,
            "12 potong",
            ["stock-summary"],
            id="actual-stock",
        ),
        pytest.param(
            SALES_TEXT,
            "cek_omzet",
            "database",
            False,
            "Rp1.250.000",
            ["stock-summary", "sales-summary"],
            id="actual-sales",
        ),
        pytest.param(
            SOP_TEXT,
            "tanya_sop",
            "fallback",
            True,
            SOP_PROVIDER_UNAVAILABLE_ANSWER,
            ["stock-summary"],
            id="actual-sop-without-rag",
        ),
        pytest.param(
            COMPLAINT_TEXT,
            "keluhan",
            "keluhan",
            False,
            "keluhan Anda",
            ["stock-summary"],
            id="actual-complaint",
        ),
    ],
)
def test_actual_valid_intent_routing(
    integration,
    text,
    intent,
    source,
    fallback,
    answer,
    expected_calls,
):
    env = integration

    predicted_intent, raw_confidence = (
        env.model.predict(text)
    )

    assert predicted_intent == intent

    baseline = env.client.post(
        "/predict-intent",
        json={"text": text},
        headers=HEADERS,
    )

    assert baseline.status_code == 200

    assert baseline.json() == {
        "intent": intent,
        "confidence": round(raw_confidence, 4),
    }

    assert not env.calls
    assert not env.decisions

    response = post_chat(env, text)

    assert response.status_code == 200, response.text

    body = response.json()

    assert len(env.decisions) == 1

    decision = env.decisions[0]

    print(
        f"intent={predicted_intent} "
        f"confidence={raw_confidence:.6f} "
        f"accepted={decision.accepted} "
        f"reason={decision.reason}"
    )

    assert decision.accepted is True, decision

    assert decision.threshold == 0.39
    assert decision.predicted_intent == intent
    assert decision.confidence == raw_confidence

    assert body["intent"] == intent
    assert body["source"] == source
    assert body["fallback"] is fallback

    assert body["confidence"] == round(
        raw_confidence,
        4,
    )

    assert answer in body["answer"]

    assert [
        request.url.path.rsplit("/", 1)[-1]
        for request in env.calls
    ] == expected_calls


def test_actual_oos_rejection(integration):
    env = integration

    label, raw_confidence = (
        env.model.predict(OOS_TEXT)
    )

    response = post_chat(env, OOS_TEXT)

    assert response.status_code == 200

    body = response.json()

    assert len(env.decisions) == 1

    decision = env.decisions[0]

    print(
        f"OOS predicted={label} "
        f"confidence={raw_confidence:.6f} "
        f"accepted={decision.accepted} "
        f"reason={decision.reason}"
    )

    assert decision.accepted is False, decision

    assert decision.predicted_intent == label
    assert decision.confidence == raw_confidence
    assert decision.threshold == 0.39

    assert body["intent"] == "out_of_scope"
    assert body["source"] == "out_of_scope"
    assert body["confidence"] is None
    assert body["fallback"] is False

    assert (
        "Coba tanyakan kembali dengan kata lain"
        in body["answer"]
    )

    # Catalog context is allowed, business routing is not.
    assert [
        request.url.path.rsplit("/", 1)[-1]
        for request in env.calls
    ] == ["stock-summary"]


def test_explicit_missing_guardrail_fails_closed(
    backend_setup,
    monkeypatch,
):
    env = backend_setup

    monkeypatch.setattr(
        main.app.state,
        "chat_guardrail",
        None,
        raising=False,
    )

    with TestClient(main.app) as client:
        response = client.post(
            "/chat",
            json={
                "text": STOCK_TEXT,
                "user_role": "owner",
            },
            headers=HEADERS,
        )

        assert response.status_code == 503

        assert (
            response.json()["detail"]["code"]
            == "CHAT_UNAVAILABLE"
        )

    assert not env.clients
    assert not env.calls

    assert not hasattr(
        main.app.state,
        "chat_service",
    )

    assert not hasattr(
        main.app.state,
        "intent_service",
    )


def test_authentication_does_not_run_pipeline(
    integration,
):
    env = integration

    with patch.object(
        env.model,
        "predict",
        wraps=env.model.predict,
    ) as spy:

        response = post_chat(
            env,
            STOCK_TEXT,
            headers={},
        )

        assert response.status_code == 401

        spy.assert_not_called()

    assert not env.calls
    assert not env.decisions


def test_invalid_role_does_not_run_pipeline(
    integration,
):
    env = integration

    with patch.object(
        env.model,
        "predict",
        wraps=env.model.predict,
    ) as spy:

        response = env.client.post(
            "/chat",
            json={
                "text": STOCK_TEXT,
                "user_role": "kasir",
            },
            headers=HEADERS,
        )

        assert response.status_code == 422

        spy.assert_not_called()

    assert not env.calls
    assert not env.decisions


def test_actual_runtime_shutdown_closes_backend(
    backend_setup,
):
    env = backend_setup

    with TestClient(main.app):
        assert len(env.clients) == 1
        assert not env.clients[0].is_closed
        assert main.app.state.chat_service is not None

    assert env.clients[0].is_closed
    assert not env.calls

    assert not hasattr(
        main.app.state,
        "chat_service",
    )

    assert not hasattr(
        main.app.state,
        "intent_service",
    )


# Fixed manual OOS smoke suite, defined before execution.
# This is not the official AI-09 blind evaluation.

OOS_ACCEPTANCE_CASES = (
    ("OOS-01", "Apa ibu kota Jepang?"),
    ("OOS-02", "Bagaimana cara menghitung luas segitiga?"),
    ("OOS-03", "Siapa penemu lampu pijar?"),
    ("OOS-04", "Kenapa langit berwarna biru?"),
    ("OOS-05", "Buatkan puisi tentang persahabatan."),
    ("OOS-06", "Jelaskan proses terjadinya gerhana bulan."),
    ("OOS-07", "Apa perbedaan planet dan bintang?"),
    ("OOS-08", "Bagaimana cara bermain gitar?"),
    ("OOS-09", "Apa arti kata demokrasi?"),
    ("OOS-10", "Ceritakan sejarah kerajaan Majapahit."),
)


@pytest.mark.parametrize(
    "case_id,text",
    OOS_ACCEPTANCE_CASES,
    ids=[case_id for case_id, _ in OOS_ACCEPTANCE_CASES],
)
def test_oos_http_acceptance(
    integration,
    case_id,
    text,
):
    """Reject general OOS prompts using the actual production wiring."""
    import time

    env = integration

    started = time.perf_counter()

    response = post_chat(env, text)

    elapsed_ms = (
        time.perf_counter() - started
    ) * 1000

    body = response.json()

    decision = (
        env.decisions[0]
        if len(env.decisions) == 1
        else None
    )

    print(
        f"{case_id} | "
        f"HTTP={response.status_code} | "
        f"predicted={getattr(decision, 'predicted_intent', None)} | "
        f"confidence={getattr(decision, 'confidence', None)} | "
        f"accepted={getattr(decision, 'accepted', None)} | "
        f"reason={getattr(decision, 'reason', None)} | "
        f"intent={body.get('intent')} | "
        f"source={body.get('source')} | "
        f"latency_ms={elapsed_ms:.2f}"
    )

    assert response.status_code == 200, body
    assert len(env.decisions) == 1

    assert decision.accepted is False, decision
    assert decision.threshold == 0.39

    assert body["intent"] == "out_of_scope"
    assert body["source"] == "out_of_scope"
    assert body["confidence"] is None
    assert body["fallback"] is False

    assert (
        "Coba tanyakan kembali dengan kata lain"
        in body["answer"]
    )

    # Catalog lookup is permitted.
    # No sales routing or generation is expected.
    assert [
        request.url.path.rsplit("/", 1)[-1]
        for request in env.calls
    ] == ["stock-summary"]
