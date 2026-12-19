"""HTTP acceptance for AI-06 stock and sales enhancements.

Real E13 classifier and application routing.
Simulated guardrail acceptance, RAG provider and backend.
No production backend or generation calls.
"""

from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import httpx
import pytest
from fastapi.testclient import TestClient

from app import config, main
from app.services import chat_runtime as runtime
from app.services import sales_service
from app.services.backend_client import create_backend_client
from app.services.sop_service import SopResult


HEADERS = {
    "Authorization": "Bearer dummy-ai-integration-token"
}

TODAY = date(2026, 12, 19)
YESTERDAY = date(2026, 12, 18)


def stock_item(product_id, name, location, qty):
    return {
        "product_id": product_id,
        "product_name": name,
        "kategori": "potongan_ayam",
        "location": location,
        "qty": qty,
        "unit": "potong",
        "min_stock": None,
        "is_below_min": False,
        "track_stock": True,
    }


@pytest.fixture
def integration(monkeypatch):
    monkeypatch.setattr(
        runtime, "load_dotenv", lambda **kwargs: None
    )
    monkeypatch.setenv(
        "BACKEND_URL", "https://backend.test"
    )
    monkeypatch.setenv(
        "INTERNAL_SERVICE_TOKEN",
        "dummy-internal-integration-token",
    )
    monkeypatch.setenv(
        "INTERNAL_REQUEST_TIMEOUT_MS", "2000"
    )
    monkeypatch.setattr(
        config,
        "AI_SERVICE_TOKEN",
        "dummy-ai-integration-token",
    )
    monkeypatch.setattr(
        sales_service, "wib_today", lambda now=None: TODAY
    )

    guardrail = Mock()
    guardrail.evaluate.return_value = SimpleNamespace(
        accepted=True,
        reason="integration_test_only",
    )

    provider = SimpleNamespace(
        answer=AsyncMock(
            return_value=SopResult(
                "SOP simulasi.", "rag", False
            )
        )
    )

    monkeypatch.setattr(
        main.app.state,
        "chat_guardrail",
        guardrail,
        raising=False,
    )

    monkeypatch.setattr(
        main.app.state,
        "chat_rag_provider",
        provider,
        raising=False,
    )

    calls = []
    clients = []

    def handler(request):
        calls.append(request)

        assert request.method == "GET"
        assert request.headers["Authorization"] == (
            "Bearer dummy-internal-integration-token"
        )

        path = request.url.path

        if path == "/api/v1/internal/stock-summary":
            return httpx.Response(200, json={
                "success": True,
                "data": {
                    "as_of": "2026-12-19T03:00:00Z",
                    "business_date": TODAY.isoformat(),
                    "items": [
                        stock_item(
                            "a", "Paha Atas", "freezer", 12
                        ),
                        stock_item(
                            "b", "Dada Atas", "freezer", 10
                        ),
                        stock_item(
                            "b", "Dada Atas", "etalase", 3
                        ),
                        stock_item(
                            "c", "Dada Bawah", "freezer", 6
                        ),
                    ],
                    "paket_availability": [],
                },
            })

        if path == "/api/v1/internal/sales-summary":
            requested = request.url.params["date"]

            assert requested in {
                TODAY.isoformat(),
                YESTERDAY.isoformat(),
            }

            amount = (
                1250000
                if requested == TODAY.isoformat()
                else 850000
            )

            return httpx.Response(200, json={
                "success": True,
                "data": {
                    "business_date": requested,
                    "timezone": "Asia/Jakarta",
                    "total_omzet": amount,
                    "jumlah_transaksi": 43,
                },
            })

        pytest.fail(
            f"Unexpected backend endpoint: {path}"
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
        runtime, "create_backend_client", factory
    )

    with TestClient(main.app) as client:
        assert len(clients) == 1
        assert not calls

        model = main.app.state.intent_service

        assert isinstance(model, main.IntentService)

        yield SimpleNamespace(
            client=client,
            model=model,
            guardrail=guardrail,
            provider=provider,
            calls=calls,
        )

    assert clients[0].is_closed


