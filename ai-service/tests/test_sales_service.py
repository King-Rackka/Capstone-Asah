"""Daily sales routing tests with synthetic data and mocked HTTP only."""

import asyncio
from datetime import date, datetime, timezone
from decimal import Decimal

import httpx
import pytest

from app.services.backend_client import create_backend_client
from app.services.sales_service import (
    DATE_UNCLEAR, PERIOD_UNSUPPORTED, SalesDataUnavailable,
    answer_sales, build_sales_answer, fetch_sales_summary, format_rupiah,
    parse_sales_summary, resolve_sales_period, wib_today,
)

TODAY = date(2026, 12, 10)


def payload(day=TODAY, amount=1250000, count=43):
    return {"success": True, "data": {
        "business_date": day.isoformat(), "timezone": "Asia/Jakarta",
        "total_omzet": amount, "jumlah_transaksi": count,
    }}


@pytest.mark.parametrize("text,expected", [
    ("Berapa omzet?", TODAY),
    ("Omzet penjualan hari ini", TODAY),
    ("OMSET KEMARIN BERAPA?", date(2026, 12, 9)),
    ("omzet kemaren", date(2026, 12, 9)),
    ("omzet periode hari ini", TODAY),
    ("cek omzet tanggal 20 November", date(2026, 11, 20)),
    ("omzet 22 November 2026", date(2026, 11, 22)),
    ("omzet 2026-11-25", date(2026, 11, 25)),
    ("omzet 25/11/2026", date(2026, 11, 25)),
    ("omzet 25-11-2026", date(2026, 11, 25)),
    ("total transaksi penjualan hari ini berapa?", TODAY),
    ("omzet 29 februari 2024", date(2024, 2, 29)),
    ("  cek   omzet tanggal 1 Desember  ", date(2026, 12, 1)),
])
def test_supported_periods(text, expected):
    result = resolve_sales_period(text, today=TODAY)
    assert result.business_date == expected
    assert result.answer is None


@pytest.mark.parametrize("text", [
    "omzet minggu ini", "omzet bulan lalu", "omzet mingguan",
    "omzet bulanan", "omzet 7 hari terakhir", "omzet tahun ini",
    "omzet dari 1 Desember sampai 5 Desember", "omzet hari ini dan kemarin",
    "omzet 2026-12-01 dan 2026-12-02", "omzet pagi ini",
    "omzet sejak kemarin", "omzet besok", "omzet hari senin",
])
def test_unsupported_period(text):
    result = resolve_sales_period(text, today=TODAY)
    assert result.business_date is None
    assert result.answer == PERIOD_UNSUPPORTED


@pytest.mark.parametrize("text", [
    "omzet tanggal 31 November", "omzet 29 Februari 2026", "omzet tanggal 20",
    "omzet 2026-13-01", "omzet 20/11", "omzet 25/11-2026",
    "omzet tanggal 20 Nopember", "omzet November", "omzet 20", "omzet tanggal 2026-12-01-02",
])
def test_invalid_date(text):
    result = resolve_sales_period(text, today=TODAY)
    assert result.business_date is None
    assert result.answer == DATE_UNCLEAR


def test_future_date():
    result = resolve_sales_period("omzet 2026-12-11", today=TODAY)
    assert result.business_date is None
    assert "belum terjadi" in result.answer


def test_yesterday_across_new_year():
    assert resolve_sales_period("kemarin", today=date(2027, 1, 1)).business_date == date(2026, 12, 31)


def test_wib_boundary():
    assert wib_today(datetime(2026, 12, 9, 16, 59, tzinfo=timezone.utc)) == date(2026, 12, 9)
    assert wib_today(datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc)) == TODAY


@pytest.mark.parametrize("amount,expected", [(Decimal("1250000"), "Rp1.250.000"), (Decimal("0"), "Rp0"), (Decimal("1234.56"), "Rp1.234,56"), (Decimal("1234.50"), "Rp1.234,5")])
def test_exact_currency(amount, expected):
    assert format_rupiah(amount) == expected


def test_valid_answer():
    assert build_sales_answer(parse_sales_summary(payload(), TODAY)) == "Omzet pada tanggal 2026-12-10 (WIB) adalah Rp1.250.000 dengan 43 transaksi."


