"""AI-06 composition tests: real service interfaces, simulated dependencies."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import httpx
import pytest

from app.schemas.chat import ChatRequest
from app.services.backend_client import create_backend_client
from app.services.chat_service import ChatRoutingUnavailable, ChatService
from app.services.classification_service import ClassificationService
from app.services.sales_service import SalesDataUnavailable, PERIOD_UNSUPPORTED
from app.services.sop_service import SopResult, SopService, SOP_UNAVAILABLE_ANSWER
from app.services.static_response_service import COMPLAINT_ANSWER, OUT_OF_SCOPE_ANSWER
from app.services.stock_service import StockDataUnavailable


@pytest.fixture
def stock_payload():
    return {"success": True, "data": {
        "as_of": "2026-12-10T03:00:00Z", "business_date": "2026-12-10",
        "items": [{
            "product_id": "a", "product_name": "Paha Atas", "kategori": "potongan_ayam",
            "location": "freezer", "qty": 12, "unit": "potong", "min_stock": None,
            "is_below_min": False, "track_stock": True,
        }], "paket_availability": [],
    }}


async def run_chat(payload, text, predicted, *, accepted=True, confidence=0.980123,
                   stock_status=200, sales_status=200, sop_result=None,
                   sop_error=None, stock_error=None, sales_date=None):
    calls = []

    def handler(request):
        assert request.headers["Authorization"] == "Bearer dummy-internal-token"
        assert request.method == "GET"
        calls.append(request)
        if request.url.path == "/api/v1/internal/stock-summary":
            if stock_error is not None:
                raise stock_error
            return httpx.Response(stock_status, json=payload)
        assert request.url.path == "/api/v1/internal/sales-summary"
        return httpx.Response(sales_status, json={"success": True, "data": {
            "business_date": sales_date or request.url.params["date"],
            "timezone": "Asia/Jakarta", "total_omzet": 1250000, "jumlah_transaksi": 43,
        }})

    classifier = Mock()
    classifier.predict.return_value = (predicted, confidence)
    guardrail = Mock()
    guardrail.evaluate.return_value = SimpleNamespace(accepted=accepted, reason="simulated_decision")
    provider = SimpleNamespace(answer=AsyncMock(return_value=sop_result, side_effect=sop_error))
    async with create_backend_client("https://backend.test", "dummy-internal-token",
                                     transport=httpx.MockTransport(handler)) as client:
        service = ChatService(ClassificationService(classifier, guardrail), SopService(provider), client)
        request = ChatRequest(text=text, user_role="owner")
        try:
            result = await service.answer(request)
        except Exception as exc:
            result = exc
    classifier.predict.assert_called_once_with(text.strip())
    guardrail.evaluate.assert_called_once()
    assert guardrail.evaluate.call_args.kwargs["confidence"] == confidence
    return result, calls, guardrail, provider


@pytest.mark.parametrize("text,expected", [
    ("Paha atas di freezer sisa berapa?", "Paha Atas di freezer tersisa 12 potong."),
    ("stok pahas di freezer", "Paha Atas di freezer tersisa 12 potong."),
    ("stok minyak goreng", "Produk itu belum terdaftar di sistem"),
])
def test_stock_routing(stock_payload, text, expected):
    result, calls, guardrail, provider = asyncio.run(run_chat(stock_payload, text, "cek_stok_potongan"))
    assert result.intent == "cek_stok_potongan"
    assert expected in result.answer
    assert result.source == "database" and result.fallback is False
    assert result.confidence == 0.9801
    assert len(calls) == 1
    assert guardrail.evaluate.call_args.kwargs["product_names"] == ["paha atas"]
    provider.answer.assert_not_awaited()


def test_sales_routing(stock_payload):
    result, calls, _, provider = asyncio.run(run_chat(stock_payload, "omzet 2024-11-25", "cek_omzet"))
    assert result.intent == "cek_omzet" and result.source == "database"
    assert result.fallback is False
    assert "Rp1.250.000" in result.answer and "43 transaksi" in result.answer
    assert len(calls) == 2 and calls[1].url.params["date"] == "2024-11-25"
    provider.answer.assert_not_awaited()


def test_unsupported_sales_period(stock_payload):
    result, calls, _, provider = asyncio.run(run_chat(stock_payload, "omzet minggu ini", "cek_omzet"))
    assert result.answer == PERIOD_UNSUPPORTED
    assert result.intent == "cek_omzet" and result.source == "database"
    assert len(calls) == 1  # catalog only, no sales request
    provider.answer.assert_not_awaited()


@pytest.mark.parametrize("sop,expected,source,fallback", [
    (SopResult("Gunakan SOP toko.", "rag", False), "Gunakan SOP toko.", "rag", False),
    (SopResult("Jawaban cadangan.", "fallback", True), "Jawaban cadangan.", "fallback", True),
    (None, SOP_UNAVAILABLE_ANSWER, "rag", False),
])
def test_sop_routing(stock_payload, sop, expected, source, fallback):
    result, calls, _, provider = asyncio.run(run_chat(stock_payload, "cara cuci alat?", "tanya_sop", sop_result=sop))
    assert result.intent == "tanya_sop" and result.answer == expected
    assert result.source == source and result.fallback is fallback
    provider.answer.assert_awaited_once_with("cara cuci alat?")
    assert len(calls) == 1


def test_complaint_routing(stock_payload):
    result, calls, _, provider = asyncio.run(run_chat(stock_payload, "stok sering selisih", "keluhan"))
    assert result.intent == result.source == "keluhan"
    assert result.answer == COMPLAINT_ANSWER and result.fallback is False
    assert len(calls) == 1
    provider.answer.assert_not_awaited()


@pytest.mark.parametrize("predicted", ["cek_stok_potongan", "cek_omzet", "tanya_sop", "keluhan"])
def test_rejected_guardrail_routes_only_to_oos(stock_payload, predicted):
    result, calls, _, provider = asyncio.run(run_chat(stock_payload, "pertanyaan di luar toko", predicted,
                                                       accepted=False, confidence=0.38996))
    assert result.intent == result.source == "out_of_scope"
    assert result.answer == OUT_OF_SCOPE_ANSWER and result.fallback is False
    assert result.confidence is None
    assert len(calls) == 1
    provider.answer.assert_not_awaited()


@pytest.mark.parametrize("stock_status", [200, 503])
def test_unavailable_guardrail_is_not_oos(stock_payload, stock_status):
    result, calls, guardrail, provider = asyncio.run(run_chat(stock_payload, "stok produk", "cek_stok_potongan",
                                                                accepted=None, stock_status=stock_status))
    assert isinstance(result, ChatRoutingUnavailable)
    assert guardrail.evaluate.call_args.kwargs["product_names"] == (["paha atas"] if stock_status == 200 else None)
    assert len(calls) == 1
    provider.answer.assert_not_awaited()


@pytest.mark.parametrize("status", [401, 500, 503])
def test_accepted_stock_requires_snapshot(stock_payload, status):
    result, calls, guardrail, provider = asyncio.run(run_chat(stock_payload, "stok paha atas", "cek_stok_potongan",
                                                                stock_status=status))
    assert isinstance(result, StockDataUnavailable)
    assert guardrail.evaluate.call_args.kwargs["product_names"] is None
    assert len(calls) == 1
    provider.answer.assert_not_awaited()


@pytest.mark.parametrize("predicted,text", [("keluhan", "stok selisih"), ("tanya_sop", "cara bersihkan alat"),
                                              ("cek_omzet", "omzet 2024-11-25")])
def test_nonstock_can_proceed_if_guardrail_explicitly_accepts(stock_payload, predicted, text):
    result, calls, guardrail, _ = asyncio.run(run_chat(stock_payload, text, predicted, stock_status=503))
    assert result.intent == predicted
    assert guardrail.evaluate.call_args.kwargs["product_names"] is None
    assert len(calls) == (2 if predicted == "cek_omzet" else 1)


def test_explicit_rejection_with_missing_catalog(stock_payload):
    result, calls, guardrail, provider = asyncio.run(run_chat(stock_payload, "cuaca?", "keluhan", accepted=False, stock_status=503))
    assert result.intent == "out_of_scope"
    assert result.confidence is None
    assert guardrail.evaluate.call_args.kwargs["product_names"] is None
    assert len(calls) == 1
    provider.answer.assert_not_awaited()


def test_empty_catalog_is_not_missing(stock_payload):
    stock_payload["data"]["items"] = []
    result, calls, guardrail, _ = asyncio.run(run_chat(stock_payload, "stok minyak goreng", "cek_stok_potongan"))
    assert result.intent == "cek_stok_potongan"
    assert guardrail.evaluate.call_args.kwargs["product_names"] == []
    assert len(calls) == 1


@pytest.mark.parametrize("status,wrong_date", [(500, None), (503, None), (200, "2024-11-24")])
def test_sales_error_not_fabricated(stock_payload, status, wrong_date):
    result, calls, _, provider = asyncio.run(run_chat(stock_payload, "omzet 2024-11-25", "cek_omzet",
                                                       sales_status=status, sales_date=wrong_date))
    assert isinstance(result, SalesDataUnavailable)
    assert len(calls) == 2
    provider.answer.assert_not_awaited()


def test_sop_error_propagates(stock_payload):
    result, calls, _, provider = asyncio.run(run_chat(stock_payload, "cara cuci alat", "tanya_sop", sop_error=RuntimeError("provider error")))
    assert isinstance(result, RuntimeError) and str(result) == "provider error"
    assert len(calls) == 1
    provider.answer.assert_awaited_once()


def test_cancellation_propagates():
    async def scenario():
        entered = asyncio.Event()
        async def handler(request):
            entered.set()
            await asyncio.Event().wait()
        classifier = Mock()
        async with create_backend_client("https://backend.test", "dummy-internal-token",
                                         transport=httpx.MockTransport(handler)) as client:
            service = ChatService(classifier, SopService(), client)
            task = asyncio.create_task(service.answer(ChatRequest(text="stok", user_role="owner")))
            await asyncio.wait_for(entered.wait(), timeout=1)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        classifier.classify.assert_not_called()
    asyncio.run(scenario())

# ============================================================
# AI-06 — F47-04: Partial Stock Snapshot Integration Tests
# ============================================================


@pytest.fixture
def f47_04_chat_payload(stock_payload):
    """Valid chicken stock and inconsistent Nugget balances."""

    stock_payload["data"]["items"].extend([
        {
            "product_id": "b",
            "product_name": "Nugget",
            "kategori": "lainnya",
            "location": "gudang",
            "qty": 7,
            "unit": "porsi",
            "min_stock": None,
            "is_below_min": False,
            "track_stock": True,
        },
        {
            "product_id": "b",
            "product_name": "Nugget",
            "kategori": "lainnya",
            "location": "freezer",
            "qty": 5,
            "unit": "porsi",
            "min_stock": None,
            "is_below_min": False,
            "track_stock": True,
        },
    ])

    return stock_payload


def test_f47_04_valid_stock_routing(
    f47_04_chat_payload,
):
    result, calls, guardrail, provider = asyncio.run(
        run_chat(
            f47_04_chat_payload,
            "stok paha atas di freezer",
            "cek_stok_potongan",
        )
    )

    assert result.intent == "cek_stok_potongan"
    assert result.source == "database"
    assert result.fallback is False

    assert result.answer == (
        "Paha Atas di freezer tersisa 12 potong."
    )

    assert result.confidence == 0.9801

    assert len(calls) == 1

    assert set(
        guardrail.evaluate.call_args.kwargs["product_names"]
    ) == {
        "paha atas",
        "nugget",
    }

    provider.answer.assert_not_awaited()


def test_f47_04_invalid_stock_routing(
    f47_04_chat_payload,
):
    result, calls, guardrail, provider = asyncio.run(
        run_chat(
            f47_04_chat_payload,
            "stok nugget",
            "cek_stok_potongan",
        )
    )

    assert result.intent == "cek_stok_potongan"
    assert result.source == "database"
    assert result.fallback is False

    assert "Data stok Nugget belum tersedia" in result.answer

    assert "tersisa 7 porsi" not in result.answer
    assert "tersisa 5 porsi" not in result.answer
    assert "tersisa 0" not in result.answer
    assert "belum terdaftar" not in result.answer

    assert len(calls) == 1

    assert set(
        guardrail.evaluate.call_args.kwargs["product_names"]
    ) == {
        "paha atas",
        "nugget",
    }

    provider.answer.assert_not_awaited()


def test_f47_04_complaint_preserves_catalog_context(
    f47_04_chat_payload,
):
    result, calls, guardrail, provider = asyncio.run(
        run_chat(
            f47_04_chat_payload,
            "stok nugget di sistem sering selisih",
            "keluhan",
        )
    )

    assert result.intent == "keluhan"
    assert result.source == "keluhan"
    assert result.fallback is False
    assert result.answer == COMPLAINT_ANSWER

    # Stock inconsistencies must not remove valid catalog
    # identities needed by the guardrail.
    assert set(
        guardrail.evaluate.call_args.kwargs["product_names"]
    ) == {
        "paha atas",
        "nugget",
    }

    assert len(calls) == 1

    provider.answer.assert_not_awaited()

# ============================================================
# AI-06 — IR47-14: Chat Sales Scope Integration
# ============================================================


@pytest.mark.parametrize(
    "question",
    [
        "omzet paha atas hari ini",
        "omzet pembayaran tunai hari ini",
        "omzet pembayaran QRIS kemarin",
        "omzet khusus minuman hari ini",
    ],
    ids=[
        "product_scope",
        "cash_payment_scope",
        "qris_payment_scope",
        "category_scope",
    ],
)
def test_ir47_14_chat_unsupported_sales_scope(
    stock_payload,
    question,
):
    """Preserve sales routing while preventing incorrect sales fetches."""

    result, calls, guardrail, provider = asyncio.run(
        run_chat(
            stock_payload,
            question,
            "cek_omzet",
        )
    )

    assert result.intent == "cek_omzet"
    assert result.source == "database"
    assert result.fallback is False

    assert result.answer == (
        "Saat ini omzet hanya dapat ditampilkan sebagai total "
        "seluruh penjualan per tanggal, belum dapat difilter "
        "berdasarkan produk, kategori, atau metode pembayaran."
    )

    assert "Rp1.250.000" not in result.answer
    assert "43 transaksi" not in result.answer

    # Only the catalog request is allowed.
    assert len(calls) == 1

    assert calls[0].method == "GET"

    assert (
        calls[0].url.path
        == "/api/v1/internal/stock-summary"
    )

    assert all(
        request.url.path != "/api/v1/internal/sales-summary"
        for request in calls
    )

    guardrail.evaluate.assert_called_once()
    provider.answer.assert_not_awaited()

# ============================================================
# AI-06 — F47-02: HTTP Generation Failure Integration
# ============================================================


@pytest.mark.parametrize(
    "mode, expected_status, expected_source, expected_fallback",
    [
        ("terminal_timeout", 200, "fallback", True),
        ("deadline_exhausted", 200, "fallback", True),
        ("provider_fallback", 200, "fallback", True),
        ("rag_success", 200, "rag", False),
        ("information_not_found", 200, "rag", False),
        ("runtime_error", 500, None, None),
        ("type_error", 500, None, None),
        ("value_error", 500, None, None),
    ],
    ids=[
        "terminal_timeout",
        "deadline_exhausted",
        "valid_provider_fallback",
        "successful_rag",
        "information_not_found",
        "unexpected_runtime_error",
        "unexpected_type_error",
        "unexpected_value_error",
    ],
)
def test_f47_02_http_generation_failure_handling(
    stock_payload,
    monkeypatch,
    mode,
    expected_status,
    expected_source,
    expected_fallback,
):
    """Verify SOP failure behavior through the real chat router."""

    from fastapi import FastAPI

    from app.routers.chat import router
    from app.security import require_service_token
    from app.services import sop_service as sop_module

    question = "Bagaimana prosedur membersihkan alat dapur?"

    fallback_answer = (
        "Maaf, layanan SOP sedang mengalami gangguan. "
        "Silakan coba kembali beberapa saat lagi."
    )

    private_error = "Simulated private provider error"

    calls = []
    provider_cancelled = False

    def handler(request):
        calls.append(request)

        assert request.method == "GET"

        assert (
            request.url.path
            == "/api/v1/internal/stock-summary"
        )

        assert (
            request.headers["Authorization"]
            == "Bearer dummy-internal-token"
        )

        return httpx.Response(
            200,
            json=stock_payload,
        )

    async def provider_answer(text):
        nonlocal provider_cancelled

        if mode == "terminal_timeout":
            raise TimeoutError(private_error)

        if mode == "deadline_exhausted":
            try:
                await asyncio.Event().wait()

            except asyncio.CancelledError:
                provider_cancelled = True
                raise

        if mode == "provider_fallback":
            return SopResult(
                answer="Jawaban cadangan dari provider.",
                source="fallback",
                fallback=True,
            )

        if mode == "information_not_found":
            return None

        if mode == "runtime_error":
            raise RuntimeError(private_error)

        if mode == "type_error":
            raise TypeError(private_error)

        if mode == "value_error":
            raise ValueError(private_error)

        return SopResult(
            answer="Jawaban SOP berdasarkan dokumen simulasi.",
            source="rag",
            fallback=False,
        )

    if mode == "deadline_exhausted":
        monkeypatch.setattr(
            sop_module,
            "SOP_GENERATION_BUDGET_SECONDS",
            0.01,
        )

    classifier = Mock()

    classifier.predict.return_value = (
        "tanya_sop",
        0.980123,
    )

    guardrail = Mock()

    guardrail.evaluate.return_value = SimpleNamespace(
        accepted=True,
        reason="simulated_decision",
    )

    provider = SimpleNamespace(
        answer=AsyncMock(
            side_effect=provider_answer
        )
    )

    async def run():

        app = FastAPI()
        app.include_router(router)

        # Authentication is isolated for this integration test.
        # Existing authentication tests remain unchanged.
        app.dependency_overrides[
            require_service_token
        ] = lambda: None

        async with create_backend_client(
            "https://backend.test",
            "dummy-internal-token",
            transport=httpx.MockTransport(handler),
        ) as backend_client:

            app.state.chat_service = ChatService(
                ClassificationService(
                    classifier,
                    guardrail,
                ),
                SopService(provider),
                backend_client,
            )

            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(
                    app=app,
                    raise_app_exceptions=False,
                ),
                base_url="http://testserver",
            ) as client:

                response = await client.post(
                    "/chat",
                    json={
                        "text": question,
                        "user_role": "owner",
                    },
                )

        assert response.status_code == expected_status

        # Internal exception details must not reach the client.
        assert private_error not in response.text

        if expected_status == 200:

            body = response.json()

            assert set(body) == {
                "intent",
                "confidence",
                "answer",
                "source",
                "fallback",
            }

            assert body["intent"] == "tanya_sop"
            assert body["confidence"] == 0.9801
            assert body["source"] == expected_source
            assert body["fallback"] is expected_fallback

            expected_answers = {
                "terminal_timeout": fallback_answer,
                "deadline_exhausted": fallback_answer,
                "provider_fallback": (
                    "Jawaban cadangan dari provider."
                ),
                "rag_success": (
                    "Jawaban SOP berdasarkan dokumen simulasi."
                ),
                "information_not_found": (
                    SOP_UNAVAILABLE_ANSWER
                ),
            }

            assert (
                body["answer"]
                == expected_answers[mode]
            )

        else:
            assert response.status_code == 500

        # The request may fetch the product catalog,
        # but must not fetch sales data.
        assert len(calls) == 1

        assert (
            calls[0].url.path
            == "/api/v1/internal/stock-summary"
        )

        classifier.predict.assert_called_once_with(
            question
        )

        guardrail.evaluate.assert_called_once_with(
            text=question,
            predicted_intent="tanya_sop",
            confidence=0.980123,
            product_names=["paha atas"],
        )

        provider.answer.assert_awaited_once_with(
            question
        )

        if mode == "deadline_exhausted":
            assert provider_cancelled is True

    asyncio.run(run())




# ============================================================
# AI-06 - F47-07: Chat Sales Scope Integration Tests
# ============================================================


@pytest.mark.parametrize(
    "question, catalog_available, expected_date, expected_kind",
    [
        (
            "berapa omzet pada tanggal 5 desember",
            True,
            "2026-12-05",
            "supported",
        ),
        (
            "sudah berapa omzet hari ini",
            True,
            "2026-12-14",
            "supported",
        ),
        (
            "omzet kemarin gimana",
            True,
            "2026-12-13",
            "supported",
        ),
        (
            "berapa omzet yang masuk hari ini",
            True,
            "2026-12-14",
            "supported",
        ),
        (
            "total omzet seluruh produk hari ini",
            True,
            "2026-12-14",
            "supported",
        ),
        (
            "berapa omzet Kopi Susu Aren hari ini",
            True,
            None,
            "unsupported",
        ),
        (
            "berapa omzet yang masuk dari QRIS hari ini",
            True,
            None,
            "unsupported",
        ),
        (
            "berapa omzet Go Food hari ini",
            True,
            None,
            "unsupported",
        ),
        (
            "berapa omzet rekonsiliasi hari ini",
            True,
            None,
            "neutral",
        ),
        (
            "berapa omzet Kopi Susu Aren hari ini",
            False,
            None,
            "neutral",
        ),
        (
            "berapa omzet yang masuk hari ini",
            False,
            "2026-12-14",
            "supported",
        ),
        (
            "berapa omzet QRIS sebelum kemarin",
            True,
            None,
            "period_unsupported",
        ),
    ],
    ids=[
        "explicit_date_with_preposition",
        "today_temporal_particle",
        "informal_yesterday",
        "revenue_expression",
        "all_products",
        "dynamic_catalog_product",
        "qris_filter",
        "channel_filter",
        "unknown_scope",
        "unknown_product_catalog_unavailable",
        "aggregate_catalog_unavailable",
        "date_validation_priority",
    ],
)
def test_f47_07_chat_sales_scope_integration(
    stock_payload,
    monkeypatch,
    question,
    catalog_available,
    expected_date,
    expected_kind,
):
    """Verify F47-07 scope behavior through real ChatService."""

    from datetime import date
    from app.services import sales_service

    # Freeze business date for deterministic test results.
    monkeypatch.setattr(
        sales_service,
        "wib_today",
        lambda: date(2026, 12, 14),
    )

    # Add a dynamic product that is not a hard-coded filter.
    stock_payload["data"]["items"].append(
        {
            "product_id": "dynamic-coffee",
            "product_name": "Kopi Susu Aren",
            "kategori": "lainnya",
            "location": "gudang",
            "qty": 10,
            "unit": "porsi",
            "min_stock": None,
            "is_below_min": False,
            "track_stock": True,
        }
    )

    result, calls, guardrail, provider = asyncio.run(
        run_chat(
            stock_payload,
            question,
            "cek_omzet",
            stock_status=200 if catalog_available else 503,
        )
    )

    assert not isinstance(result, Exception)

    assert result.intent == "cek_omzet"
    assert result.source == "database"
    assert result.fallback is False
    assert result.confidence == 0.9801

    # The existing stock snapshot must be reused.
    stock_calls = [
        request
        for request in calls
        if request.url.path
        == "/api/v1/internal/stock-summary"
    ]

    sales_calls = [
        request
        for request in calls
        if request.url.path
        == "/api/v1/internal/sales-summary"
    ]

    assert len(stock_calls) == 1

    assert all(
        request.method == "GET"
        for request in calls
    )

    assert all(
        request.headers["Authorization"]
        == "Bearer dummy-internal-token"
        for request in calls
    )

    guardrail.evaluate.assert_called_once()

    if catalog_available:
        assert set(
            guardrail.evaluate.call_args.kwargs[
                "product_names"
            ]
        ) == {
            "paha atas",
            "kopi susu aren",
        }
    else:
        assert (
            guardrail.evaluate.call_args.kwargs[
                "product_names"
            ]
            is None
        )

    if expected_kind == "supported":

        assert len(calls) == 2
        assert len(sales_calls) == 1

        assert dict(
            sales_calls[0].url.params
        ) == {
            "date": expected_date,
        }

        assert result.answer == (
            f"Omzet pada tanggal {expected_date} "
            "(WIB) adalah Rp1.250.000 "
            "dengan 43 transaksi."
        )

    else:

        assert len(calls) == 1
        assert sales_calls == []

        assert "Rp1.250.000" not in result.answer
        assert "43 transaksi" not in result.answer

        if expected_kind == "unsupported":

            assert result.answer == (
                "Saat ini omzet hanya dapat ditampilkan "
                "sebagai total seluruh penjualan per tanggal, "
                "belum dapat difilter berdasarkan produk, "
                "kategori, atau metode pembayaran."
            )

        elif expected_kind == "neutral":

            assert result.answer == (
                "Cakupan omzet yang dimaksud belum jelas. "
                "Silakan tanyakan total omzet toko untuk hari ini, "
                "kemarin, atau satu tanggal tertentu."
            )

        elif expected_kind == "period_unsupported":

            assert result.answer == PERIOD_UNSUPPORTED

        else:

            pytest.fail("Unknown expected response kind")

    # Sales routing must not invoke SOP generation.
    provider.answer.assert_not_awaited()