def post_chat(env, text):
    predicted, confidence = env.model.predict(text)

    print(
        f"\nQuestion: {text}"
        f"\nRaw intent: {predicted}"
        f"\nRaw confidence: {confidence:.6f}"
    )

    response = env.client.post(
        "/chat",
        json={
            "text": text,
            "user_role": "owner",
        },
        headers=HEADERS,
    )

    print(f"HTTP status: {response.status_code}")
    print(f"Response: {response.text}")

    assert response.status_code == 200, response.text

    env.guardrail.evaluate.assert_called_once()
    env.provider.answer.assert_not_awaited()

    return response.json()


@pytest.mark.parametrize(
    "text,expected_date,expected_amount",
    [
        (
            "duit jualan hari ini dapet berapa?",
            TODAY,
            "Rp1.250.000",
        ),
        (
            "omset kmrn brp?",
            YESTERDAY,
            "Rp850.000",
        ),
        (
            "omzet dinten ieu sabaraha?",
            TODAY,
            "Rp1.250.000",
        ),
        (
            "omzet dina iki pira?",
            TODAY,
            "Rp1.250.000",
        ),
    ],
    ids=[
        "HTTP-01-informal-sales",
        "HTTP-02-yesterday-alias",
        "HTTP-03-sundanese-sales",
        "HTTP-04-javanese-sales",
    ],
)
def test_sales_enhancement_http(
    integration,
    text,
    expected_date,
    expected_amount,
):
    env = integration
    result = post_chat(env, text)

    assert result["intent"] == "cek_omzet"
    assert result["source"] == "database"
    assert result["fallback"] is False
    assert result.get("clarification") is None
    assert expected_amount in result["answer"]

    assert [
        r.url.path.rsplit("/", 1)[-1]
        for r in env.calls
    ] == ["stock-summary", "sales-summary"]

    sales_request = env.calls[-1]

    assert sales_request.url.params["date"] == (
        expected_date.isoformat()
    )

    print(
        f"Backend requested date: "
        f"{sales_request.url.params['date']}"
    )
    print("Acceptance: PASS")


def test_stock_explanation_http(integration):
    env = integration

    result = post_chat(
        env,
        "stok dada atas masih berapa? "
        "soalnya stok fisik sama aplikasi beda.",
    )

    assert result["intent"] == "cek_stok_potongan"
    assert result["source"] == "database"
    assert result["fallback"] is False
    assert result.get("clarification") is None

    answer = result["answer"]

    assert "Dada Atas di freezer tersisa 10 potong" in answer
    assert "Dada Atas di etalase tersisa 3 potong" in answer
    assert "Dada Bawah" not in answer
    assert "Paha Atas" not in answer
    assert "belum terdaftar" not in answer
    assert "aplikasi beda" not in answer.casefold()

    assert [
        r.url.path.rsplit("/", 1)[-1]
        for r in env.calls
    ] == ["stock-summary"]

    print("Acceptance: PASS")


@pytest.mark.parametrize(
    "text,expected_amount",
    [
        ("berapa omzet hari ini?", "Rp1.250.000"),
        ("berapa omzet kemarin?", "Rp850.000"),
    ],
)
def test_existing_sales_http(integration, text, expected_amount):
    result = post_chat(integration, text)

    assert result["intent"] == "cek_omzet"
    assert result["source"] == "database"
    assert result["fallback"] is False
    assert expected_amount in result["answer"]


def test_existing_stock_http(integration):
    result = post_chat(
        integration,
        "stok paha atas di freezer berapa?",
    )

    assert result["intent"] == "cek_stok_potongan"
    assert result["source"] == "database"
    assert result["fallback"] is False
    assert "Paha Atas di freezer tersisa 12 potong" in (
        result["answer"]
    )


def test_simulated_oos_still_rejected(integration):
    env = integration

    env.guardrail.evaluate.return_value = SimpleNamespace(
        accepted=False,
        reason="test_only_rejection",
    )

    result = post_chat(
        env, "Siapa penulis novel ini?"
    )

    assert result["intent"] == "out_of_scope"
    assert result["source"] == "out_of_scope"
    assert result["confidence"] is None
    assert result["fallback"] is False

    assert [
        r.url.path.rsplit("/", 1)[-1]
        for r in env.calls
    ] == ["stock-summary"]