def test_zero_transactions():
    answer = build_sales_answer(parse_sales_summary(payload(amount=0, count=0), TODAY))
    assert "Rp0 dengan 0 transaksi" in answer


@pytest.mark.parametrize("field,value", [
    ("business_date", "2026-12-09"), ("timezone", "UTC"),
    ("total_omzet", -1), ("total_omzet", True), ("total_omzet", "1250000"),
    ("total_omzet", None), ("total_omzet", float("nan")), ("total_omzet", float("inf")),
    ("jumlah_transaksi", -1), ("jumlah_transaksi", True), ("jumlah_transaksi", 43.5),
    ("jumlah_transaksi", "43"), ("jumlah_transaksi", 0),
])
def test_invalid_sales_fields(field, value):
    data = payload()
    data["data"][field] = value
    with pytest.raises(SalesDataUnavailable):
        parse_sales_summary(data, TODAY)


@pytest.mark.parametrize("data", [None, {}, {"success": False}, {"success": True, "data": []}, {"success": True, "data": {}}])
def test_invalid_envelope(data):
    with pytest.raises(SalesDataUnavailable):
        parse_sales_summary(data, TODAY)


def test_single_http_request_and_token():
    calls = []
    async def handler(request):
        calls.append(request)
        return httpx.Response(200, json=payload(date(2026, 12, 9)))
    async def run():
        async with create_backend_client("https://backend.example", "dummy-token", transport=httpx.MockTransport(handler)) as client:
            answer = await answer_sales("omzet kemarin", client, today=TODAY)
        assert "2026-12-09" in answer
    asyncio.run(run())
    assert len(calls) == 1
    assert calls[0].url.path == "/api/v1/internal/sales-summary"
    assert dict(calls[0].url.params) == {"date": "2026-12-09"}
    assert calls[0].headers["Authorization"] == "Bearer dummy-token"


@pytest.mark.parametrize("question", ["omzet minggu ini", "omzet tanggal 31 November", "omzet 2026-12-11"])
def test_no_backend_call_for_unsupported_period(question):
    async def handler(request):
        pytest.fail("Unexpected backend request")
    async def run():
        async with create_backend_client("https://backend.example", "dummy", transport=httpx.MockTransport(handler)) as client:
            assert await answer_sales(question, client, today=TODAY)
    asyncio.run(run())


@pytest.mark.parametrize("status", [401, 403, 404, 500, 503])
def test_http_errors_no_retry(status):
    calls = []
    async def handler(request):
        calls.append(request)
        return httpx.Response(status)
    async def run():
        async with create_backend_client("https://backend.example", "dummy", transport=httpx.MockTransport(handler)) as client:
            with pytest.raises(SalesDataUnavailable):
                await fetch_sales_summary(client, TODAY)
    asyncio.run(run())
    assert len(calls) == 1


@pytest.mark.parametrize("failure", ["timeout", "connection", "malformed_json", "wrong_date"])
def test_backend_failures_no_retry(failure):
    calls = []
    async def handler(request):
        calls.append(request)
        if failure == "timeout":
            raise httpx.ReadTimeout("mock timeout", request=request)
        if failure == "connection":
            raise httpx.ConnectError("mock connection failure", request=request)
        if failure == "malformed_json":
            return httpx.Response(200, content=b"not json")
        return httpx.Response(200, json=payload(date(2026, 12, 9)))
    async def run():
        async with create_backend_client("https://backend.example", "dummy", transport=httpx.MockTransport(handler)) as client:
            with pytest.raises(SalesDataUnavailable):
                await fetch_sales_summary(client, TODAY)
    asyncio.run(run())
    assert len(calls) == 1


def test_application_deadline():
    calls = []
    async def handler(request):
        calls.append(request)
        await asyncio.sleep(10)
    async def run():
        async with create_backend_client("https://backend.example", "dummy", transport=httpx.MockTransport(handler)) as client:
            with pytest.raises(SalesDataUnavailable) as exc:
                await asyncio.wait_for(fetch_sales_summary(client, TODAY), timeout=4)
            assert isinstance(exc.value.__cause__, TimeoutError)
    asyncio.run(run())
    assert len(calls) == 1


