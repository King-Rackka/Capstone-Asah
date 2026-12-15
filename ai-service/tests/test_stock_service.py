"""Stock routing tests using synthetic backend responses only."""

import asyncio
from copy import deepcopy

import httpx
import pytest

from app.services.backend_client import create_backend_client
from app.services.stock_service import (
    StockDataUnavailable,
    build_stock_answer,
    fetch_stock_summary,
    parse_stock_summary,
)


def stock_item(product_id, name, category, location, qty, unit, tracked=True):
    return {
        "product_id": product_id, "product_name": name, "kategori": category,
        "location": location, "qty": qty, "unit": unit, "min_stock": None,
        "is_below_min": False, "track_stock": tracked,
    }


@pytest.fixture
def payload():
    return {
        "success": True,
        "data": {
            "as_of": "2026-12-10T03:00:00Z",
            "business_date": "2026-12-10",
            "items": [
                stock_item("a", "Paha Atas", "potongan_ayam", "freezer", 12, "potong"),
                stock_item("a", "Paha Atas", "potongan_ayam", "etalase", 0, "potong"),
                stock_item("b", "Es Teh", "minuman", None, None, "gelas", False),
                stock_item("c", "Nugget", "lainnya", "gudang", 7, "porsi"),
                stock_item("d", "Produk Baru", "lainnya", "gudang", 9, "buah"),
            ],
            "paket_availability": [
                {"paket_product_id": "p1", "paket_nama": "Paket Besar Paha Atas", "available": 3, "komponen_penghambat": "Nasi"},
                {"paket_product_id": "p2", "paket_nama": "Paket Bebas", "available": None, "komponen_penghambat": None},
                {"paket_product_id": "p3", "paket_nama": "Paket Kosong", "available": 0, "komponen_penghambat": "Nasi"},
            ],
        },
    }


@pytest.fixture
def snapshot(payload):
    return parse_stock_summary(payload)


@pytest.mark.parametrize("question", [
    "Paha atas di freezer sisa berapa?", "stok pahas di freezer", "stok paha ats di frezer",
    "stok paha luhur di freezer", "CEK STOK PAHA ATAS DI FREEZER",
])
def test_stock_freezer_and_aliases(snapshot, question):
    assert build_stock_answer(question, snapshot) == "Paha Atas di freezer tersisa 12 potong."


def test_all_product_locations(snapshot):
    answer = build_stock_answer("stok paha atas berapa?", snapshot)
    assert "freezer tersisa 12 potong" in answer
    assert "etalase tersisa 0 potong" in answer
    assert "Paket" not in answer


def test_explicit_zero(snapshot):
    assert build_stock_answer("stok paha atas di etalase", snapshot) == "Paha Atas di etalase tersisa 0 potong."


def test_impossible_location(snapshot):
    answer = build_stock_answer("stok paha atas di gudang", snapshot)
    assert "tidak memiliki lokasi stok gudang" in answer
    assert "freezer tersisa 12 potong" in answer
    assert "etalase tersisa 0 potong" in answer
    assert "gudang tersisa 0" not in answer


def test_missing_valid_location(payload):
    payload["data"]["items"].pop(1)
    answer = build_stock_answer("stok paha atas di etalase", parse_stock_summary(payload))
    assert "Data saldo Paha Atas di etalase tidak tersedia" in answer
    assert "freezer tersisa 12 potong" in answer
    assert "etalase tersisa 0" not in answer


def test_untracked(snapshot):
    answer = build_stock_answer("stok es teh di gudang", snapshot)
    assert "Stok produk ini tidak dicatat di sistem" in answer
    assert "belum terdaftar" not in answer


@pytest.mark.parametrize("question", ["stok minyak goreng?", "stok ayam geprek?"])
def test_unknown_product(snapshot, question):
    assert "Produk itu belum terdaftar di sistem" in build_stock_answer(question, snapshot)


def test_dynamic_product(snapshot):
    assert build_stock_answer("stok produk baru?", snapshot) == "Produk Baru di gudang tersisa 9 buah."


def test_package_longest_match(snapshot):
    answer = build_stock_answer("stok paket besar paha atas?", snapshot)
    assert "Paket Besar Paha Atas tersedia 3 paket" in answer
    assert "Komponen penghambat: Nasi" in answer
    assert "freezer tersisa" not in answer


def test_package_unlimited(snapshot):
    answer = build_stock_answer("stok paket bebas?", snapshot)
    assert "tidak dibatasi stok komponen" in answer
    assert "0 paket" not in answer


def test_package_zero(snapshot):
    assert "tersedia 0 paket" in build_stock_answer("stok paket kosong?", snapshot)


def test_package_location(snapshot):
    answer = build_stock_answer("stok paket besar paha atas di freezer", snapshot)
    assert "tidak memiliki saldo per lokasi" in answer
    assert "tersedia 3 paket" in answer


def test_general_stock(snapshot):
    answer = build_stock_answer("berapa stok semua produk sekarang?", snapshot)
    for name in ("Paha Atas", "Es Teh", "Nugget", "Produk Baru", "Paket Bebas"):
        assert name in answer


def test_general_location(snapshot):
    answer = build_stock_answer("cek stok di gudang", snapshot)
    assert "Nugget di gudang tersisa 7 porsi" in answer
    assert "Produk Baru di gudang tersisa 9 buah" in answer
    assert "Paha Atas" not in answer and "Paket" not in answer


def test_category(snapshot):
    answer = build_stock_answer("cek stok ayam di freezer", snapshot)
    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Nugget" not in answer


def test_empty_catalog(payload):
    payload["data"]["items"] = []
    payload["data"]["paket_availability"] = []
    snapshot = parse_stock_summary(payload)
    assert snapshot.product_names == []
    assert "Tidak ada data stok" in build_stock_answer("cek semua stok", snapshot)


@pytest.mark.parametrize("field,value", [
    ("qty", -1), ("qty", None), ("qty", True), ("qty", "12"),
    ("location", "rak"), ("unit", ""), ("track_stock", "true"),
    ("product_name", ""), ("kategori", "paket"), ("is_below_min", True),
])
def test_invalid_stock_data(payload, field, value):
    payload["data"]["items"][0][field] = value
    with pytest.raises(StockDataUnavailable):
        parse_stock_summary(payload)


@pytest.mark.parametrize("value", [-1, True, "3"])
def test_invalid_package_quantity(payload, value):
    payload["data"]["paket_availability"][0]["available"] = value
    with pytest.raises(StockDataUnavailable):
        parse_stock_summary(payload)


def test_duplicate_stock_row(payload):
    payload["data"]["items"].append(deepcopy(payload["data"]["items"][0]))
    with pytest.raises(StockDataUnavailable):
        parse_stock_summary(payload)


@pytest.mark.parametrize("payload", [{}, {"success": False}, {"success": True, "data": None}])
def test_invalid_envelope(payload):
    with pytest.raises(StockDataUnavailable):
        parse_stock_summary(payload)


