"""AI-13: asking the owner back with ready-to-send questions."""

import asyncio
import json
from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest
from pydantic import ValidationError

from app.schemas.chat import ChatRequest, ChatResponse, Clarification
from app.services import chat_service as chat_module
from app.services.backend_client import create_backend_client
from app.services.chat_service import ChatService
from app.services.clarification_service import (
    BROAD_STOCK_QUESTION,
    PRODUCT_QUESTION,
    clarify_sales,
    clarify_stock,
)
from app.services.classification_service import ClassificationService
from app.services.intent_service import IntentService
from app.services.sales_service import PERIOD_UNSUPPORTED, resolve_sales_period
from app.services.sop_service import SopService
from app.services.stock_service import build_stock_answer, parse_stock_summary


TODAY = date(2026, 12, 13)

CATALOG = {
    "potongan_ayam": ["Dada Atas", "Dada Bawah", "Paha Atas", "Paha Bawah", "Sayap"],
    "minuman": ["Es Teh", "Es Rasa", "Lemon Tea", "Tbl Kaca", "Tbl Pack", "Tbl Pet"],
    "nasi": ["Nasi"],
    "perkedel": ["Perkedel"],
    "lainnya": ["Nugget", "Sosis"],
}
PACKAGES = [
    "Paket Besar Dada Atas", "Paket Besar Paha Atas",
    "Paket Hemat Dada Bawah", "Paket Hemat Paha Bawah", "Paket Sayap",
]


def make_payload(catalog=CATALOG, packages=PACKAGES):
    items = [
        {
            "product_id": name, "product_name": name, "kategori": category,
            "location": location, "qty": 7, "unit": "pcs", "min_stock": None,
            "is_below_min": False, "track_stock": True,
        }
        for category, names in catalog.items()
        for name in names
        for location in (
            ("freezer", "etalase") if category == "potongan_ayam" else ("gudang",)
        )
    ]
    return {"success": True, "data": {
        "as_of": "2026-12-13T03:00:00Z", "business_date": "2026-12-13",
        "items": items,
        "paket_availability": [
            {
                "paket_product_id": name, "paket_nama": name,
                "available": 5, "komponen_penghambat": None,
            }
            for name in packages
        ],
    }}


@pytest.fixture
def snapshot():
    return parse_stock_summary(make_payload())


NAMES = parse_stock_summary(make_payload()).product_names


def ask_sales(text, today=TODAY, names=NAMES):
    return clarify_sales(text, today, names)


def labels(result):
    return [option.label for option in result[1].options]


@pytest.mark.parametrize("text", ["stok", "cek stok dong", "Stok sekarang berapa?"])
def test_broad_stock_asks_back(snapshot, text):
    result = clarify_stock(text, snapshot)
    assert result[0] == BROAD_STOCK_QUESTION
    assert labels(result) == [
        "Ayam di freezer", "Ayam di etalase", "Minuman", "Paket", "Semua produk",
    ]


def test_broad_options_follow_catalog():
    catalog = {"lainnya": [f"Lauk {letter}" for letter in "ABCDEFGHIJKL"]}
    result = clarify_stock("cek stok", parse_stock_summary(make_payload(catalog, [])))
    assert labels(result) == ["Semua produk"]


@pytest.mark.parametrize("valid,broken", [(10, 1), (9, 2)])
def test_line_count_includes_unavailable_products(valid, broken):
    """IR53-02: count the lines the owner gets, not only the valid rows."""
    payload = make_payload({"lainnya": [f"Lauk {chr(65 + i)}" for i in range(valid)]}, [])
    for index in range(broken):
        name = f"Minuman Rusak {index}"
        payload["data"]["items"].append({
            "product_id": name, "product_name": name, "kategori": "minuman",
            "location": "freezer", "qty": 3, "unit": "pcs", "min_stock": None,
            "is_below_min": False, "track_stock": True,
        })
    snapshot = parse_stock_summary(payload)
    assert len(snapshot.unavailable_products) == broken
    assert len(build_stock_answer("cek stok dong", snapshot).splitlines()) > 10
    assert clarify_stock("cek stok dong", snapshot)[0] == BROAD_STOCK_QUESTION