def test_cancellation_propagates():
    async def run():
        started = asyncio.Event()
        async def handler(request):
            started.set()
            await asyncio.sleep(10)
        async with create_backend_client("https://backend.example", "dummy", transport=httpx.MockTransport(handler)) as client:
            task = asyncio.create_task(fetch_sales_summary(client, TODAY))
            await asyncio.wait_for(started.wait(), timeout=1)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
    asyncio.run(run())


def test_decimal_json_exact():
    async def handler(request):
        return httpx.Response(200, content=b'{"success":true,"data":{"business_date":"2026-12-10","timezone":"Asia/Jakarta","total_omzet":1234.56,"jumlah_transaksi":1}}')
    async def run():
        async with create_backend_client("https://backend.example", "dummy", transport=httpx.MockTransport(handler)) as client:
            assert (await fetch_sales_summary(client, TODAY)).total_omzet == Decimal("1234.56")
    asyncio.run(run())

# ============================================================
# AI-06 — IR47-12/13: Sales Date Resolution Regression Tests
# ============================================================


@pytest.mark.parametrize(
    "question",
    [
        "omzet dua hari sebelumnya",
        "omzet hari sebelumnya",
        "omzet sebelum kemarin",
        "omzet sebelum hari ini",
    ],
    ids=[
        "ir47_12_two_days_before",
        "ir47_12_previous_day",
        "ir47_13_before_yesterday",
        "ir47_13_before_today",
    ],
)
def test_ir47_12_13_unsupported_date_resolution(
    question,
):
    """Reject unsupported dates instead of selecting a wrong date."""

    result = resolve_sales_period(
        question,
        today=date(2026, 12, 11),
    )

    assert result.business_date is None
    assert result.answer == PERIOD_UNSUPPORTED


@pytest.mark.parametrize(
    "question",
    [
        "omzet dua hari sebelumnya",
        "omzet hari sebelumnya",
        "omzet sebelum kemarin",
        "omzet sebelum hari ini",
    ],
    ids=[
        "ir47_12_two_days_before",
        "ir47_12_previous_day",
        "ir47_13_before_yesterday",
        "ir47_13_before_today",
    ],
)
def test_ir47_12_13_no_backend_call(
    question,
):
    """Unsupported date expressions must not trigger sales requests."""

    calls = []

    async def handler(request):
        calls.append(request)

        requested_date = date.fromisoformat(
            request.url.params["date"]
        )

        return httpx.Response(
            200,
            json=payload(
                requested_date,
                amount=1250000,
                count=43,
            ),
        )

    async def run():
        async with create_backend_client(
            "https://backend.example",
            "dummy-token",
            transport=httpx.MockTransport(handler),
        ) as client:
            answer = await answer_sales(
                question,
                client,
                today=date(2026, 12, 11),
            )

        assert calls == []
        assert answer == PERIOD_UNSUPPORTED
        assert "Rp1.250.000" not in answer

    asyncio.run(run())

# ============================================================
# AI-06 — IR47-12/13: Additional Date Resolution Edge Cases
# ============================================================


@pytest.mark.parametrize(
    "question",
    [
        "omzet sesudah kemarin",
        "omzet hari sesudahnya",
        "omzet setelah hari ini",
        "omzet hari setelahnya",
        "omzet hari berikutnya",
        "omzet hari terdahulu",
        "omzet hari lampau",
        "omzet hari mendatang",
        "omzet sebelum tanggal 5 Desember",
        "omzet setelah 2026-12-05",
        "OMZET SEBELUM KEMAREN",
        "omzet sebelum 09/12/2026",
    ],
    ids=[
        "after_yesterday",
        "day_after",
        "after_today",
        "following_day_modifier",
        "next_day",
        "previous_day_expression",
        "past_day",
        "future_day",
        "before_named_date",
        "after_iso_date",
        "uppercase_relative_alias",
        "before_numeric_date",
    ],
)
def test_ir47_12_13_edge_unsupported_no_backend_call(
    question,
):
    """Reject unsupported temporal modifiers before fetching sales."""

    fixed_today = date(2026, 12, 11)

    result = resolve_sales_period(
        question,
        today=fixed_today,
    )

    assert result.business_date is None
    assert result.answer == PERIOD_UNSUPPORTED

    calls = []

    async def handler(request):
        calls.append(request)
        pytest.fail("Unexpected sales-summary request")

    async def run():
        async with create_backend_client(
            "https://backend.example",
            "dummy-token",
            transport=httpx.MockTransport(handler),
        ) as client:
            answer = await answer_sales(
                question,
                client,
                today=fixed_today,
            )

        assert calls == []
        assert answer == PERIOD_UNSUPPORTED

    asyncio.run(run())


