"""Clearly worded questions recovered after the locked guardrail (AI-09)."""

import asyncio

import httpx
import pytest

from app.schemas.chat import ChatRequest
from app.services.backend_client import create_backend_client
from app.services.chat_service import ChatService
from app.services.classification_service import ClassificationService
from app.services.guardrail_service import GuardrailService
from app.services.intent_service import IntentService
from app.services.routing_recovery import RECOVERED_REASON, recover_intent
from app.services.sop_service import SopService
from app.services.stock_service import build_low_stock_answer, parse_stock_summary


def row(name, kategori, location, qty, *, below=False, minimum=None):
    return {
        "product_id": name, "product_name": name, "kategori": kategori,
        "location": location, "qty": qty, "unit": "potong",
        "min_stock": minimum, "is_below_min": below, "track_stock": True,
    }


STOCK = {
    "success": True,
    "data": {
        "as_of": "2026-12-18T16:00:00+07:00",
        "business_date": "2026-12-18",
        "items": [
            row("Dada Atas", "potongan_ayam", "freezer", 20),
            row("Dada Atas", "potongan_ayam", "etalase", 5),
            row("Dada Bawah", "potongan_ayam", "freezer", 11),
            row("Dada Bawah", "potongan_ayam", "etalase", 0, below=True, minimum=1),
            row("Paha Atas", "potongan_ayam", "freezer", 3, below=True, minimum=10),
            row("Perkedel", "perkedel", "gudang", 0),
        ],
        "paket_availability": [],
    },
}


def backend(request: httpx.Request) -> httpx.Response:
    if request.url.path.endswith("stock-summary"):
        return httpx.Response(200, json=STOCK)
    return httpx.Response(200, json={
        "success": True,
        "data": {
            "business_date": request.url.params["date"],
            "timezone": "Asia/Jakarta",
            "total_omzet": 1250000,
            "jumlah_transaksi": 41,
        },
    })


@pytest.fixture(scope="module")
def classification():
    return ClassificationService(IntentService(), GuardrailService())


@pytest.fixture(scope="module")
def ask(classification):
    def run(text):
        async def call():
            async with create_backend_client(
                "http://backend", "token", transport=httpx.MockTransport(backend)
            ) as client:
                service = ChatService(classification, SopService(None), client)
                return await service.answer(ChatRequest(text=text, user_role="owner"))
        return asyncio.run(call())
    return run


# Wording that failed on the demo site on 18 December 2026.
@pytest.mark.parametrize("text, intent", [
    ("jumlah ayam ada berapa", "cek_stok_potongan"),
    ("jumlah ayam di freezer", "cek_stok_potongan"),
    ("mau cek ayam dong", "cek_stok_potongan"),
    ("jumlah stok ayam", "cek_stok_potongan"),
    ("stok hari ini", "cek_stok_potongan"),
    ("stok yang menipis apa aja", "cek_stok_potongan"),
    ("hari ini laku berapa", "cek_omzet"),
    ("uang masuk hari ini berapa", "cek_omzet"),
    ("cara opname stok", "tanya_sop"),
    ("minyak diganti kapan", "tanya_sop"),
    ("bagaimana cara mencatat penggorengan?", "tanya_sop"),
    ("ayam di etalase tahan berapa jam", "tanya_sop"),
])
def test_clear_questions_reach_the_right_route(ask, text, intent):
    assert ask(text).intent == intent


def test_count_question_is_answered_with_balances(ask):
    answer = ask("jumlah ayam ada berapa").answer
    assert "Dada Atas di freezer tersisa 20 potong." in answer
    assert "Perkedel" not in answer


def test_informal_sales_question_returns_total(ask):
    assert "Rp1.250.000 dengan 41 transaksi" in ask("hari ini laku berapa").answer


def test_informal_sales_question_keeps_product_filter_unsupported(ask):
    assert "belum dapat difilter" in ask("hari ini ayam laku berapa").answer


@pytest.mark.parametrize("text", [
    "pelanggan komplain ayamnya dingin",
    "fryer rusak",
    "jumlah ayam di freezer tidak sesuai",
    "stok ayam di sistem salah",
    "minyak mau habis",
])
def test_reports_stay_complaints(ask, text):
    assert ask(text).intent == "keluhan"


@pytest.mark.parametrize("text", [
    "siapa presiden indonesia",
    "berapa jumlah ayam di dunia",
    "harga ayam di pasar berapa",
    "berapa gaji karyawan",
    "prediksi stok ayam besok berapa",
    "hari ini untung berapa",
    "halo",
    "batalkan transaksi terakhir",
])
def test_rejected_questions_stay_rejected(ask, text):
    assert ask(text).intent == "out_of_scope"


# F85-01: the guardrail rejected these, recovery must not accept them again.
@pytest.mark.parametrize("text", [
    "Berapa jumlah ayam di peternakan?",
    "Berapa jumlah ayam di kebun binatang?",
    "Berapa ayam yang hidup di hutan?",
    "Berapa jumlah ayam di restoran lain?",
    "jumlah ayam di toko sebelah berapa",
    "total ayam di kfc",
    "ayam tetangga ada berapa",
    "hari ini toko sebelah laku berapa",
    "film itu laku berapa",
    "uang masuk kas masjid berapa",
    "jam buka toko buku gramedia",
    "suhu minyak bumi berapa",
])
def test_questions_about_other_places_stay_rejected(ask, text):
    assert ask(text).intent == "out_of_scope"