def test_short_catalog_is_answered_directly():
    small = parse_stock_summary(make_payload({"potongan_ayam": ["Paha Atas"]}, []))
    assert clarify_stock("cek stok dong", small) is None


@pytest.mark.parametrize("text", [
    "stok paha", "stok paha atas", "stok di freezer", "stok ayam", "stok minuman",
    "berapa stok semua produk", "total stok", "stok paha dan dada",
    # Answered by the stock service since F47-01, F47-08, and F47-09.
    "dada ayam masih ada?", "stok paket dada", "stok paha, dada, sayap",
])
def test_answerable_stock_is_not_asked(snapshot, text):
    assert clarify_stock(text, snapshot) is None


@pytest.mark.parametrize("text", [
    "stok minyak goreng", "stok es batu", "stok masuk", "stok beras", "stok sapi",
])
def test_unrelated_product_gets_no_suggestion(snapshot, text):
    assert clarify_stock(text, snapshot) is None


@pytest.mark.parametrize("text,expected", [
    ("stok phaa atas", ["Paha Atas"]),
    ("stok nuget", ["Nugget"]),
    ("stok perkdel", ["Perkedel"]),
    ("stok tebel", ["Tbl Pet", "Tbl Kaca", "Tbl Pack"]),
    ("stok ayam sayaap", ["Sayap"]),
    ("stok paket dadda", ["Paket Besar Dada Atas", "Paket Hemat Dada Bawah"]),
])
def test_similar_products_are_offered(snapshot, text, expected):
    result = clarify_stock(text, snapshot)
    assert result[0] == PRODUCT_QUESTION
    assert sorted(labels(result)) == sorted(expected)


def test_requested_location_is_kept(snapshot):
    _, clarification = clarify_stock("stok phaa atas di freezer", snapshot)
    assert clarification.options[0].text == "Berapa stok Paha Atas di freezer?"


@pytest.mark.parametrize("text", [
    "stok phaa atas di freezer dan etalase", "stok phaa atas di freezer sama etalase",
    "stok phaa atas freezer etalase", "stok phaa atas di freezer, etalase",
])
def test_several_locations_are_one_product(snapshot, text):
    _, clarification = clarify_stock(text, snapshot)
    assert [option.text for option in clarification.options] == [
        "Berapa stok Paha Atas di etalase dan freezer?",
    ]


@pytest.mark.parametrize("text", ["stok di freezer dan etalase", "stok phaa atas dan nuget"])
def test_locations_only_and_product_lists_are_not_asked(snapshot, text):
    assert clarify_stock(text, snapshot) is None


def test_product_with_invalid_location_never_gets_a_number():
    payload = make_payload()
    for row in payload["data"]["items"]:
        if row["product_name"] == "Nugget":
            row["location"] = "freezer"
    isolated = parse_stock_summary(payload)
    _, clarification = clarify_stock("stok nuget", isolated)
    answer = build_stock_answer(clarification.options[0].text, isolated)
    assert "Data stok Nugget belum tersedia" in answer and "tersisa" not in answer


@pytest.mark.parametrize("text,today,expected", [
    ("omzet tanggal 5", TODAY, ["5 Desember 2026", "5 November 2026"]),
    ("omzet tgl 13", TODAY, ["13 Desember 2026", "13 November 2026"]),
    ("omzet tanggal 20", TODAY, ["20 November 2026", "20 Oktober 2026"]),
    ("omzet tanggal 31", TODAY, ["31 Oktober 2026", "31 Agustus 2026"]),
    ("omzet tanggal 5", date(2027, 1, 3), ["5 Desember 2026", "5 November 2026"]),
])
def test_missing_month_asks_back(text, today, expected):
    result = ask_sales(text, today)
    assert labels(result) == expected