@pytest.mark.parametrize(
    "question, expected_date",
    [
        (
            "berapa omzet",
            date(2026, 12, 11),
        ),
        (
            "omzet hari ini",
            date(2026, 12, 11),
        ),
        (
            "omzet kemaren",
            date(2026, 12, 10),
        ),
        (
            "omzet tanggal 5 Desember",
            date(2026, 12, 5),
        ),
        (
            "omzet 09/12/2026",
            date(2026, 12, 9),
        ),
    ],
    ids=[
        "default_today",
        "explicit_today",
        "yesterday_alias",
        "named_month_date",
        "numeric_date",
    ],
)
def test_ir47_12_13_edge_supported_backend_call(
    question,
    expected_date,
):
    """Preserve supported periods and exact backend date parameters."""

    fixed_today = date(2026, 12, 11)

    result = resolve_sales_period(
        question,
        today=fixed_today,
    )

    assert result.business_date == expected_date
    assert result.answer is None

    calls = []

    async def handler(request):
        calls.append(request)

        requested_date = date.fromisoformat(
            request.url.params["date"]
        )

        return httpx.Response(
            200,
            json=payload(
                requested_date,
                amount=1250000,
                count=43,
            ),
        )

    async def run():
        async with create_backend_client(
            "https://backend.example",
            "dummy-token",
            transport=httpx.MockTransport(handler),
        ) as client:
            answer = await answer_sales(
                question,
                client,
                today=fixed_today,
            )

        assert len(calls) == 1

        assert (
            calls[0].url.path
            == "/api/v1/internal/sales-summary"
        )

        assert dict(calls[0].url.params) == {
            "date": expected_date.isoformat(),
        }

        assert (
            calls[0].headers["Authorization"]
            == "Bearer dummy-token"
        )

        assert answer == (
            f"Omzet pada tanggal {expected_date.isoformat()} "
            "(WIB) adalah Rp1.250.000 dengan 43 transaksi."
        )

    asyncio.run(run())

# ============================================================
# AI-06 — IR47-14: Sales Scope Resolution Regression Tests
# ============================================================


IR47_14_SCOPE_RESPONSE = (
    "Saat ini omzet hanya dapat ditampilkan sebagai total "
    "seluruh penjualan per tanggal, belum dapat difilter "
    "berdasarkan produk, kategori, atau metode pembayaran."
)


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
def test_ir47_14_unsupported_scope_no_backend_call(
    question,
):
    """Never answer filtered sales requests with aggregate sales."""

    fixed_today = date(2026, 12, 11)

    calls = []

    async def handler(request):
        calls.append(request)

        requested_date = date.fromisoformat(
            request.url.params["date"]
        )

        return httpx.Response(
            200,
            json=payload(
                requested_date,
                amount=1250000,
                count=43,
            ),
        )

    async def run():
        async with create_backend_client(
            "https://backend.example",
            "dummy-token",
            transport=httpx.MockTransport(handler),
        ) as client:
            answer = await answer_sales(
                question,
                client,
                today=fixed_today,
            )

        assert calls == []
        assert answer == IR47_14_SCOPE_RESPONSE
        assert "Rp1.250.000" not in answer
        assert "43 transaksi" not in answer

    asyncio.run(run())


