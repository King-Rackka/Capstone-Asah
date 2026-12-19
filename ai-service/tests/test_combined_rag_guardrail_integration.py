"""Combined HTTP integration using real E13, C2-R4B and R3.

External backend and generation I/O are simulated.
No official evaluation dataset is used.
"""

import json
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi.testclient import TestClient

from app import config, main
from app.services import (
    chat_runtime as runtime_module,
    gemini_service,
    ollama_service,
    sop_runtime,
)
from app.services.backend_client import create_backend_client
from app.services.failover_service import FALLBACK_RESPONSE
from app.services.sop_grounding_service import DRAFT_NOTICE
from app.services.sop_service import SOP_UNAVAILABLE_ANSWER


HEADERS = {
    "Authorization": "Bearer combined-ai-test-token",
}

SOP_QUESTION = (
    "Bagaimana cara membersihkan peralatan dapur sesuai SOP?"
)

STOCK_QUESTION = "Paha atas di freezer sisa berapa?"
SALES_QUESTION = "Berapa omzet toko hari ini?"
COMPLAINT_QUESTION = (
    "Stok ayam di sistem sering berbeda dengan stok fisik."
)
OOS_QUESTION = "Apa ibu kota Jepang?"

PROMPT_SEPARATOR = "\n\nINPUT DATA JSON:\n"


def grounded_candidate(prompt):
    """Generate a synthetic extractive answer from retrieved context."""

    _, separator, payload = prompt.partition(PROMPT_SEPARATOR)

    assert separator, "Missing grounding input payload."

    data = json.loads(payload)

    assert data["context"], "Actual retrieval returned no context."
    assert len(data["context"]) <= 3

    chunk = data["context"][0]

    quote = next(
        line.strip()
        for line in chunk["text"].splitlines()
        if line.strip()
    )

    assert quote

    return json.dumps(
        {
            "status": "answered",
            "answer": quote,
            "evidence": [
                {
                    "chunk_id": chunk["chunk_id"],
                    "quote": quote,
                }
            ],
        },
        ensure_ascii=False,
    )


def unavailable_candidate():
    return json.dumps(
        {
            "status": "unavailable",
            "answer": "",
            "evidence": [],
        }
    )


def invalid_candidate():
    return json.dumps(
        {
            "status": "answered",
            "answer": "Synthetic invalid answer.",
            "evidence": [
                {
                    "chunk_id": "NONEXISTENT-SECTION",
                    "quote": "Synthetic invalid evidence.",
                }
            ],
        }
    )


def stock_payload():
    return {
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
    }


def sales_payload(request):
    return {
        "success": True,
        "data": {
            "business_date": request.url.params["date"],
            "timezone": "Asia/Jakarta",
            "total_omzet": 1250000,
            "jumlah_transaksi": 43,
        },
    }