@pytest.mark.parametrize("text", ["omzet minggu ini", "omzet bulan ini"])
def test_unsupported_period_offers_days(text):
    question, clarification = ask_sales(text)
    assert question == PERIOD_UNSUPPORTED
    assert [option.text for option in clarification.options] == [
        "Berapa total omzet hari ini?", "Berapa total omzet kemarin?",
    ]


@pytest.mark.parametrize("text,expected", [
    ("omzet tanggal 3 november kemarin", ["Total omzet 3 November 2026"]),
    ("omzet 1 november sampai 3 november", ["Total omzet 1 November 2026", "Total omzet 3 November 2026"]),
])
def test_named_dates_are_offered(text, expected):
    assert labels(ask_sales(text)) == expected


@pytest.mark.parametrize("text", [
    "omzet qris minggu ini", "omzet tunai bulan ini", "omzet cash minggu ini",
    "omzet ojol minggu ini", "omzet gofood bulan ini", "omzet go-food bulan ini",
    "omzet grabfood bulan ini", "omzet shopeefood minggu ini", "omset wa minggu ini",
    "omzet shift malam kemarin", "omzet kasir minggu ini", "omzet jam 5 sampai 7",
    "omzet paha atas minggu ini", "omzet paha minggu ini", "omzet nugget bulan ini",
    "omzet minuman bulan ini", "omzet paket minggu ini",
    "omzet qris 3 november kemarin", "omzet paha atas 3 november kemarin",
    # Residual R14-R16 from the AI-13 review: per-product, a typo, and a branch.
    "omzet per produk minggu ini", "omzet pahas minggu ini",
    "omzet cabang serang minggu ini", "omzet per menu bulan ini",
    "omzet outlet minggu ini",
    # IR53-01 from Ulya's review: service types.
    "omzet delivery minggu ini", "omzet dine in minggu ini", "omzet dine-in bulan ini",
    "omzet takeaway minggu ini", "omzet take away minggu ini",
    "omzet makan di tempat minggu ini", "omzet yang dibungkus minggu ini",
    "omzet pesan antar minggu ini",
])
def test_sales_filter_is_not_dropped(text):
    """SALES-03: never offer the daily total for a filtered request."""
    assert ask_sales(text) is None


@pytest.mark.parametrize("text", [
    "Berapa total omzet bulan November ini?", "Omzet bulan ini sudah tembus berapa juta?",
    "omset minggu kmrn brp", "Hasil jualan hari Minggu kemarin berapa?",
    "total omzet minggu ini dong", "omzet toko minggu ini", "berapa omzet minggu lalu",
    "omzet tahun ini",
])
def test_unfiltered_period_still_offers_days(text):
    assert labels(ask_sales(text)) == ["Total omzet hari ini", "Total omzet kemarin"]


def test_unsupported_period_without_catalog_is_not_asked():
    assert ask_sales("omzet minggu ini", names=None) is None


def test_future_named_date_is_not_offered():
    assert ask_sales("omzet sampai 25 desember 2026") is None


@pytest.mark.parametrize("text", [
    "omzet", "omzet kemarin", "omzet tanggal 5 desember", "omzet tanggal 32",
    "omzet tanggal 0", "omzet tanggal 5 sama 6", "omzet tanggal 5/13",
    # Filters must not be dropped silently by the offered dates.
    "omzet qris tanggal 5", "omzet paha atas tanggal 5",
    "omzet tanggal 5 kasir budi", "laba tanggal 5",
])
def test_other_sales_questions_are_not_asked(text):
    assert ask_sales(text) is None


ASKING = [
    "cek stok dong", "stok phaa atas", "stok phaa atas di freezer", "stok tebel",
    "stok ayam sayaap", "stok paket dadda", "omzet tanggal 5", "omzet minggu ini",
    "omzet tanggal 3 november kemarin", "stok phaa atas di freezer dan etalase",
]