def test_single_http_request(payload):
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=payload)
    async def run():
        async with create_backend_client("https://backend.example", "dummy-token", transport=httpx.MockTransport(handler)) as client:
            snapshot = await fetch_stock_summary(client)
            assert "paha atas" in snapshot.product_names
            assert "12 potong" in build_stock_answer("stok paha atas di freezer", snapshot)
    asyncio.run(run())
    assert len(calls) == 1
    assert calls[0].url.path == "/api/v1/internal/stock-summary"
    assert calls[0].headers["Authorization"] == "Bearer dummy-token"


@pytest.mark.parametrize("status", [401, 403, 404, 500, 503])
def test_http_errors_no_retry(status):
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(status)
    async def run():
        async with create_backend_client("https://backend.example", "dummy-token", transport=httpx.MockTransport(handler)) as client:
            with pytest.raises(StockDataUnavailable):
                await fetch_stock_summary(client)
    asyncio.run(run())
    assert len(calls) == 1


@pytest.mark.parametrize("mode", ["timeout", "connection", "invalid_json", "invalid_payload"])
def test_backend_failures_no_retry(mode):
    calls = []
    def handler(request):
        calls.append(request)
        if mode == "timeout":
            raise httpx.ReadTimeout("simulated", request=request)
        if mode == "connection":
            raise httpx.ConnectError("simulated", request=request)
        if mode == "invalid_json":
            return httpx.Response(200, text="not-json")
        return httpx.Response(200, json={"success": False})
    async def run():
        async with create_backend_client("https://backend.example", "dummy-token", transport=httpx.MockTransport(handler)) as client:
            with pytest.raises(StockDataUnavailable):
                await fetch_stock_summary(client)
    asyncio.run(run())
    assert len(calls) == 1


def test_application_deadline():
    calls = []
    async def handler(request):
        calls.append(request)
        await asyncio.sleep(10)
        return httpx.Response(200)
    async def run():
        async with create_backend_client("https://backend.example", "dummy-token", transport=httpx.MockTransport(handler)) as client:
            with pytest.raises(StockDataUnavailable) as exc:
                await fetch_stock_summary(client)
            assert isinstance(exc.value.__cause__, TimeoutError)
    asyncio.run(run())
    assert len(calls) == 1


def test_cancellation_propagates():
    async def handler(request):
        raise asyncio.CancelledError
    async def run():
        async with create_backend_client("https://backend.example", "dummy-token", transport=httpx.MockTransport(handler)) as client:
            with pytest.raises(asyncio.CancelledError):
                await fetch_stock_summary(client)
    asyncio.run(run())

# ============================================================
# AI-06 — F47-01: Partial Product Matching Regression Tests
# ============================================================

@pytest.fixture
def partial_product_snapshot(payload):
    """Synthetic catalog with ambiguous and dynamic product names."""

    payload["data"]["items"].extend([
        stock_item(
            "e",
            "Paha Bawah",
            "potongan_ayam",
            "freezer",
            8,
            "potong",
        ),
        stock_item(
            "e",
            "Paha Bawah",
            "potongan_ayam",
            "etalase",
            4,
            "potong",
        ),
        stock_item(
            "f",
            "Dada Atas",
            "potongan_ayam",
            "freezer",
            10,
            "potong",
        ),
        stock_item(
            "f",
            "Dada Atas",
            "potongan_ayam",
            "etalase",
            3,
            "potong",
        ),
        stock_item(
            "g",
            "Dada Bawah",
            "potongan_ayam",
            "freezer",
            6,
            "potong",
        ),
        stock_item(
            "g",
            "Dada Bawah",
            "potongan_ayam",
            "etalase",
            2,
            "potong",
        ),
        stock_item(
            "h",
            "Sirup Melon",
            "minuman",
            "gudang",
            15,
            "botol",
        ),
        stock_item(
            "i",
            "Sirup Jeruk",
            "minuman",
            "gudang",
            11,
            "botol",
        ),
        stock_item(
            "j",
            "Kopi Susu",
            "minuman",
            None,
            None,
            "gelas",
            False,
        ),
    ])

    return parse_stock_summary(payload)