@pytest.mark.parametrize(
    "question, expected_date",
    [
        (
            "berapa omzet",
            date(2026, 12, 11),
        ),
        (
            "omzet hari ini",
            date(2026, 12, 11),
        ),
        (
            "omzet kemarin",
            date(2026, 12, 10),
        ),
        (
            "omzet tanggal 5 Desember",
            date(2026, 12, 5),
        ),
        (
            "omzet 09/12/2026",
            date(2026, 12, 9),
        ),
        (
            "total transaksi penjualan hari ini berapa?",
            date(2026, 12, 11),
        ),
    ],
    ids=[
        "default_today",
        "explicit_today",
        "yesterday",
        "named_month_date",
        "numeric_date",
        "total_transactions",
    ],
)
def test_ir47_14_supported_aggregate_sales(
    question,
    expected_date,
):
    """Preserve supported aggregate daily sales requests."""

    fixed_today = date(2026, 12, 11)

    calls = []

    async def handler(request):
        calls.append(request)

        requested_date = date.fromisoformat(
            request.url.params["date"]
        )

        return httpx.Response(
            200,
            json=payload(
                requested_date,
                amount=1250000,
                count=43,
            ),
        )

    async def run():
        async with create_backend_client(
            "https://backend.example",
            "dummy-token",
            transport=httpx.MockTransport(handler),
        ) as client:
            answer = await answer_sales(
                question,
                client,
                today=fixed_today,
            )

        assert len(calls) == 1

        assert (
            calls[0].url.path
            == "/api/v1/internal/sales-summary"
        )

        assert dict(calls[0].url.params) == {
            "date": expected_date.isoformat(),
        }

        assert (
            calls[0].headers["Authorization"]
            == "Bearer dummy-token"
        )

        assert answer == (
            f"Omzet pada tanggal {expected_date.isoformat()} "
            "(WIB) adalah Rp1.250.000 dengan 43 transaksi."
        )

    asyncio.run(run())


@pytest.mark.parametrize(
    "question",
    [
        "omzet sebelum kemarin",
        "omzet dua hari sebelumnya",
    ],
    ids=[
        "relative_modifier",
        "unsupported_relative_day",
    ],
)
def test_ir47_14_preserve_date_validation(
    question,
):
    """Preserve IR47-12/13 date rejection before scope validation."""

    fixed_today = date(2026, 12, 11)

    calls = []

    async def handler(request):
        calls.append(request)
        pytest.fail("Unexpected sales-summary request")

    async def run():
        async with create_backend_client(
            "https://backend.example",
            "dummy-token",
            transport=httpx.MockTransport(handler),
        ) as client:
            answer = await answer_sales(
                question,
                client,
                today=fixed_today,
            )

        assert calls == []
        assert answer == PERIOD_UNSUPPORTED

    asyncio.run(run())

# ============================================================
# AI-06 — IR47-14: Additional Sales Scope Edge Cases
# ============================================================


@pytest.mark.parametrize(
    "question",
    [
        "omzet produk baru hari ini",
        "omzet es teh kemarin",
        "omzet cash hari ini",
        "omzet transfer hari ini",
        "omzet per produk hari ini",
        "omzet tanpa minuman hari ini",
        "omzet kecuali paha atas hari ini",
        "omzet ayam crispy original",
        "omzet per kategori hari ini",
        "omzet toko lain hari ini",
    ],
    ids=[
        "dynamic_product",
        "beverage_product",
        "cash_alias",
        "bank_transfer",
        "per_product",
        "excluded_category",
        "excluded_product",
        "product_without_explicit_date",
        "per_category",
        "other_store_scope",
    ],
)
def test_ir47_14_edge_unsupported_scope(
    question,
):
    """Reject unknown or unsupported sales scopes without fetching."""

    calls = []

    async def handler(request):
        calls.append(request)
        pytest.fail("Unexpected sales-summary request")

    async def run():
        async with create_backend_client(
            "https://backend.example",
            "dummy-token",
            transport=httpx.MockTransport(handler),
        ) as client:
            answer = await answer_sales(
                question,
                client,
                today=date(2026, 12, 11),
            )

        assert calls == []
        assert answer == IR47_14_SCOPE_RESPONSE
        assert "Rp1.250.000" not in answer
        assert "43 transaksi" not in answer

    asyncio.run(run())


