
import pytest

from app.services.guardrail_service import GuardrailService
from app.services.intent_evidence import extract_intent_evidence


@pytest.mark.parametrize(
    "text",
    [
        "Tabungan saya tidak cukup buat beli rumah",
        "Waktu belajar saya tidak cukup",
        "Apakah biaya sekolah saya sudah cukup?",
        "Tenaga saya tidak cukup untuk olahraga",
        "Apakah waktu liburan saya cukup?",
        "Apakah air di rumah saya cukup?",
        "Wektune ora cekap",
    ],
)
def test_weak_stock_without_operational_context(text):
    evidence = extract_intent_evidence(
        text,
        product_names=[],
    )

    assert evidence["cek_stok_potongan"] is False
    assert evidence["keluhan"] is False


@pytest.mark.parametrize(
    "text",
    [
        "Apakah stok ayam cukup untuk hari ini?",
        "Persediaan ayam di freezer masih cukup?",
        "Stok paha atas cukup untuk shift sore?",
        "Stok ayam ing gudang isih cukup?",
        "Stok toko cekap?",
    ],
)
def test_weak_stock_with_operational_context(text):
    evidence = extract_intent_evidence(
        text,
        product_names=[],
    )

    assert evidence["cek_stok_potongan"] is True


@pytest.mark.parametrize(
    "text",
    [
        "Stok ayam tidak cukup",
        "Stok toko ora cekap",
    ],
)
def test_valid_stock_complaint_preserved(text):
    evidence = extract_intent_evidence(
        text,
        product_names=[],
    )

    assert evidence["cek_stok_potongan"] is True
    assert evidence["keluhan"] is True


@pytest.mark.parametrize(
    "text, predicted_intent, expected",
    [
        (
            "Tabungan saya tidak cukup buat beli rumah, sebaiknya gimana?",
            "keluhan",
            False,
        ),
        (
            "Waktu belajar saya tidak cukup",
            "keluhan",
            False,
        ),
        (
            "Apakah biaya sekolah saya sudah cukup?",
            "cek_stok_potongan",
            False,
        ),
        (
            "Apakah stok ayam cukup untuk hari ini?",
            "cek_stok_potongan",
            True,
        ),
        (
            "Uang kasir kurang",
            "keluhan",
            True,
        ),
        (
            "Saya dapat hadiah dari GoFood",
            "keluhan",
            False,
        ),
        (
            "Berapa hasil kerja kurir GoFood teman saya?",
            "cek_omzet",
            False,
        ),
    ],
)
def test_guardrail_weak_stock_regression(
    text,
    predicted_intent,
    expected,
):
    guardrail = GuardrailService(
        confidence_threshold=0.39,
    )

    decision = guardrail.evaluate(
        text=text,
        predicted_intent=predicted_intent,
        confidence=0.90,
        product_names=[],
    )

    assert decision.accepted is expected