@pytest.mark.parametrize("reason", ["no_operational_evidence", "low_confidence"])
@pytest.mark.parametrize("text, expected", [
    ("berapa jumlah ayam", "cek_stok_potongan"),
    ("berapa jumlah ayam di pabrik", None),
    ("barang apa yang mau habis", "cek_stok_potongan"),
    ("barang apa yang mau habis di pabrik", None),
    ("tanggal 10 desember laku berapa", "cek_omzet"),
    ("pabrik itu laku berapa", None),
])
def test_one_unknown_word_blocks_recovery(text, expected, reason):
    assert recover_intent(text, "keluhan", False, reason, []) == expected


def test_catalog_names_count_as_store_words():
    question = ("jumlah lele bakar", "keluhan", False, "low_confidence")
    assert recover_intent(*question, ["Lele Bakar"]) == "cek_stok_potongan"
    assert recover_intent(*question, ["Dada Atas"]) is None


def test_domain_rejection_is_never_recovered():
    assert recover_intent(
        "berapa jumlah ayam", "cek_stok_potongan", False,
        "unsupported_forecast", [],
    ) is None


def test_supported_prediction_is_untouched(classification):
    result = classification.classify("Berapa stok ayam?", ["dada atas"])
    assert result.reason == "accepted"
    assert result.routing_intent == result.predicted_intent


def test_result_keeps_the_raw_prediction(classification):
    result = classification.classify("jumlah ayam di freezer", ["dada atas"])
    assert result.predicted_intent == "keluhan"
    assert result.routing_intent == "cek_stok_potongan"
    assert result.reason == RECOVERED_REASON


def test_missing_catalog_stays_undecided(classification):
    assert classification.classify("jumlah ayam ada berapa", None).accepted is None


@pytest.mark.parametrize("text, expected", [
    (
        "stok yang menipis apa aja",
        "Habis: Dada Bawah (etalase), Perkedel (gudang).\n"
        "Menipis: Paha Atas di freezer sisa 3 potong.",
    ),
    ("stok apa yang habis di etalase", "Habis: Dada Bawah (etalase)."),
    # F85-03: answer "what ran out" before listing low balances.
    (
        "stok apa yang habis di freezer",
        "Tidak ada stok di freezer yang tercatat habis.\n"
        "Menipis: Paha Atas di freezer sisa 3 potong.",
    ),
    (
        "ayam apa yang habis di freezer",
        "Tidak ada stok ayam di freezer yang tercatat habis.\n"
        "Menipis: Paha Atas di freezer sisa 3 potong.",
    ),
    (
        "ayam apa yang mau habis di freezer",
        "Menipis: Paha Atas di freezer sisa 3 potong.",
    ),
])
def test_low_stock_answer(text, expected):
    assert build_low_stock_answer(text, parse_stock_summary(STOCK)) == expected


@pytest.mark.parametrize("text", [
    "berapa stok ayam", "paha atas sudah habis?", "stok tepung mau habis?",
])
def test_low_stock_answer_leaves_other_questions(text):
    assert build_low_stock_answer(text, parse_stock_summary(STOCK)) is None


def test_low_stock_answer_when_everything_is_enough():
    data = {**STOCK["data"], "items": STOCK["data"]["items"][:3]}
    answer = build_low_stock_answer(
        "stok yang menipis apa aja", parse_stock_summary({**STOCK, "data": data})
    )
    assert answer == "Tidak ada stok yang habis atau di bawah batas minimum."


# F85-04: balances that could not be read must not become "nothing ran out".
ISOLATED = [
    row("Dada Atas", "potongan_ayam", "freezer", 20),
    row("Dada Atas", "potongan_ayam", "gudang", 0),  # wrong location
]
NOTE = "Catatan: sebagian data stok belum dapat ditampilkan."


def low_stock(text, items):
    data = {**STOCK["data"], "items": items}
    return build_low_stock_answer(text, parse_stock_summary({**STOCK, "data": data}))


def test_low_stock_answer_when_every_balance_is_isolated():
    assert low_stock("stok yang menipis apa aja", ISOLATED) == (
        "Belum ada data stok yang bisa dicek, jadi belum bisa dipastikan "
        "apakah ada yang habis atau menipis.\n" + NOTE
    )


@pytest.mark.parametrize("text, qty, below, expected", [
    (
        "stok yang menipis apa aja", 30, False,
        "Dari data yang bisa dicek, tidak ada stok yang habis atau di bawah "
        "batas minimum.",
    ),
    (
        "stok apa yang habis", 3, True,
        "Dari data yang bisa dicek, tidak ada stok yang tercatat habis.\n"
        "Menipis: Paha Atas di freezer sisa 3 potong.",
    ),
    ("stok apa yang habis", 0, True, "Habis: Paha Atas (freezer)."),
])
def test_low_stock_answer_with_partial_data(text, qty, below, expected):
    readable = row("Paha Atas", "potongan_ayam", "freezer", qty, below=below, minimum=10)
    assert low_stock(text, [*ISOLATED, readable]) == f"{expected}\n{NOTE}"


def test_low_stock_answer_ignores_isolated_products_outside_the_request():
    items = [*ISOLATED, row("Teh Botol", "minuman", "gudang", 5)]
    assert low_stock("minuman apa yang habis", items) == (
        "Tidak ada stok minuman yang habis atau di bawah batas minimum."
    )


def test_low_stock_answer_for_products_without_recorded_stock():
    tea = {**row("Es Teh", "minuman", None, None), "track_stock": False}
    assert low_stock("minuman apa yang habis", [*STOCK["data"]["items"], tea]) == (
        "Belum ada data stok minuman yang bisa dicek, jadi belum bisa dipastikan "
        "apakah ada yang habis atau menipis."
    )
