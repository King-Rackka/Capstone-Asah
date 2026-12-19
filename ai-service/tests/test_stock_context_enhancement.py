"""Conservative stock explanation handling for AI-06."""

import pytest

from app.services.clarification_service import clarify_stock
from app.services.stock_service import (
    _strip_stock_explanation,
    build_stock_answer,
    parse_stock_summary,
)


def item(product_id, name, location, qty, category="potongan_ayam"):
    return {
        "product_id": product_id,
        "product_name": name,
        "kategori": category,
        "location": location,
        "qty": qty,
        "unit": "potong" if category == "potongan_ayam" else "porsi",
        "min_stock": None,
        "is_below_min": False,
        "track_stock": True,
    }


@pytest.fixture
def snapshot():
    return parse_stock_summary({
        "success": True,
        "data": {
            "as_of": "2026-12-19T03:00:00Z",
            "business_date": "2026-12-19",
            "items": [
                item("a", "Paha Atas", "freezer", 12),
                item("a", "Paha Atas", "etalase", 0),
                item("b", "Dada Atas", "freezer", 10),
                item("b", "Dada Atas", "etalase", 3),
                item("c", "Dada Bawah", "freezer", 6),
                item("d", "Roti dan Selai", "gudang", 5, "lainnya"),
                item("e", "Nugget", "gudang", 7, "lainnya"),
            ],
            "paket_availability": [],
        },
    })


@pytest.mark.parametrize("question", [
    "stok dada atas masih berapa? soalnya stok fisik sama aplikasi beda.",
    "stok dada atas berapa? karena stok fisik dan sistem berbeda.",
    "stok dada atas berapa, soalnya fisik sama aplikasi beda",
    "stok dada atas berapa? sebab stok fisik dengan sistem tidak sama.",
    "stok dada atas berapa? soalnya stok fisik sama stok aplikasi tidak sesuai.",
    "stok dada atas berapa? soalnya stok fisik sama aplikasi nggak sama.",
    "STOK DADA ATAS BERAPA? SOALNYA STOK FISIK SAMA APLIKASI BEDA.",
])
def test_stock_explanation(question, snapshot):
    expected = build_stock_answer(
        "stok dada atas berapa?", snapshot
    )
    answer = build_stock_answer(question, snapshot)

    assert answer == expected
    assert "Dada Atas di freezer tersisa 10 potong" in answer
    assert "Dada Atas di etalase tersisa 3 potong" in answer
    assert "Dada Bawah" not in answer
    assert "belum terdaftar" not in answer
    assert "aplikasi beda" not in answer
    assert clarify_stock(question, snapshot) is None


@pytest.mark.parametrize("question, base", [
    (
        "stok dada atas di freezer berapa? soalnya stok fisik sama aplikasi beda.",
        "stok dada atas di freezer berapa?",
    ),
    (
        "stok paha atas sama dada atas berapa? soalnya stok fisik sama aplikasi beda.",
        "stok paha atas sama dada atas berapa?",
    ),
    (
        "stok roti dan selai berapa? soalnya stok fisik sama aplikasi beda.",
        "stok roti dan selai berapa?",
    ),
    (
        "stok paha atas sama minyak goreng berapa? soalnya stok fisik sama aplikasi beda.",
        "stok paha atas sama minyak goreng berapa?",
    ),
    (
        "stok paha atas di freezer dan dada atas di etalase berapa? soalnya stok fisik sama aplikasi beda.",
        "stok paha atas di freezer dan dada atas di etalase berapa?",
    ),
    (
        "stok paha atas dan minuman berapa? soalnya stok fisik sama aplikasi beda.",
        "stok paha atas dan minuman berapa?",
    ),
])
def test_existing_request_semantics(question, base, snapshot):
    assert build_stock_answer(
        question, snapshot
    ) == build_stock_answer(base, snapshot)

    assert clarify_stock(
        question, snapshot
    ) == clarify_stock(base, snapshot)


@pytest.mark.parametrize("question", [
    "stok paha atas sama dada atas berapa?",
    "stok paha atas sama minyak goreng berapa?",
    "stok roti dan selai berapa?",
    "stok dada atas berapa? dan stok nugget berapa?",
    "stok dada atas berapa? omzet hari ini berapa?",
    "stok dada atas berapa? pelanggan komplain ayam mentah.",
    "stok dada atas berapa? pembayaran qris gagal terus.",
    "stok dada atas berapa? soalnya stok nugget habis.",
    "stok dada atas berapa? soalnya stok fisik sama aplikasi beda dan stok nugget berapa?",
    "stok dada atas berapa? soalnya stok fisik sama aplikasi berbeda di freezer.",
    "stok dada atas berapa? soalnya stok fisik sama aplikasi beda banget.",
    "stok berapa? soalnya stok fisik sama aplikasi beda.",
    "soalnya stok fisik sama aplikasi beda.",
    "stok dada atas berapa? soalnya stok fisik sama aplikasi bedax.",
])
def test_unrecognized_context_preserved(question):
    assert _strip_stock_explanation(question) == question


def test_multiple_products_preserved(snapshot):
    answer = build_stock_answer(
        "stok paha atas sama dada atas berapa?", snapshot
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Dada Atas di freezer tersisa 10 potong" in answer
    assert "Dada Bawah" not in answer


def test_unknown_product_preserved(snapshot):
    answer = build_stock_answer(
        "stok paha atas sama minyak goreng berapa?", snapshot
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "minyak goreng" in answer.casefold()


def test_catalog_conjunction_preserved(snapshot):
    assert build_stock_answer(
        "stok roti dan selai berapa?", snapshot
    ) == "Roti dan Selai di gudang tersisa 5 porsi."


def test_unknown_only_with_explanation(snapshot):
    answer = build_stock_answer(
        "stok minyak goreng berapa? soalnya stok fisik sama aplikasi beda.",
        snapshot,
    )

    assert "belum terdaftar" in answer
    assert "tersisa" not in answer


def test_ambiguous_location_preserved(snapshot):
    answer = build_stock_answer(
        "stok paha atas di freezer dan dada atas di etalase berapa? "
        "soalnya stok fisik sama aplikasi beda.",
        snapshot,
    )

    assert "Lokasi stok yang diminta belum jelas" in answer
    assert "tersisa" not in answer


def test_explanation_does_not_expand_catalog(snapshot):
    answer = build_stock_answer(
        "stok dada atas berapa? soalnya stok fisik sama aplikasi beda.",
        snapshot,
    )

    assert "Paha Atas" not in answer
    assert "Dada Bawah" not in answer
    assert "Nugget" not in answer
    assert "Roti dan Selai" not in answer