def test_f47_01_partial_paha(partial_product_snapshot):
    answer = build_stock_answer(
        "paha sisa berapa?",
        partial_product_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Paha Bawah di freezer tersisa 8 potong" in answer
    assert "Paha Bawah di etalase tersisa 4 potong" in answer
    assert "belum terdaftar" not in answer
    assert "Dada Atas" not in answer
    assert "Paket" not in answer


def test_f47_01_partial_dada(partial_product_snapshot):
    answer = build_stock_answer(
        "stok dada",
        partial_product_snapshot,
    )

    assert "Dada Atas di freezer tersisa 10 potong" in answer
    assert "Dada Bawah di freezer tersisa 6 potong" in answer
    assert "belum terdaftar" not in answer
    assert "Paha Atas" not in answer
    assert "Paha Bawah" not in answer


def test_f47_01_partial_with_location(partial_product_snapshot):
    answer = build_stock_answer(
        "stok paha di freezer",
        partial_product_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Paha Bawah di freezer tersisa 8 potong" in answer
    assert "etalase" not in answer
    assert "Paket" not in answer


def test_f47_01_dynamic_partial_product(partial_product_snapshot):
    answer = build_stock_answer(
        "stok sirup berapa?",
        partial_product_snapshot,
    )

    assert "Sirup Melon di gudang tersisa 15 botol" in answer
    assert "Sirup Jeruk di gudang tersisa 11 botol" in answer
    assert "belum terdaftar" not in answer
    assert "Paha Atas" not in answer


def test_f47_01_partial_untracked_product(partial_product_snapshot):
    answer = build_stock_answer(
        "stok kopi",
        partial_product_snapshot,
    )

    assert "Kopi Susu" in answer
    assert "Stok produk ini tidak dicatat di sistem" in answer
    assert "belum terdaftar" not in answer
    assert "tersisa 0" not in answer


def test_f47_01_partial_package(partial_product_snapshot):
    answer = build_stock_answer(
        "stok paket besar",
        partial_product_snapshot,
    )

    assert "Paket Besar Paha Atas tersedia 3 paket" in answer
    assert "Paket Bebas" not in answer
    assert "Paket Kosong" not in answer
    assert "belum terdaftar" not in answer
    assert "freezer tersisa" not in answer


def test_f47_01_exact_match_priority(partial_product_snapshot):
    answer = build_stock_answer(
        "stok paha atas di freezer",
        partial_product_snapshot,
    )

    assert answer == (
        "Paha Atas di freezer tersisa 12 potong."
    )

    assert "Paha Bawah" not in answer
    assert "Paket" not in answer


def test_f47_01_unknown_product_preserved(partial_product_snapshot):
    answer = build_stock_answer(
        "stok minyak goreng",
        partial_product_snapshot,
    )

    assert "Produk itu belum terdaftar di sistem" in answer
    assert "tersisa" not in answer


def test_f47_01_partial_word_boundary(partial_product_snapshot):
    answer = build_stock_answer(
        "stok pah",
        partial_product_snapshot,
    )

    assert "Produk itu belum terdaftar di sistem" in answer
    assert "Paha Atas" not in answer
    assert "Paha Bawah" not in answer


def test_f47_01_category_behavior_preserved(partial_product_snapshot):
    answer = build_stock_answer(
        "cek stok ayam di freezer",
        partial_product_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Paha Bawah di freezer tersisa 8 potong" in answer
    assert "Dada Atas di freezer tersisa 10 potong" in answer
    assert "Dada Bawah di freezer tersisa 6 potong" in answer
    assert "Sirup Melon" not in answer
    assert "Sirup Jeruk" not in answer
    assert "etalase" not in answer
    assert "Paket" not in answer

    # ============================================================
# AI-06 — F47-01: Additional Edge-case Verification
# ============================================================


@pytest.mark.parametrize(
    "question",
    [
        "stok paha jumbo",
        "stok dada fillet",
        "stok paket besar jumbo",
        "stok sirup mangga",
    ],
)
def test_f47_01_unknown_qualifier(
    partial_product_snapshot,
    question,
):
    answer = build_stock_answer(
        question,
        partial_product_snapshot,
    )

    assert "Produk itu belum terdaftar di sistem" in answer
    assert "tersisa" not in answer
    assert "tersedia 3 paket" not in answer


def test_f47_01_partial_suffix(
    partial_product_snapshot,
):
    answer = build_stock_answer(
        "stok melon",
        partial_product_snapshot,
    )

    assert answer == (
        "Sirup Melon di gudang tersisa 15 botol."
    )

    assert "Sirup Jeruk" not in answer


def test_f47_01_case_and_location_alias(
    partial_product_snapshot,
):
    answer = build_stock_answer(
        "STOK PAHA DI FREZER",
        partial_product_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Paha Bawah di freezer tersisa 8 potong" in answer

    assert "etalase" not in answer
    assert "Paket" not in answer
    assert "Dada Atas" not in answer


def test_f47_01_partial_package_with_location(
    partial_product_snapshot,
):
    answer = build_stock_answer(
        "stok paket besar di gudang",
        partial_product_snapshot,
    )

    assert "Paket Besar Paha Atas tersedia 3 paket" in answer
    assert "tidak memiliki saldo per lokasi" in answer

    assert "Paket Bebas" not in answer
    assert "Paket Kosong" not in answer
    assert "freezer tersisa" not in answer


def test_f47_01_existing_alias_priority(
    partial_product_snapshot,
):
    answer = build_stock_answer(
        "stok paha luhur di freezer",
        partial_product_snapshot,
    )

    assert answer == (
        "Paha Atas di freezer tersisa 12 potong."
    )

    assert "Paha Bawah" not in answer
    assert "Paket" not in answer

# ============================================================
# AI-06 — F47-04: Stock Snapshot Isolation Regression Tests
# ============================================================


@pytest.fixture
def f47_04_payload(payload):
    """Synthetic snapshot containing one category-location mismatch."""

    # Paha Atas has one valid freezer balance and one balance
    # in an incompatible location for its current category.
    payload["data"]["items"][1]["location"] = "gudang"
    payload["data"]["items"][1]["qty"] = 4

    return payload


def test_f47_04_unaffected_product(f47_04_payload):
    snapshot = parse_stock_summary(f47_04_payload)

    answer = build_stock_answer(
        "stok nugget di gudang",
        snapshot,
    )

    assert answer == (
        "Nugget di gudang tersisa 7 porsi."
    )


def test_f47_04_invalid_product_all_balances_isolated(
    f47_04_payload,
):
    snapshot = parse_stock_summary(f47_04_payload)

    answer = build_stock_answer(
        "stok paha atas di freezer",
        snapshot,
    )

    assert "Data stok Paha Atas belum tersedia" in answer

    # Even the apparently valid balance must not be exposed
    # for a product with inconsistent stock locations.
    assert "tersisa 12 potong" not in answer
    assert "tersisa 4 potong" not in answer
    assert "tersisa 0" not in answer
    assert "belum terdaftar" not in answer

    # Catalog identity must remain available to the guardrail.
    assert "paha atas" in snapshot.product_names


def test_f47_04_product_without_valid_balance(payload):
    # Nugget has only one balance, which is now incompatible
    # with its category.
    payload["data"]["items"][3]["location"] = "freezer"

    snapshot = parse_stock_summary(payload)

    answer = build_stock_answer(
        "stok nugget",
        snapshot,
    )

    assert "Data stok Nugget belum tersedia" in answer
    assert "belum terdaftar" not in answer
    assert "tersisa 7 porsi" not in answer
    assert "tersisa 0" not in answer
    assert "nugget" in snapshot.product_names


def test_f47_04_partial_matching_preserves_invalid_product(
    f47_04_payload,
):
    f47_04_payload["data"]["items"].append(
        stock_item(
            "e",
            "Paha Bawah",
            "potongan_ayam",
            "freezer",
            8,
            "potong",
        )
    )

    snapshot = parse_stock_summary(f47_04_payload)

    answer = build_stock_answer(
        "stok paha di freezer",
        snapshot,
    )

    assert "Data stok Paha Atas belum tersedia" in answer
    assert "Paha Bawah di freezer tersisa 8 potong" in answer

    assert "Paha Atas di freezer tersisa" not in answer
    assert "Paha Atas di gudang tersisa" not in answer
    assert "belum terdaftar" not in answer


def test_f47_04_general_stock_reports_incomplete_data(
    f47_04_payload,
):
    snapshot = parse_stock_summary(f47_04_payload)

    answer = build_stock_answer(
        "cek semua stok",
        snapshot,
    )

    assert "Data stok Paha Atas belum tersedia" in answer
    assert "Nugget di gudang tersisa 7 porsi" in answer
    assert "Produk Baru di gudang tersisa 9 buah" in answer
    assert "sebagian data stok" in answer.casefold()

    assert "Paha Atas di freezer tersisa" not in answer
    assert "Paha Atas di gudang tersisa" not in answer

    # Package availability is withheld because the snapshot
    # does not expose the complete package composition.
    assert "Paket Besar Paha Atas tersedia 3 paket" not in answer
    assert "tidak dibatasi stok komponen" not in answer


def test_f47_04_category_query(f47_04_payload):
    f47_04_payload["data"]["items"].append(
        stock_item(
            "e",
            "Dada Atas",
            "potongan_ayam",
            "freezer",
            10,
            "potong",
        )
    )

    snapshot = parse_stock_summary(f47_04_payload)

    answer = build_stock_answer(
        "cek stok ayam di freezer",
        snapshot,
    )

    assert "Data stok Paha Atas belum tersedia" in answer
    assert "Dada Atas di freezer tersisa 10 potong" in answer

    assert "Paha Atas di freezer tersisa" not in answer
    assert "Nugget" not in answer
    assert "Paket" not in answer


def test_f47_04_general_location_query(payload):
    # The expected location is gudang, but the backend
    # returned a freezer balance for Nugget.
    payload["data"]["items"][3]["location"] = "freezer"

    snapshot = parse_stock_summary(payload)

    answer = build_stock_answer(
        "cek stok di gudang",
        snapshot,
    )

    assert "Data stok Nugget belum tersedia" in answer
    assert "Produk Baru di gudang tersisa 9 buah" in answer
    assert "sebagian data stok" in answer.casefold()

    assert "Nugget di freezer tersisa" not in answer
    assert "Nugget di gudang tersisa" not in answer


@pytest.mark.parametrize(
    "question,package_name",
    [
        (
            "stok paket besar paha atas",
            "Paket Besar Paha Atas",
        ),
        (
            "stok paket bebas",
            "Paket Bebas",
        ),
    ],
)
def test_f47_04_package_availability_withheld(
    f47_04_payload,
    question,
    package_name,
):
    snapshot = parse_stock_summary(f47_04_payload)

    answer = build_stock_answer(
        question,
        snapshot,
    )

    assert (
        f"Data ketersediaan {package_name} belum tersedia"
        in answer
    )

    assert "tersedia 3 paket" not in answer
    assert "tersedia 0 paket" not in answer
    assert "tidak dibatasi stok komponen" not in answer
    assert "belum terdaftar" not in answer

    assert package_name.casefold() in snapshot.product_names


def test_f47_04_negative_quantity_remains_strict(
    f47_04_payload,
):
    # A category-location mismatch must not hide an additional
    # invalid quantity on the same product.
    f47_04_payload["data"]["items"][1]["qty"] = -1

    with pytest.raises(StockDataUnavailable):
        parse_stock_summary(f47_04_payload)


def test_f47_04_duplicate_row_remains_strict(
    f47_04_payload,
):
    # Duplicate validation must include rows that would
    # otherwise be isolated.
    f47_04_payload["data"]["items"].append(
        deepcopy(f47_04_payload["data"]["items"][1])
    )

    with pytest.raises(StockDataUnavailable):
        parse_stock_summary(f47_04_payload)


def test_f47_04_invalid_package_quantity_remains_strict(
    f47_04_payload,
):
    f47_04_payload["data"]["paket_availability"][0][
        "available"
    ] = -1

    with pytest.raises(StockDataUnavailable):
        parse_stock_summary(f47_04_payload)

# ============================================================
# AI-06 — F47-04: Additional Integrity and Recovery Tests
# ============================================================


@pytest.mark.parametrize(
    "patch",
    [
        {"product_name": "Nama Produk Berbeda"},
        {"kategori": "lainnya"},
        {"unit": "buah"},
        {
            "track_stock": False,
            "location": None,
            "qty": None,
            "min_stock": None,
            "is_below_min": False,
        },
    ],
    ids=[
        "different_name",
        "different_category",
        "different_unit",
        "different_tracking",
    ],
)
def test_f47_04_inconsistent_product_identity(
    f47_04_payload,
    patch,
):
    """Rows sharing a product ID must have consistent identity."""

    f47_04_payload["data"]["items"][1].update(patch)

    with pytest.raises(StockDataUnavailable) as exc:
        parse_stock_summary(f47_04_payload)

    assert "Identitas produk tidak konsisten" in str(
        exc.value.__cause__
    )


@pytest.mark.parametrize(
    "patch",
    [
        {"qty": None},
        {"location": "rak"},
        {
            "min_stock": None,
            "is_below_min": True,
        },
    ],
    ids=[
        "null_quantity",
        "unknown_location",
        "invalid_minimum_status",
    ],
)
def test_f47_04_structural_validation_before_isolation(
    f47_04_payload,
    patch,
):
    """Isolation must not conceal structural validation errors."""

    f47_04_payload["data"]["items"][1].update(patch)

    with pytest.raises(StockDataUnavailable):
        parse_stock_summary(f47_04_payload)


def test_f47_04_isolation_logging(
    f47_04_payload,
    caplog,
):
    """Record isolation without logging raw stock balances."""

    with caplog.at_level(
        "WARNING",
        logger="app.services.stock_service",
    ):
        snapshot = parse_stock_summary(f47_04_payload)

    records = [
        record
        for record in caplog.records
        if record.name == "app.services.stock_service"
        and "category-location mismatch" in record.getMessage()
    ]

    assert len(records) == 1

    assert records[0].levelname == "WARNING"

    assert "1 product(s)" in records[0].getMessage()

    assert len(snapshot.unavailable_products) == 1

    assert snapshot.unavailable_products[0].product_id == "a"

    # No affected stock balances may remain in valid items.
    assert all(
        row.product_id != "a"
        for row in snapshot.items
    )

    # Isolated metadata must not contain quantity fields.
    metadata = snapshot.unavailable_products[0].model_dump()

    assert "qty" not in metadata
    assert "min_stock" not in metadata


def test_f47_04_all_products_isolated(
    f47_04_payload,
):
    """A structurally valid snapshot may contain no usable balances."""

    affected_row = deepcopy(
        f47_04_payload["data"]["items"][1]
    )

    f47_04_payload["data"]["items"] = [
        affected_row,
    ]

    f47_04_payload["data"]["paket_availability"] = []

    snapshot = parse_stock_summary(f47_04_payload)

    assert snapshot.items == []

    assert len(snapshot.unavailable_products) == 1

    assert snapshot.product_names == ["paha atas"]

    answer = build_stock_answer(
        "cek semua stok",
        snapshot,
    )

    assert "Data stok Paha Atas belum tersedia" in answer

    assert "sebagian data stok" in answer.casefold()

    assert "tersisa" not in answer

    assert "belum terdaftar" not in answer


def test_f47_04_recovers_on_corrected_snapshot(
    f47_04_payload,
):
    """Isolation must not persist after backend data is corrected."""

    original_payload = deepcopy(f47_04_payload)

    affected_snapshot = parse_stock_summary(
        f47_04_payload
    )

    assert len(affected_snapshot.unavailable_products) == 1

    affected_answer = build_stock_answer(
        "stok paha atas di freezer",
        affected_snapshot,
    )

    assert "Data stok Paha Atas belum tersedia" in affected_answer

    # Parsing must not mutate the backend response.
    assert f47_04_payload == original_payload

    corrected_payload = deepcopy(f47_04_payload)

    corrected_payload["data"]["items"][1][
        "location"
    ] = "etalase"

    corrected_snapshot = parse_stock_summary(
        corrected_payload
    )

    assert corrected_snapshot.unavailable_products == []

    assert (
        corrected_snapshot.product_names
        == affected_snapshot.product_names
    )

    corrected_answer = build_stock_answer(
        "stok paha atas di freezer",
        corrected_snapshot,
    )

    assert corrected_answer == (
        "Paha Atas di freezer tersisa 12 potong."
    )

    package_answer = build_stock_answer(
        "stok paket besar paha atas",
        corrected_snapshot,
    )

    assert "Paket Besar Paha Atas tersedia 3 paket" in package_answer

    assert "belum tersedia" not in package_answer

# ============================================================
# AI-06 — F47-01: Independent Review Additional Stock Matching
# ============================================================


def test_f47_01_additional_exact_and_partial(
    partial_product_snapshot,
):
    """Resolve exact and partial names in one stock request."""

    answer = build_stock_answer(
        "stok paha atas dan dada berapa",
        partial_product_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Dada Atas di freezer tersisa 10 potong" in answer
    assert "Dada Bawah di freezer tersisa 6 potong" in answer

    # Exact matching for Paha Atas must not expand to Paha Bawah.
    assert "Paha Bawah" not in answer

    # Unrelated products and packages must remain excluded.
    assert "Nugget" not in answer
    assert "Paket" not in answer
    assert "belum terdaftar" not in answer


def test_f47_01_additional_known_and_unknown(
    partial_product_snapshot,
):
    """Do not silently ignore an unresolved requested product."""

    answer = build_stock_answer(
        "stok paha atas sama minyak goreng berapa",
        partial_product_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Paha Atas di etalase tersisa 0 potong" in answer

    normalized_answer = answer.casefold()

    assert "minyak goreng" in normalized_answer

    assert (
        "tidak ditemukan" in normalized_answer
        or "belum terdaftar" in normalized_answer
    )

    assert "Paha Bawah" not in answer
    assert "Dada Atas" not in answer
    assert "Nugget" not in answer
    assert "Paket" not in answer


@pytest.mark.parametrize(
    "question",
    [
        "stok ada berapa sih",
        "stok masih ada nggak",
    ],
    ids=[
        "informal_quantity",
        "informal_availability",
    ],
)
def test_f47_01_additional_informal_general_stock(
    partial_product_snapshot,
    question,
):
    """Recognize informal questions without inventing product names."""

    answer = build_stock_answer(
        question,
        partial_product_snapshot,
    )

    expected = build_stock_answer(
        "cek semua stok",
        partial_product_snapshot,
    )

    assert answer == expected
    assert "belum terdaftar" not in answer
    assert "Paha Atas" in answer
    assert "Dada Atas" in answer
    assert "Nugget" in answer


def test_f47_01_additional_multiple_partial_names(
    partial_product_snapshot,
):
    """Resolve multiple partial product requests independently."""

    answer = build_stock_answer(
        "stok paha dan dada di freezer",
        partial_product_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Paha Bawah di freezer tersisa 8 potong" in answer
    assert "Dada Atas di freezer tersisa 10 potong" in answer
    assert "Dada Bawah di freezer tersisa 6 potong" in answer

    assert "etalase" not in answer
    assert "Nugget" not in answer
    assert "Paket" not in answer
    assert "belum terdaftar" not in answer


def test_f47_01_additional_isolated_product(
    f47_04_payload,
):
    """Preserve F47-04 isolation during mixed product matching."""

    f47_04_payload["data"]["items"].append(
        stock_item(
            "e",
            "Dada Atas",
            "potongan_ayam",
            "freezer",
            10,
            "potong",
        )
    )

    snapshot = parse_stock_summary(f47_04_payload)

    answer = build_stock_answer(
        "stok dada atas dan paha",
        snapshot,
    )

    assert "Dada Atas di freezer tersisa 10 potong" in answer
    assert "Data stok Paha Atas belum tersedia" in answer

    # Invalid balances must never reappear through partial matching.
    assert "Paha Atas di freezer tersisa" not in answer
    assert "Paha Atas di gudang tersisa" not in answer
    assert "Paha Atas di etalase tersisa" not in answer

    assert "belum terdaftar" not in answer
    assert "Paket" not in answer


def test_f47_01_additional_multiple_exact_names(
    partial_product_snapshot,
):
    """Preserve existing multiple exact matching."""

    answer = build_stock_answer(
        "stok paha atas dan nugget",
        partial_product_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Nugget di gudang tersisa 7 porsi" in answer

    assert "Paha Bawah" not in answer
    assert "Dada Atas" not in answer
    assert "Paket" not in answer
    assert "belum terdaftar" not in answer


def test_f47_01_additional_product_name_with_conjunction(
    payload,
):
    """Do not split a valid catalog name containing a conjunction."""

    payload["data"]["items"].append(
        stock_item(
            "dynamic-conjunction",
            "Roti dan Selai",
            "lainnya",
            "gudang",
            5,
            "porsi",
        )
    )

    snapshot = parse_stock_summary(payload)

    answer = build_stock_answer(
        "stok roti dan selai berapa",
        snapshot,
    )

    assert answer == (
        "Roti dan Selai di gudang tersisa 5 porsi."
    )

# ============================================================
# AI-06 — F47-01: Additional Stock Matching Edge Cases
# ============================================================


@pytest.mark.parametrize(
    "question",
    [
        "stok paha di freezer dan dada di etalase",
        "stok paha atas di freezer dan dada",
    ],
    ids=[
        "different_locations",
        "ambiguous_location_scope",
    ],
)
def test_f47_01_edge_ambiguous_location(
    partial_product_snapshot,
    question,
):
    """Do not merge different or ambiguous location scopes."""

    answer = build_stock_answer(
        question,
        partial_product_snapshot,
    )

    assert "Lokasi stok yang diminta belum jelas" in answer
    assert "tersisa" not in answer


def test_f47_01_edge_shared_explicit_location(
    partial_product_snapshot,
):
    """Allow multiple requests with the same explicit location."""

    answer = build_stock_answer(
        "stok paha atas di freezer dan dada di freezer",
        partial_product_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Dada Atas di freezer tersisa 10 potong" in answer
    assert "Dada Bawah di freezer tersisa 6 potong" in answer

    assert "Paha Bawah" not in answer
    assert "etalase" not in answer
    assert "Paket" not in answer
    assert "belum jelas" not in answer


def test_f47_01_edge_multiple_locations_single_product(
    partial_product_snapshot,
):
    """Preserve multiple location requests for one product."""

    answer = build_stock_answer(
        "stok paha atas di freezer dan etalase",
        partial_product_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Paha Atas di etalase tersisa 0 potong" in answer

    assert "Paha Bawah" not in answer
    assert "Dada Atas" not in answer
    assert "Paket" not in answer
    assert "belum jelas" not in answer


def test_f47_01_edge_mixed_product_and_category(
    partial_product_snapshot,
):
    """Clarify mixed product and category requests."""

    answer = build_stock_answer(
        "stok paha atas dan minuman",
        partial_product_snapshot,
    )

    assert "Cakupan stok yang diminta belum jelas" in answer
    assert "tersisa" not in answer


def test_f47_01_edge_multiple_unknown_products(
    partial_product_snapshot,
):
    """Unknown requests must not expand to the full catalog."""

    answer = build_stock_answer(
        "stok minyak goreng dan tepung terigu",
        partial_product_snapshot,
    )

    assert "belum terdaftar" in answer
    assert "tersisa" not in answer

    assert "Paha Atas" not in answer
    assert "Nugget" not in answer
    assert "Paket" not in answer


def test_f47_01_edge_unknown_partial_qualifier(
    partial_product_snapshot,
):
    """Do not discard unknown qualifiers from a partial name."""

    answer = build_stock_answer(
        "stok paha atas dan dada fillet",
        partial_product_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer

    normalized_answer = answer.casefold()

    assert "dada fillet" in normalized_answer
    assert "tidak ditemukan" in normalized_answer

    assert "Dada Atas" not in answer
    assert "Dada Bawah" not in answer
    assert "Paha Bawah" not in answer
    assert "Paket" not in answer


def test_f47_01_edge_alias_and_partial(
    partial_product_snapshot,
):
    """Preserve alias priority in coordinated stock requests."""

    answer = build_stock_answer(
        "stok pahas dan dada di freezer",
        partial_product_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Dada Atas di freezer tersisa 10 potong" in answer
    assert "Dada Bawah di freezer tersisa 6 potong" in answer

    assert "Paha Bawah" not in answer
    assert "etalase" not in answer
    assert "Paket" not in answer
    assert "tidak ditemukan" not in answer


def test_f47_01_edge_conjunction_name_with_other_product(
    payload,
):
    """Protect internal conjunctions in dynamic product names."""

    payload["data"]["items"].append(
        stock_item(
            "dynamic-conjunction",
            "Roti dan Selai",
            "lainnya",
            "gudang",
            5,
            "porsi",
        )
    )

    snapshot = parse_stock_summary(payload)

    answer = build_stock_answer(
        "stok roti dan selai dan nugget",
        snapshot,
    )

    assert "Roti dan Selai di gudang tersisa 5 porsi" in answer
    assert "Nugget di gudang tersisa 7 porsi" in answer

    assert "Paha Atas" not in answer
    assert "Produk Baru" not in answer
    assert "Paket" not in answer
    assert "tidak ditemukan" not in answer


def test_f47_01_edge_package_and_valid_product(
    f47_04_payload,
):
    """Preserve the F47-04 package withholding policy."""

    snapshot = parse_stock_summary(f47_04_payload)

    answer = build_stock_answer(
        "stok nugget dan paket besar",
        snapshot,
    )

    assert "Nugget di gudang tersisa 7 porsi" in answer

    assert (
        "Data ketersediaan Paket Besar Paha Atas belum tersedia"
        in answer
    )

    assert "tersedia 3 paket" not in answer
    assert "Paha Atas di freezer tersisa" not in answer
    assert "Paha Atas di gudang tersisa" not in answer

    assert "Paket Bebas" not in answer
    assert "Paket Kosong" not in answer

    assert "sebagian data stok" in answer.casefold()

# ============================================================
# AI-06 - F47-01 Remaining and F47-09 Regression
# ============================================================


@pytest.fixture
def f47_stock_matching_snapshot(partial_product_snapshot):
    # Extend the existing synthetic catalog with package variants.
    payload = {
        "success": True,
        "data": {
            "as_of": partial_product_snapshot.as_of,
            "business_date": partial_product_snapshot.business_date,
            "items": [
                row.model_dump()
                for row in partial_product_snapshot.items
            ],
            "paket_availability": [
                row.model_dump()
                for row in partial_product_snapshot.paket_availability
            ],
        },
    }

    payload["data"]["paket_availability"].extend([
        {
            "paket_product_id": "p4",
            "paket_nama": "Paket Besar Dada Atas",
            "available": 7,
            "komponen_penghambat": None,
        },
        {
            "paket_product_id": "p5",
            "paket_nama": "Paket Hemat Paha Bawah",
            "available": 5,
            "komponen_penghambat": None,
        },
        {
            "paket_product_id": "p6",
            "paket_nama": "Paket Hemat Dada Bawah",
            "available": 6,
            "komponen_penghambat": None,
        },
    ])

    return parse_stock_summary(payload)


@pytest.mark.parametrize(
    "question,names,excluded",
    [
        (
            "paha tinggal berapa",
            ["Paha Atas", "Paha Bawah"],
            ["Dada Atas", "Dada Bawah", "Paket"],
        ),
        (
            "paha ayam sisa berapa",
            ["Paha Atas", "Paha Bawah"],
            ["Dada Atas", "Dada Bawah", "Paket"],
        ),
        (
            "dada ayam masih ada?",
            ["Dada Atas", "Dada Bawah"],
            ["Paha Atas", "Paha Bawah", "Paket"],
        ),
        (
            "stok ayam tinggal berapa",
            ["Paha Atas", "Paha Bawah", "Dada Atas", "Dada Bawah"],
            ["Nugget", "Sirup Melon", "Paket"],
        ),
        (
            "berapa potong paha di freezer",
            ["Paha Atas", "Paha Bawah"],
            ["etalase", "Dada Atas", "Paket"],
        ),
    ],
)
def test_f47_01_remaining_partial_matching(
    f47_stock_matching_snapshot,
    question,
    names,
    excluded,
):
    answer = build_stock_answer(
        question,
        f47_stock_matching_snapshot,
    )

    for name in names:
        assert name in answer

    for name in excluded:
        assert name not in answer

    assert "tersisa" in answer
    assert "belum terdaftar" not in answer


def test_f47_09_partial_package_category(
    f47_stock_matching_snapshot,
):
    answer = build_stock_answer(
        "stok paket dada",
        f47_stock_matching_snapshot,
    )

    assert "Paket Besar Dada Atas tersedia 7 paket" in answer
    assert "Paket Hemat Dada Bawah tersedia 6 paket" in answer
    assert "Paket Besar Paha Atas" not in answer
    assert "Paket Hemat Paha Bawah" not in answer
    assert "tersisa" not in answer
    assert "belum terdaftar" not in answer


@pytest.mark.parametrize(
    "question,expected",
    [
        (
            "berapa stok paket dada atas?",
            "Paket Besar Dada Atas tersedia 7 paket",
        ),
        (
            "paket paha bawah masih ada?",
            "Paket Hemat Paha Bawah tersedia 5 paket",
        ),
        (
            "paket dada bawah sisa berapa",
            "Paket Hemat Dada Bawah tersedia 6 paket",
        ),
        (
            "paket paha atas ada?",
            "Paket Besar Paha Atas tersedia 3 paket",
        ),
    ],
)
def test_f47_09_package_priority(
    f47_stock_matching_snapshot,
    question,
    expected,
):
    answer = build_stock_answer(
        question,
        f47_stock_matching_snapshot,
    )

    assert expected in answer
    assert "freezer tersisa" not in answer
    assert "etalase tersisa" not in answer
    assert "belum terdaftar" not in answer

    package_lines = [
        line
        for line in answer.splitlines()
        if " tersedia " in line
    ]

    assert len(package_lines) == 1


def test_f47_09_regular_product_control(
    f47_stock_matching_snapshot,
):
    answer = build_stock_answer(
        "stok dada atas",
        f47_stock_matching_snapshot,
    )

    assert "Dada Atas di freezer tersisa 10 potong" in answer
    assert "Dada Atas di etalase tersisa 3 potong" in answer
    assert "Paket" not in answer
    assert "Dada Bawah" not in answer


def test_f47_09_explicit_package_control(
    f47_stock_matching_snapshot,
):
    answer = build_stock_answer(
        "stok paket besar paha atas",
        f47_stock_matching_snapshot,
    )

    assert "Paket Besar Paha Atas tersedia 3 paket" in answer
    assert "freezer tersisa" not in answer
    assert "etalase tersisa" not in answer
    assert "Paket Hemat" not in answer


@pytest.mark.parametrize(
    "question",
    [
        "stok paha jumbo",
        "stok dada fillet",
        "stok paket dada jumbo",
    ],
)
def test_f47_01_remaining_unknown_qualifiers(
    f47_stock_matching_snapshot,
    question,
):
    answer = build_stock_answer(
        question,
        f47_stock_matching_snapshot,
    )

    assert "belum terdaftar" in answer
    assert "tersisa" not in answer
    assert " tersedia " not in answer


def test_f47_09_unknown_package_no_regular_fallback(
    f47_stock_matching_snapshot,
):
    answer = build_stock_answer(
        "stok paket nugget",
        f47_stock_matching_snapshot,
    )

    assert "belum terdaftar" in answer
    assert "Nugget di gudang tersisa" not in answer
    assert " tersedia " not in answer


def test_f47_09_package_isolation_preserved(
    f47_04_payload,
):
    snapshot = parse_stock_summary(f47_04_payload)

    answer = build_stock_answer(
        "stok paket paha atas",
        snapshot,
    )

    assert (
        "Data ketersediaan Paket Besar Paha Atas belum tersedia"
        in answer
    )

    assert "tersedia 3 paket" not in answer
    assert "Paha Atas di freezer tersisa" not in answer
    assert "Paha Atas di gudang tersisa" not in answer
# ============================================================
# AI-06 - F47 Stock Matching Edge Cases
# ============================================================


@pytest.mark.parametrize(
    "question",
    [
        "stok paket pahas",
        "stok paket paha luhur",
        "stok paket paha ats",
    ],
)
def test_f47_09_edge_package_alias(
    f47_stock_matching_snapshot,
    question,
):
    answer = build_stock_answer(
        question,
        f47_stock_matching_snapshot,
    )

    assert "Paket Besar Paha Atas tersedia 3 paket" in answer
    assert "Paket Hemat Paha Bawah" not in answer
    assert "freezer tersisa" not in answer
    assert "etalase tersisa" not in answer
    assert "belum terdaftar" not in answer


def test_f47_09_edge_multiple_package_candidates(
    f47_stock_matching_snapshot,
):
    answer = build_stock_answer(
        "stok paket paha",
        f47_stock_matching_snapshot,
    )

    assert "Paket Besar Paha Atas tersedia 3 paket" in answer
    assert "Paket Hemat Paha Bawah tersedia 5 paket" in answer
    assert "Paket Besar Dada Atas" not in answer
    assert "Paket Hemat Dada Bawah" not in answer
    assert "freezer tersisa" not in answer


@pytest.mark.parametrize(
    "question",
    [
        "stok paket dada atas jumbo",
        "stok paha ayam jumbo",
    ],
)
def test_f47_09_edge_unknown_qualifier(
    f47_stock_matching_snapshot,
    question,
):
    answer = build_stock_answer(
        question,
        f47_stock_matching_snapshot,
    )

    assert "belum terdaftar" in answer
    assert "tersisa" not in answer
    assert " tersedia " not in answer


def test_f47_09_edge_partial_package_location(
    f47_stock_matching_snapshot,
):
    answer = build_stock_answer(
        "stok paket paha atas di freezer",
        f47_stock_matching_snapshot,
    )

    assert "Paket Besar Paha Atas tersedia 3 paket" in answer
    assert "tidak memiliki saldo per lokasi" in answer
    assert "freezer tersisa" not in answer


def test_f47_01_remaining_edge_informal_location(
    f47_stock_matching_snapshot,
):
    answer = build_stock_answer(
        "stok paha tinggal berapa di freezer",
        f47_stock_matching_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Paha Bawah di freezer tersisa 8 potong" in answer
    assert "etalase" not in answer
    assert "Paket" not in answer


def test_f47_09_edge_regular_and_partial_package(
    f47_stock_matching_snapshot,
):
    answer = build_stock_answer(
        "stok nugget dan paket dada atas",
        f47_stock_matching_snapshot,
    )

    assert "Nugget di gudang tersisa 7 porsi" in answer
    assert "Paket Besar Dada Atas tersedia 7 paket" in answer
    assert "Dada Atas di freezer tersisa" not in answer
    assert "Paket Hemat Dada Bawah" not in answer


def test_f47_09_edge_exact_package_preserved(
    f47_stock_matching_snapshot,
):
    answer = build_stock_answer(
        "stok paket besar paha atas",
        f47_stock_matching_snapshot,
    )

    assert "Paket Besar Paha Atas tersedia 3 paket" in answer
    assert "Paket Hemat Paha Bawah" not in answer
    assert "freezer tersisa" not in answer
    assert "etalase tersisa" not in answer


# ============================================================
# AI-06 - F47-08 Multi-product Matching
# ============================================================


@pytest.fixture
def f47_08_snapshot(f47_stock_matching_snapshot):
    payload = {
        "success": True,
        "data": {
            "as_of": f47_stock_matching_snapshot.as_of,
            "business_date": f47_stock_matching_snapshot.business_date,
            "items": [
                row.model_dump()
                for row in f47_stock_matching_snapshot.items
            ],
            "paket_availability": [
                row.model_dump()
                for row in f47_stock_matching_snapshot.paket_availability
            ],
        },
    }

    payload["data"]["items"].extend([
        stock_item(
            "f47-sayap",
            "Sayap",
            "potongan_ayam",
            "freezer",
            14,
            "potong",
        ),
        stock_item(
            "f47-sayap",
            "Sayap",
            "potongan_ayam",
            "etalase",
            5,
            "potong",
        ),
    ])

    return parse_stock_summary(payload)


@pytest.mark.parametrize(
    "question",
    [
        "stok paha, dada, sayap",
        "stok paha, dada dan sayap",
    ],
)
def test_f47_08_comma_separated_products(
    f47_08_snapshot,
    question,
):
    answer = build_stock_answer(
        question,
        f47_08_snapshot,
    )

    for name in (
        "Paha Atas",
        "Paha Bawah",
        "Dada Atas",
        "Dada Bawah",
        "Sayap",
    ):
        assert name + " di freezer tersisa" in answer

    assert "Nugget" not in answer
    assert "Paket" not in answer
    assert "tidak ditemukan" not in answer
    assert "belum terdaftar" not in answer


def test_f47_08_comma_known_and_unknown(
    f47_08_snapshot,
):
    answer = build_stock_answer(
        "paha atas, minyak goreng sisa berapa",
        f47_08_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "minyak goreng" in answer.casefold()
    assert "tidak ditemukan" in answer.casefold()
    assert "Paha Bawah" not in answer
    assert "Paket" not in answer


def test_f47_08_implicit_product_list(
    f47_08_snapshot,
):
    answer = build_stock_answer(
        "stok dada sayap",
        f47_08_snapshot,
    )

    assert "Dada Atas di freezer tersisa 10 potong" in answer
    assert "Dada Bawah di freezer tersisa 6 potong" in answer
    assert "Sayap di freezer tersisa 14 potong" in answer
    assert "Paha Atas" not in answer
    assert "Paket" not in answer
    assert "tidak ditemukan" not in answer


def test_f47_08_implicit_exact_and_partial(
    f47_08_snapshot,
):
    answer = build_stock_answer(
        "stok paha atas dada sayap",
        f47_08_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Dada Atas di freezer tersisa 10 potong" in answer
    assert "Dada Bawah di freezer tersisa 6 potong" in answer
    assert "Sayap di freezer tersisa 14 potong" in answer
    assert "Paha Bawah" not in answer
    assert "Paket" not in answer


def test_f47_08_comma_shared_location(
    f47_08_snapshot,
):
    answer = build_stock_answer(
        "stok paha, dada, sayap di freezer",
        f47_08_snapshot,
    )

    for name in (
        "Paha Atas",
        "Paha Bawah",
        "Dada Atas",
        "Dada Bawah",
        "Sayap",
    ):
        assert name + " di freezer tersisa" in answer

    assert "etalase" not in answer
    assert "Paket" not in answer


def test_f47_08_exact_name_control(
    f47_08_snapshot,
):
    answer = build_stock_answer(
        "stok paha atas",
        f47_08_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Paha Bawah" not in answer
    assert "Paket" not in answer


def test_f47_08_unknown_qualifier_control(
    f47_08_snapshot,
):
    answer = build_stock_answer(
        "stok paha jumbo",
        f47_08_snapshot,
    )

    assert "belum terdaftar" in answer
    assert "tersisa" not in answer


def test_f47_08_package_priority_control(
    f47_08_snapshot,
):
    answer = build_stock_answer(
        "stok paket dada atas",
        f47_08_snapshot,
    )

    assert "Paket Besar Dada Atas tersedia 7 paket" in answer
    assert "freezer tersisa" not in answer
    assert "etalase tersisa" not in answer


def test_f47_08_conjunction_control(
    f47_08_snapshot,
):
    answer = build_stock_answer(
        "stok paha atas dan sayap",
        f47_08_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Sayap di freezer tersisa 14 potong" in answer
    assert "Paha Bawah" not in answer
    assert "Paket" not in answer


# ============================================================
# AI-06 - F47-08 Additional Edge Cases
# ============================================================


@pytest.fixture
def f47_08_comma_name_snapshot(payload):
    payload["data"]["items"].append(
        stock_item(
            "comma-product",
            "Roti, Keju",
            "lainnya",
            "gudang",
            5,
            "porsi",
        )
    )

    return parse_stock_summary(payload)


def test_f47_08_edge_catalog_name_with_comma(
    f47_08_comma_name_snapshot,
):
    answer = build_stock_answer(
        "stok roti, keju",
        f47_08_comma_name_snapshot,
    )

    assert answer == (
        "Roti, Keju di gudang tersisa 5 porsi."
    )


def test_f47_08_edge_comma_name_and_product(
    f47_08_comma_name_snapshot,
):
    answer = build_stock_answer(
        "stok roti, keju, nugget",
        f47_08_comma_name_snapshot,
    )

    assert "Roti, Keju di gudang tersisa 5 porsi" in answer
    assert "Nugget di gudang tersisa 7 porsi" in answer
    assert "tidak ditemukan" not in answer
    assert "Paha Atas" not in answer
    assert "Paket" not in answer


def test_f47_08_edge_implicit_alias(
    f47_08_snapshot,
):
    answer = build_stock_answer(
        "stok pahas dada sayap",
        f47_08_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Dada Atas di freezer tersisa 10 potong" in answer
    assert "Dada Bawah di freezer tersisa 6 potong" in answer
    assert "Sayap di freezer tersisa 14 potong" in answer
    assert "Paha Bawah" not in answer
    assert "Paket" not in answer


def test_f47_08_edge_implicit_multiple_partial(
    f47_08_snapshot,
):
    answer = build_stock_answer(
        "stok paha dada",
        f47_08_snapshot,
    )

    for name in (
        "Paha Atas",
        "Paha Bawah",
        "Dada Atas",
        "Dada Bawah",
    ):
        assert name + " di freezer tersisa" in answer

    assert "Sayap" not in answer
    assert "Nugget" not in answer
    assert "Paket" not in answer


def test_f47_08_edge_conflicting_locations(
    f47_08_snapshot,
):
    answer = build_stock_answer(
        "stok paha di freezer, dada di etalase",
        f47_08_snapshot,
    )

    assert "Lokasi stok yang diminta belum jelas" in answer
    assert "tersisa" not in answer


def test_f47_08_edge_unknown_qualifier(
    f47_08_snapshot,
):
    answer = build_stock_answer(
        "stok sayap, paha jumbo",
        f47_08_snapshot,
    )

    assert "Sayap di freezer tersisa 14 potong" in answer
    assert "paha jumbo" in answer.casefold()
    assert "tidak ditemukan" in answer.casefold()
    assert "Paha Atas" not in answer
    assert "Paha Bawah" not in answer


def test_f47_08_edge_isolated_implicit_product(
    f47_04_payload,
):
    snapshot = parse_stock_summary(f47_04_payload)

    answer = build_stock_answer(
        "stok paha nugget",
        snapshot,
    )

    assert "Data stok Paha Atas belum tersedia" in answer
    assert "Nugget di gudang tersisa 7 porsi" in answer
    assert "Paha Atas di freezer tersisa" not in answer
    assert "Paha Atas di gudang tersisa" not in answer
    assert "Paket" not in answer


def test_f47_08_edge_comma_package_and_regular(
    f47_08_snapshot,
):
    answer = build_stock_answer(
        "stok nugget, paket dada atas",
        f47_08_snapshot,
    )

    assert "Nugget di gudang tersisa 7 porsi" in answer
    assert "Paket Besar Dada Atas tersedia 7 paket" in answer
    assert "Dada Atas di freezer tersisa" not in answer
    assert "Dada Atas di etalase tersisa" not in answer
    assert "Paket Hemat Dada Bawah" not in answer