@pytest.fixture
def combined_setup(monkeypatch):
    """Keep the production lifespan and isolate external I/O."""

    monkeypatch.setenv(
        "BACKEND_URL",
        "https://backend.test",
    )

    monkeypatch.setenv(
        "INTERNAL_SERVICE_TOKEN",
        "combined-internal-test-token",
    )

    monkeypatch.setenv(
        "INTERNAL_REQUEST_TIMEOUT_MS",
        "2000",
    )

    monkeypatch.setenv("SOP_RETRIEVER_MODE", "R3")

    monkeypatch.setattr(
        config,
        "AI_SERVICE_TOKEN",
        "combined-ai-test-token",
    )

    monkeypatch.setattr(
        runtime_module,
        "load_dotenv",
        lambda *args, **kwargs: None,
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

    backend_calls = []
    backend_clients = []
    factory_calls = []
    providers = []

    def backend_handler(request):
        assert request.method == "GET"
        backend_calls.append(request.url.path)

        assert (
            request.headers.get("Authorization")
            == "Bearer combined-internal-test-token"
        )

        if request.url.path == "/api/v1/internal/stock-summary":
            return httpx.Response(
                200,
                json=stock_payload(),
            )

        if request.url.path == "/api/v1/internal/sales-summary":
            return httpx.Response(
                200,
                json=sales_payload(request),
            )

        raise AssertionError(
            "Unexpected internal backend endpoint."
        )

    def backend_factory(*args, **kwargs):
        client = create_backend_client(
            *args,
            **kwargs,
            transport=httpx.MockTransport(backend_handler),
        )

        backend_clients.append(client)
        return client

    monkeypatch.setattr(
        runtime_module,
        "create_backend_client",
        backend_factory,
    )

    def forbidden_dense(*args, **kwargs):
        pytest.fail(
            "Default R3 must not initialize dense retrieval."
        )

    monkeypatch.setattr(
        sop_runtime.SopRetrievalService,
        "from_existing_index",
        staticmethod(forbidden_dense),
    )

    real_factory = main.build_sop_rag_provider

    async def observed_factory(*args, **kwargs):
        factory_calls.append(True)

        provider = await real_factory(*args, **kwargs)

        providers.append(provider)

        return provider

    monkeypatch.setattr(
        main,
        "build_sop_rag_provider",
        observed_factory,
    )

    async def valid_generation(prompt):
        return grounded_candidate(prompt)

    async def valid_gemini_generation(
        prompt, *, response_json_schema
    ):
        from app.services.failover_service import SOP_RESPONSE_JSON_SCHEMA

        assert response_json_schema == SOP_RESPONSE_JSON_SCHEMA
        return await valid_generation(prompt)

    async def valid_ollama_generation(
        prompt, *, response_json_schema
    ):
        from app.services.failover_service import SOP_RESPONSE_JSON_SCHEMA

        assert response_json_schema == SOP_RESPONSE_JSON_SCHEMA
        return await valid_generation(prompt)

    gemini = AsyncMock(side_effect=valid_gemini_generation)

    ollama = AsyncMock(
        side_effect=RuntimeError("Unexpected secondary provider")
    )

    monkeypatch.setattr(
        gemini_service,
        "generate_response_async",
        gemini,
    )

    monkeypatch.setattr(
        ollama_service,
        "generate_response_async",
        ollama,
    )

    return {
        "backend_calls": backend_calls,
        "backend_clients": backend_clients,
        "factory_calls": factory_calls,
        "providers": providers,
        "gemini": gemini,
        "ollama": ollama,
        "valid_generation": valid_generation,
        "valid_ollama_generation": valid_ollama_generation,
    }


def post_chat(client, text):
    response = client.post(
        "/chat",
        json={
            "text": text,
            "user_role": "owner",
        },
        headers=HEADERS,
    )

    assert response.status_code == 200, response.text

    result = response.json()

    assert isinstance(result["answer"], str)
    assert result["answer"].strip()

    return result


def assert_grounded(result):
    assert result["intent"] == "tanya_sop"
    assert result["source"] == "rag"
    assert result["fallback"] is False
    assert DRAFT_NOTICE in result["answer"]


def assert_fallback(result):
    assert result["intent"] == "tanya_sop"
    assert result["source"] == "fallback"
    assert result["fallback"] is True
    assert result["answer"] == FALLBACK_RESPONSE


def test_combined_default_rag_and_provider_reuse(combined_setup):
    """CI-01, CI-07, CI-08 and CI-09."""

    env = combined_setup

    with TestClient(main.app) as client:
        assert len(env["factory_calls"]) == 1
        assert len(env["providers"]) == 1

        env["gemini"].assert_not_awaited()
        env["ollama"].assert_not_awaited()

        for _ in range(3):
            assert_grounded(
                post_chat(client, SOP_QUESTION)
            )

        assert len(env["factory_calls"]) == 1
        assert len(env["providers"]) == 1
        assert env["gemini"].await_count == 3

        env["ollama"].assert_not_awaited()

    assert not hasattr(main.app.state, "intent_service")
    assert not hasattr(main.app.state, "chat_service")
    assert len(env["backend_clients"]) == 1
    assert env["backend_clients"][0].is_closed


def test_combined_valid_unavailable(combined_setup):
    """CI-02: Valid unavailable must not trigger failover."""

    env = combined_setup

    env["gemini"].side_effect = None
    env["gemini"].return_value = unavailable_candidate()

    with TestClient(main.app) as client:
        result = post_chat(client, SOP_QUESTION)

    assert result["intent"] == "tanya_sop"
    assert result["source"] == "rag"
    assert result["fallback"] is False
    assert result["answer"] == SOP_UNAVAILABLE_ANSWER

    env["gemini"].assert_awaited_once()
    env["ollama"].assert_not_awaited()


@pytest.mark.parametrize(
    ("question", "intent", "source"),
    [
        (STOCK_QUESTION, "cek_stok_potongan", "database"),
        (SALES_QUESTION, "cek_omzet", "database"),
        (COMPLAINT_QUESTION, "keluhan", "keluhan"),
        (OOS_QUESTION, "out_of_scope", "out_of_scope"),
    ],
)
def test_non_sop_routes_do_not_call_generation(
    combined_setup,
    question,
    intent,
    source,
):
    """CI-03 through CI-06: Preserve non-SOP routing."""

    env = combined_setup

    with TestClient(main.app) as client:
        result = post_chat(client, question)

    assert result["intent"] == intent
    assert result["source"] == source
    assert result["fallback"] is False

    stock_endpoint = "/api/v1/internal/stock-summary"
    sales_endpoint = "/api/v1/internal/sales-summary"

    if intent == "out_of_scope":
        assert result["confidence"] is None

    if intent == "cek_omzet":
        assert env["backend_calls"] == [
            stock_endpoint,
            sales_endpoint,
        ]
    else:
        assert env["backend_calls"] == [stock_endpoint]

    if intent == "cek_stok_potongan":
        assert "Paha Atas" in result["answer"]
        assert "12" in result["answer"]

    if intent == "cek_omzet":
        assert "1.250.000" in result["answer"]

    env["gemini"].assert_not_awaited()
    env["ollama"].assert_not_awaited()


def test_gemini_failure_uses_ollama(combined_setup):
    """FO-01: Primary provider failure."""

    env = combined_setup

    env["gemini"].side_effect = TimeoutError(
        "Synthetic Gemini timeout"
    )

    env["ollama"].side_effect = env["valid_ollama_generation"]

    with TestClient(main.app) as client:
        assert_grounded(
            post_chat(client, SOP_QUESTION)
        )

    env["gemini"].assert_awaited_once()
    env["ollama"].assert_awaited_once()


def test_invalid_gemini_output_uses_ollama(combined_setup):
    """FO-02: Grounding rejection triggers secondary provider."""

    env = combined_setup

    env["gemini"].side_effect = None
    env["gemini"].return_value = invalid_candidate()

    env["ollama"].side_effect = env["valid_ollama_generation"]

    with TestClient(main.app) as client:
        assert_grounded(
            post_chat(client, SOP_QUESTION)
        )

    env["gemini"].assert_awaited_once()
    env["ollama"].assert_awaited_once()


def test_both_generation_providers_fail(combined_setup):
    """FO-03: Terminal provider failure returns static fallback."""

    env = combined_setup

    env["gemini"].side_effect = RuntimeError(
        "Synthetic primary failure"
    )

    env["ollama"].side_effect = RuntimeError(
        "Synthetic secondary failure"
    )

    with TestClient(main.app) as client:
        assert_fallback(
            post_chat(client, SOP_QUESTION)
        )

    env["gemini"].assert_awaited_once()
    env["ollama"].assert_awaited_once()


def test_both_invalid_outputs_return_fallback(combined_setup):
    """FO-04: Both candidates fail actual grounding validation."""

    env = combined_setup

    for provider in (env["gemini"], env["ollama"]):
        provider.side_effect = None
        provider.return_value = invalid_candidate()

    with TestClient(main.app) as client:
        assert_fallback(
            post_chat(client, SOP_QUESTION)
        )

    env["gemini"].assert_awaited_once()
    env["ollama"].assert_awaited_once()