@pytest.mark.parametrize(
    "question, expected_date",
    [
        (
            "berapa total omzet seluruh produk hari ini",
            date(2026, 12, 11),
        ),
        (
            "tolong cek omset kemaren dong",
            date(2026, 12, 10),
        ),
        (
            "total pendapatan toko hari ini",
            date(2026, 12, 11),
        ),
        (
            "omzet dan jumlah transaksi hari ini",
            date(2026, 12, 11),
        ),
        (
            "berapa omzet sekarang?",
            date(2026, 12, 11),
        ),
    ],
    ids=[
        "all_products",
        "informal_sales_request",
        "store_revenue",
        "sales_and_transaction_count",
        "current_day_request",
    ],
)
def test_ir47_14_edge_supported_aggregate(
    question,
    expected_date,
):
    """Preserve recognized aggregate sales request variations."""

    calls = []

    async def handler(request):
        calls.append(request)

        requested_date = date.fromisoformat(
            request.url.params["date"]
        )

        return httpx.Response(
            200,
            json=payload(
                requested_date,
                amount=1250000,
                count=43,
            ),
        )

    async def run():
        async with create_backend_client(
            "https://backend.example",
            "dummy-token",
            transport=httpx.MockTransport(handler),
        ) as client:
            answer = await answer_sales(
                question,
                client,
                today=date(2026, 12, 11),
            )

        assert len(calls) == 1
        assert calls[0].method == "GET"

        assert (
            calls[0].url.path
            == "/api/v1/internal/sales-summary"
        )

        assert dict(calls[0].url.params) == {
            "date": expected_date.isoformat(),
        }

        assert (
            calls[0].headers["Authorization"]
            == "Bearer dummy-token"
        )

        assert answer == (
            f"Omzet pada tanggal {expected_date.isoformat()} "
            "(WIB) adalah Rp1.250.000 dengan 43 transaksi."
        )

    asyncio.run(run())


@pytest.mark.parametrize(
    "question, expected_answer",
    [
        (
            "omzet khusus QRIS sebelum kemarin",
            PERIOD_UNSUPPORTED,
        ),
        (
            "omzet paha atas tanggal 31 November",
            DATE_UNCLEAR,
        ),
        (
            "omzet tunai 12 Desember 2026",
            "Tanggal tersebut belum terjadi. "
            "Silakan pilih hari ini atau tanggal sebelumnya.",
        ),
    ],
    ids=[
        "unsupported_period_priority",
        "invalid_date_priority",
        "future_date_priority",
    ],
)
def test_ir47_14_edge_date_validation_priority(
    question,
    expected_answer,
):
    """Preserve date validation before sales scope validation."""

    calls = []

    async def handler(request):
        calls.append(request)
        pytest.fail("Unexpected sales-summary request")

    async def run():
        async with create_backend_client(
            "https://backend.example",
            "dummy-token",
            transport=httpx.MockTransport(handler),
        ) as client:
            answer = await answer_sales(
                question,
                client,
                today=date(2026, 12, 11),
            )

        assert calls == []
        assert answer == expected_answer

    asyncio.run(run())



# ============================================================
# AI-06 — F47-07: Sales Scope Over-rejection Regression Tests
# ============================================================


@pytest.mark.parametrize(
    ("question", "expected_date"),
    [
        (
            "berapa omzet pada tanggal 5 desember",
            date(2026, 12, 5),
        ),
        (
            "sudah berapa omzet hari ini",
            date(2026, 12, 14),
        ),
        (
            "omzet kemarin gimana",
            date(2026, 12, 13),
        ),
        (
            "berapa omzet yang masuk hari ini",
            date(2026, 12, 14),
        ),
        (
            "berapa omzet hari ini",
            date(2026, 12, 14),
        ),
        (
            "total omzet kemarin",
            date(2026, 12, 13),
        ),
    ],
    ids=[
        "explicit_date_with_preposition",
        "today_with_temporal_particle",
        "yesterday_informal_question",
        "today_with_revenue_expression",
        "control_today",
        "control_yesterday",
    ],
)
def test_f47_07_supported_daily_sales(
    question,
    expected_date,
):
    """Accept ordinary daily sales questions without inventing filters."""

    fixed_today = date(2026, 12, 14)

    calls = []

    async def handler(request):
        calls.append(request)

        return httpx.Response(
            200,
            json={
                "success": True,
                "data": {
                    "business_date": expected_date.isoformat(),
                    "timezone": "Asia/Jakarta",
                    "total_omzet": 1250000,
                    "jumlah_transaksi": 43,
                },
            },
        )

    async def run():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler),
            base_url="http://backend.test/api/v1/",
        ) as client:
            answer = await answer_sales(
                question,
                client,
                today=fixed_today,
            )

        assert len(calls) == 1

        assert calls[0].method == "GET"

        assert calls[0].url.path == (
            "/api/v1/internal/sales-summary"
        )

        assert dict(calls[0].url.params) == {
            "date": expected_date.isoformat(),
        }

        assert answer == (
            f"Omzet pada tanggal {expected_date.isoformat()} "
            "(WIB) adalah Rp1.250.000 dengan 43 transaksi."
        )

    asyncio.run(run())