@pytest.fixture(scope="module")
def intent_service():
    return IntentService()


@pytest.mark.parametrize("text", ASKING)
def test_every_option_leads_to_an_answer(snapshot, intent_service, text):
    """No option may be misrouted, unanswered, or asked back again."""
    stock = clarify_stock(text, snapshot) if "omzet" not in text else None
    _, clarification = stock or ask_sales(text)
    expected = "cek_omzet" if "omzet" in text else "cek_stok_potongan"

    for option in clarification.options:
        assert intent_service.predict(option.text)[0] == expected
        if expected == "cek_omzet":
            assert ask_sales(option.text) is None
            assert resolve_sales_period(option.text, today=TODAY).business_date
        else:
            assert clarify_stock(option.text, snapshot) is None
            answer = build_stock_answer(option.text, snapshot)
            assert "tersisa" in answer or "tersedia 5 paket" in answer
            assert "tidak ditemukan" not in answer


def ask(text, predicted, accepted=True):
    calls = []

    def handler(request):
        calls.append(request.url.path)
        if request.url.path.endswith("stock-summary"):
            return httpx.Response(200, json=make_payload())
        return httpx.Response(200, json={"success": True, "data": {
            "business_date": request.url.params["date"], "timezone": "Asia/Jakarta",
            "total_omzet": 1250000, "jumlah_transaksi": 43,
        }})

    async def run():
        classifier, guardrail = Mock(), Mock()
        classifier.predict.return_value = (predicted, 0.9)
        guardrail.evaluate.return_value = SimpleNamespace(accepted=accepted, reason="simulated")
        async with create_backend_client(
            "https://backend.test", "dummy-internal-token",
            transport=httpx.MockTransport(handler),
        ) as client:
            service = ChatService(
                ClassificationService(classifier, guardrail), SopService(), client,
            )
            return await service.answer(ChatRequest(text=text, user_role="owner"))

    return asyncio.run(run()), calls


def test_chat_returns_clarification(monkeypatch):
    monkeypatch.setattr(chat_module.sales_service, "wib_today", lambda: TODAY)

    result, _ = ask("cek stok dong", "cek_stok_potongan")
    assert result.source == "database" and result.fallback is False
    assert result.answer == BROAD_STOCK_QUESTION
    assert json.loads(result.model_dump_json())["clarification"]["options"][0] == {
        "label": "Ayam di freezer", "text": "Berapa stok ayam di freezer?",
    }

    result, calls = ask("omzet tanggal 5", "cek_omzet")
    assert result.answer == "Tanggal 5 bulan apa?"
    assert not any(path.endswith("sales-summary") for path in calls)


def test_chat_keeps_unsupported_filter_explanation():
    result, calls = ask("omzet qris minggu ini", "cek_omzet")
    assert result.answer == PERIOD_UNSUPPORTED
    assert result.clarification is None
    assert not any(path.endswith("sales-summary") for path in calls)


def test_normal_answer_keeps_original_contract():
    result, _ = ask("stok paha atas", "cek_stok_potongan")
    assert result.clarification is None
    assert "clarification" not in result.model_dump()


def test_rejected_question_is_never_asked_back():
    result, _ = ask("cek stok dong", "cek_stok_potongan", accepted=False)
    assert result.intent == "out_of_scope"
    assert result.clarification is None


def test_schema_limits():
    option = {"label": "Minuman", "text": "Berapa stok minuman?"}
    for count in (0, 6):
        with pytest.raises(ValidationError):
            Clarification(options=[option] * count)
    with pytest.raises(ValidationError):
        ChatResponse(
            intent="keluhan", confidence=0.9, answer="Dicatat.", source="keluhan",
            fallback=False, clarification={"options": [option]},
        )
