
import pytest

from app.services.intent_evidence import (
    normalize_evidence_text,
    extract_intent_evidence,
    has_operational_evidence,
)


@pytest.mark.parametrize(
    "text, expected_intents",
    [
        (
            "Cek stok produk baru",
            {"cek_stok_potongan"},
        ),
        (
            "Berapa omzet kemarin?",
            {"cek_omzet"},
        ),
        (
            "Cara membersihkan fryer",
            {"tanya_sop"},
        ),
        (
            "Printer kasir rusak",
            {"keluhan"},
        ),
        (
            "Isih ana?",
            {"cek_stok_potongan"},
        ),
        (
            "Olih pira?",
            {"cek_omzet"},
        ),
        (
            "Kumaha carana ngumbah wajan?",
            {"tanya_sop"},
        ),
        (
            "Teu sinkron",
            set(),
        ),
        (
            "Stok teu sinkron",
            {"cek_stok_potongan", "keluhan"},
        ),
        (
            "Belajar astronomi",
            set(),
        ),
        (
            "Cara belajar astronomi",
            set(),
        ),
    ],
)
def test_extract_intent_evidence(
    text, expected_intents
):
    evidence = extract_intent_evidence(
        text,
        [],
    )

    active_intents = {
        intent
        for intent, matched in evidence.items()
        if matched
    }

    assert active_intents == expected_intents

    assert has_operational_evidence(
        text,
        [],
    ) == bool(expected_intents)


@pytest.mark.parametrize(
    "text, product_name",
    [
        ("pahas", "Paha Atas"),
        ("paha ats", "Paha Atas"),
        ("paha luhur", "Paha Atas"),
        ("dada bwh", "Dada Bawah"),
        ("sangu", "Nasi"),
        ("sega", "Nasi"),
        ("hayam", "Ayam"),
    ],
)
def test_product_synonyms(
    text, product_name
):
    evidence = extract_intent_evidence(
        text,
        [product_name],
    )

    assert evidence["cek_stok_potongan"] is True


def test_normalize_evidence_text():
    result = normalize_evidence_text(
        "   PAHA   ATS   "
    )

    assert result == "paha atas"


def test_dynamic_new_product():
    text = "Produk Contoh Delta"

    assert not has_operational_evidence(
        text,
        [],
    )

    evidence = extract_intent_evidence(
        text,
        ["Produk Contoh Delta"],
    )

    assert evidence["cek_stok_potongan"] is True


def test_procedure_with_dynamic_product():
    evidence = extract_intent_evidence(
        "Cara menyiapkan Produk Contoh Alpha",
        ["Produk Contoh Alpha"],
    )

    assert evidence["tanya_sop"] is True
    assert evidence["cek_stok_potongan"] is True


def test_product_word_boundary():
    evidence = extract_intent_evidence(
        "Alphabeta",
        ["Alpha"],
    )

    assert evidence["cek_stok_potongan"] is False
    assert not any(evidence.values())


def test_stock_evidence_without_catalog():
    evidence = extract_intent_evidence(
        "Stok produk baru berapa?",
        [],
    )

    assert evidence["cek_stok_potongan"] is True

@pytest.mark.parametrize(
    "text",
    [
        "Aku tidak bisa tidur semalam",
        "Harga emas hari ini naik tidak?",
        "Cuaca besok hujan nggak",
        "Saya kurang sehat",
        "Kenapa internet di rumah lama?",
        "Teu sinkron",
    ],
)
def test_generic_problem_without_operational_context(text):
    evidence = extract_intent_evidence(
        text,
        [],
    )

    assert evidence["keluhan"] is False
    assert not any(evidence.values())


@pytest.mark.parametrize(
    "text, product_names",
    [
        ("Printer kasir rusak", []),
        ("Ayam kurang matang", []),
        ("Stok teu sinkron", []),
        ("Freezer tidak dingin", []),
        ("Omzet tidak sesuai", []),
        ("Produk Contoh Delta rusak", [
            "Produk Contoh Delta",
        ]),
    ],
)
def test_complaint_with_operational_context(
    text, product_names
):
    evidence = extract_intent_evidence(
        text,
        product_names,
    )

    assert evidence["keluhan"] is True
    assert has_operational_evidence(
        text,
        product_names,
    )


def test_operational_context_without_problem():
    evidence = extract_intent_evidence(
        "Stok ayam",
        [],
    )

    assert evidence["keluhan"] is False
    assert evidence["cek_stok_potongan"] is True



@pytest.mark.parametrize(
    "text",
    [
        "Pembayaran QR gagal",
        "Tempat cuci piring tersumbat",
        "Wastafel mampet",
        "Tempat ngumbah panangan rusak",
        "Jeding mati ora ngocor",
        "Tutup gelas rusak",
    ],
)
def test_extended_complaint_operational_context(text):
    evidence = extract_intent_evidence(
        text,
        [],
    )

    assert evidence["keluhan"] is True


@pytest.mark.parametrize(
    "text",
    [
        "Uang kuliah adikku kurang",
        "Uang saya hilang",
    ],
)
def test_money_alone_is_not_complaint_context(text):
    evidence = extract_intent_evidence(
        text,
        [],
    )

    assert evidence["keluhan"] is False
    assert not any(evidence.values())


def test_money_with_cashier_context():
    evidence = extract_intent_evidence(
        "Uang kasir kurang",
        [],
    )

    assert evidence["keluhan"] is True



@pytest.mark.parametrize(
    "text",
    [
        "Wastafel di rumah saya mampet",
        "Saluran cuci piring di rumah tersumbat",
        "Pembayaran QR uang kuliah gagal",
        "Tutup gelas di rumah saya rusak",
        "Hasil ujian sekolah saya jelek",
        "Saya tidak dapat tiket konser",
    ],
)
def test_non_operational_context_evidence(text):
    evidence = extract_intent_evidence(
        text,
        [],
    )

    assert not any(evidence.values())


@pytest.mark.parametrize(
    "text",
    [
        "Uang kasir kurang",
        "Pembayaran QR di toko gagal",
        "Wastafel dapur toko mampet",
        "Tutup gelas pesanan pelanggan rusak",
    ],
)
def test_refined_complaint_context_remains_valid(text):
    evidence = extract_intent_evidence(
        text,
        [],
    )

    assert evidence["keluhan"] is True


@pytest.mark.parametrize(
    "text",
    [
        "Hasil penjualan kemarin",
        "Berapa hasil toko hari ini?",
        "Dapat berapa dari transaksi?",
    ],
)
def test_weak_revenue_with_operational_context(text):
    evidence = extract_intent_evidence(
        text,
        [],
    )

    assert evidence["cek_omzet"] is True