# ============================================================
# AI-06 — F47-07: Additional Sales Scope Safety Tests
# ============================================================


F47_07_NEUTRAL_RESPONSE = (
    "Cakupan omzet yang dimaksud belum jelas. "
    "Silakan tanyakan total omzet toko untuk hari ini, "
    "kemarin, atau satu tanggal tertentu."
)


@pytest.mark.parametrize(
    "question, product_names, expected_answer",
    [
        (
            "berapa omzet yang masuk dari QRIS hari ini",
            None,
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "sudah berapa omzet tunai hari ini",
            None,
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "berapa omzet GoFood hari ini",
            None,
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "omzet Grab Food kemarin gimana",
            None,
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "berapa omzet dari WA hari ini",
            None,
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "berapa omzet shift hari ini",
            None,
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "berapa omzet Kopi Susu Aren hari ini",
            ["Kopi Susu Aren"],
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "omzet Roti Bakar Spesial kemarin gimana",
            ["Roti Bakar Spesial"],
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "berapa omzet Kopi Susu Aren hari ini",
            None,
            F47_07_NEUTRAL_RESPONSE,
        ),
        (
            "berapa omzet Kopi Susu Aren hari ini",
            [],
            F47_07_NEUTRAL_RESPONSE,
        ),
        (
            "berapa omzet rekonsiliasi hari ini",
            None,
            F47_07_NEUTRAL_RESPONSE,
        ),
        (
            "berapa omzet @ hari ini",
            None,
            F47_07_NEUTRAL_RESPONSE,
        ),
        (
            "berapa omzet QRIS sebelum kemarin",
            None,
            PERIOD_UNSUPPORTED,
        ),
    ],
    ids=[
        "qris_with_safe_words",
        "cash_with_safe_words",
        "gofood_channel",
        "grabfood_channel",
        "whatsapp_channel",
        "shift_filter",
        "dynamic_catalog_product",
        "dynamic_catalog_second_product",
        "unknown_product_catalog_unavailable",
        "unknown_product_empty_catalog",
        "unknown_scope_word",
        "unsupported_symbol",
        "date_validation_priority",
    ],
)
def test_f47_07_rejected_scope_no_sales_call(
    question,
    product_names,
    expected_answer,
):
    """Reject unsupported or unclear scope without fetching sales."""

    calls = []

    async def handler(request):
        calls.append(request)
        pytest.fail("Unexpected sales-summary request")

    async def run():
        async with create_backend_client(
            "https://backend.example",
            "dummy-token",
            transport=httpx.MockTransport(handler),
        ) as client:
            answer = await answer_sales(
                question,
                client,
                today=date(2026, 12, 14),
                product_names=product_names,
            )

        assert calls == []
        assert answer == expected_answer

        # Never expose aggregate figures for rejected scope.
        assert "Rp1.250.000" not in answer
        assert "43 transaksi" not in answer

    asyncio.run(run())


@pytest.mark.parametrize(
    "product_names",
    [
        None,
        [],
        ["Kopi Susu Aren", "Roti Bakar Spesial"],
    ],
    ids=[
        "catalog_unavailable",
        "empty_catalog",
        "catalog_available",
    ],
)
def test_f47_07_aggregate_sales_with_catalog(
    product_names,
):
    """Preserve aggregate sales across catalog availability states."""

    fixed_today = date(2026, 12, 14)
    calls = []

    async def handler(request):
        calls.append(request)

        requested_date = date.fromisoformat(
            request.url.params["date"]
        )

        return httpx.Response(
            200,
            json=payload(
                requested_date,
                amount=1250000,
                count=43,
            ),
        )

    async def run():
        async with create_backend_client(
            "https://backend.example",
            "dummy-token",
            transport=httpx.MockTransport(handler),
        ) as client:
            answer = await answer_sales(
                "berapa omzet yang masuk hari ini",
                client,
                today=fixed_today,
                product_names=product_names,
            )

        assert len(calls) == 1

        assert calls[0].method == "GET"

        assert (
            calls[0].url.path
            == "/api/v1/internal/sales-summary"
        )

        assert dict(calls[0].url.params) == {
            "date": fixed_today.isoformat(),
        }

        assert (
            calls[0].headers["Authorization"]
            == "Bearer dummy-token"
        )

        assert answer == (
            "Omzet pada tanggal 2026-12-14 "
            "(WIB) adalah Rp1.250.000 dengan 43 transaksi."
        )

    asyncio.run(run())

# ============================================================
# AI-06 - F47-07: Additional Edge-case Regression Tests
# ============================================================


@pytest.mark.parametrize(
    "question, product_names, expected_answer",
    [
        (
            "berapa omzet semua produk hari ini",
            ["Kopi Susu Aren", "Paha Atas"],
            None,
        ),
        (
            "total omzet seluruh produk kemarin",
            ["Kopi Susu Aren", "Paha Atas"],
            None,
        ),
        (
            "BERAPA OMZET HARI INI?",
            ["Kopi Susu Aren"],
            None,
        ),
        (
            "berapa   omzet   hari   ini",
            ["Kopi Susu Aren"],
            None,
        ),
        (
            "berapa omzet pahas hari ini",
            ["Paha Atas"],
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "berapa omzet paha ats hari ini",
            ["Paha Atas"],
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "berapa omzet paha luhur kemarin",
            ["Paha Atas"],
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "berapa omzet KOPI SUSU AREN hari ini",
            ["kopi susu aren"],
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "berapa omzet Go Food hari ini",
            None,
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "berapa omzet Shopee Food hari ini",
            None,
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "berapa omzet transfer hari ini",
            None,
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "berapa omzet hari ini tanpa QRIS",
            None,
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "berapa omzet hari ini kecuali minuman",
            None,
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "berapa omzet toko lain hari ini",
            None,
            IR47_14_SCOPE_RESPONSE,
        ),
        (
            "berapa omzet rekonsiliasi hari ini",
            ["Kopi Susu Aren"],
            F47_07_NEUTRAL_RESPONSE,
        ),
        (
            "berapa omzet kopi susu aren hari ini",
            ["Roti Bakar Spesial"],
            F47_07_NEUTRAL_RESPONSE,
        ),
    ],
    ids=[
        "all_products_today",
        "all_products_yesterday",
        "uppercase_aggregate",
        "whitespace_normalization",
        "product_alias_pahas",
        "product_alias_paha_ats",
        "product_alias_paha_luhur",
        "dynamic_product_uppercase",
        "gofood_separated_words",
        "shopeefood_separated_words",
        "transfer_filter",
        "payment_exclusion",
        "category_exclusion",
        "other_store_scope",
        "unknown_word_with_catalog",
        "unknown_product_with_catalog",
    ],
)
def test_f47_07_additional_scope_edges(
    question,
    product_names,
    expected_answer,
):
    """Verify aggregate acceptance and safe scope rejection."""

    fixed_today = date(2026, 12, 14)

    expected_date = (
        date(2026, 12, 13)
        if "kemarin" in question.casefold()
        else fixed_today
    )

    calls = []

    async def handler(request):
        calls.append(request)

        if expected_answer is not None:
            pytest.fail(
                "Rejected scope must not fetch sales-summary"
            )

        assert request.method == "GET"

        assert request.url.path == (
            "/api/v1/internal/sales-summary"
        )

        assert dict(request.url.params) == {
            "date": expected_date.isoformat(),
        }

        assert (
            request.headers["Authorization"]
            == "Bearer dummy-token"
        )

        return httpx.Response(
            200,
            json=payload(
                expected_date,
                amount=1250000,
                count=43,
            ),
        )

    async def run():
        async with create_backend_client(
            "https://backend.example",
            "dummy-token",
            transport=httpx.MockTransport(handler),
        ) as client:

            answer = await answer_sales(
                question,
                client,
                today=fixed_today,
                product_names=product_names,
            )

        if expected_answer is None:

            assert len(calls) == 1

            assert answer == (
                f"Omzet pada tanggal "
                f"{expected_date.isoformat()} "
                "(WIB) adalah Rp1.250.000 "
                "dengan 43 transaksi."
            )

        else:

            assert calls == []

            assert answer == expected_answer

            assert "Rp1.250.000" not in answer

            assert "43 transaksi" not in answer

    asyncio.run(run())
