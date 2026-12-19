
import pytest

from app.services.guardrail_service import (
    DEFAULT_CONFIDENCE_THRESHOLD,
    GuardrailDecision,
    GuardrailService,
)


@pytest.fixture
def service():
    return GuardrailService()


def test_default_threshold(service):
    assert service.confidence_threshold == (
        DEFAULT_CONFIDENCE_THRESHOLD
    )

    assert service.confidence_threshold == 0.39


@pytest.mark.parametrize(
    "text, predicted_intent",
    [
        ("Stok ayam berapa?", "cek_stok_potongan"),
        ("Omzet kemarin?", "cek_omzet"),
        ("Cara membersihkan fryer", "tanya_sop"),
        ("Printer kasir rusak", "keluhan"),
    ],
)
def test_accepted_operational_messages(
    service, text, predicted_intent
):
    result = service.evaluate(
        text=text,
        predicted_intent=predicted_intent,
        confidence=0.90,
        product_names=[],
    )

    assert isinstance(result, GuardrailDecision)
    assert result.accepted is True
    assert result.domain_passed is True
    assert result.confidence_passed is True
    assert result.evidence_passed is True
    assert result.reason == "accepted"
    assert result.predicted_intent == predicted_intent


def test_evidence_for_any_intent(service):
    result = service.evaluate(
        text="Printer kasir rusak",
        predicted_intent="cek_omzet",
        confidence=0.80,
        product_names=[],
    )

    assert result.accepted is True
    assert result.evidence_passed is True
    assert result.predicted_intent == "cek_omzet"


@pytest.mark.parametrize(
    "confidence, expected",
    [
        (0.0, False),
        (0.38, False),
        (0.389999, False),
        (0.39, True),
        (0.40, True),
        (1.0, True),
    ],
)
def test_confidence_threshold(
    service, confidence, expected
):
    result = service.evaluate(
        text="Stok ayam berapa?",
        predicted_intent="cek_stok_potongan",
        confidence=confidence,
        product_names=[],
    )

    assert result.accepted is expected
    assert result.confidence_passed is expected

    assert result.reason == (
        "accepted" if expected else "low_confidence"
    )


@pytest.mark.parametrize(
    "text, expected_reason",
    [
        ("Halo!", "greeting_only"),
        (
            "Tolong kunci opname",
            "unsupported_action",
        ),
        (
            "Tampilkan rincian opname",
            "unsupported_actual_result",
        ),
        (
            "Prediksi penjualan minggu depan",
            "unsupported_forecast",
        ),
    ],
)
def test_explicit_domain_rejection(
    service, text, expected_reason
):
    result = service.evaluate(
        text=text,
        predicted_intent="tanya_sop",
        confidence=0.99,
        product_names=[],
    )

    assert result.accepted is False
    assert result.domain_passed is False
    assert result.reason == expected_reason


def test_missing_operational_evidence(service):
    result = service.evaluate(
        text="Belajar astronomi",
        predicted_intent="tanya_sop",
        confidence=0.95,
        product_names=[],
    )

    assert result.accepted is False
    assert result.domain_passed is True
    assert result.confidence_passed is True
    assert result.evidence_passed is False
    assert result.reason == "no_operational_evidence"


def test_dynamic_catalog_evidence(service):
    result = service.evaluate(
        text="Produk Contoh Delta",
        predicted_intent="cek_stok_potongan",
        confidence=0.75,
        product_names=["Produk Contoh Delta"],
    )

    assert result.accepted is True
    assert result.catalog_available is True
    assert result.evidence_passed is True


def test_catalog_unavailable(service):
    result = service.evaluate(
        text="Produk Contoh Delta",
        predicted_intent="cek_stok_potongan",
        confidence=0.75,
        product_names=None,
    )

    assert result.accepted is None
    assert result.catalog_available is False
    assert result.evidence_passed is None

    assert result.reason == (
        "product_context_unavailable"
    )


def test_empty_catalog_is_not_unavailable(service):
    result = service.evaluate(
        text="Produk Contoh Delta",
        predicted_intent="cek_stok_potongan",
        confidence=0.75,
        product_names=[],
    )

    assert result.accepted is False
    assert result.catalog_available is True
    assert result.evidence_passed is False
    assert result.reason == "no_operational_evidence"


def test_independent_evidence_without_catalog(service):
    result = service.evaluate(
        text="Stok produk baru berapa?",
        predicted_intent="cek_stok_potongan",
        confidence=0.80,
        product_names=None,
    )

    assert result.accepted is True
    assert result.catalog_available is False
    assert result.evidence_passed is True


def test_domain_rejection_without_catalog(service):
    result = service.evaluate(
        text="Halo!",
        predicted_intent="tanya_sop",
        confidence=0.95,
        product_names=None,
    )

    assert result.accepted is False
    assert result.reason == "greeting_only"


def test_low_confidence_without_catalog(service):
    result = service.evaluate(
        text="Produk Contoh Delta",
        predicted_intent="cek_stok_potongan",
        confidence=0.20,
        product_names=None,
    )

    assert result.accepted is False
    assert result.reason == "low_confidence"


def test_custom_threshold():
    service = GuardrailService(
        confidence_threshold=0.50
    )

    result = service.evaluate(
        text="Stok ayam berapa?",
        predicted_intent="cek_stok_potongan",
        confidence=0.45,
        product_names=[],
    )

    assert result.accepted is False
    assert result.threshold == 0.50
    assert result.reason == "low_confidence"


@pytest.mark.parametrize(
    "confidence",
    [
        -0.1,
        1.1,
        float("nan"),
        float("inf"),
        None,
        "0.8",
        True,
    ],
)
def test_invalid_confidence(service, confidence):
    with pytest.raises(ValueError):
        service.evaluate(
            text="Stok ayam berapa?",
            predicted_intent="cek_stok_potongan",
            confidence=confidence,
            product_names=[],
        )


@pytest.mark.parametrize(
    "threshold",
    [
        -0.1,
        1.1,
        float("nan"),
        float("inf"),
        None,
        "0.39",
        True,
    ],
)
def test_invalid_threshold(threshold):
    with pytest.raises(ValueError):
        GuardrailService(
            confidence_threshold=threshold
        )


@pytest.mark.parametrize(
    "predicted_intent",
    [
        "out_of_scope",
        "unknown",
        None,
        [],
    ],
)
def test_invalid_predicted_intent(
    service, predicted_intent
):
    with pytest.raises(ValueError):
        service.evaluate(
            text="Stok ayam berapa?",
            predicted_intent=predicted_intent,
            confidence=0.80,
            product_names=[],
        )


@pytest.mark.parametrize(
    "text",
    [None, 123, True],
)
def test_invalid_text(service, text):
    with pytest.raises(ValueError):
        service.evaluate(
            text=text,
            predicted_intent="cek_stok_potongan",
            confidence=0.80,
            product_names=[],
        )


def test_empty_text(service):
    result = service.evaluate(
        text="   ",
        predicted_intent="tanya_sop",
        confidence=0.90,
        product_names=[],
    )

    assert result.accepted is False
    assert result.reason == "empty_text"

@pytest.mark.parametrize(
    "text, confidence",
    [
        ("Aku tidak bisa tidur semalam", 0.95),
        ("Harga emas hari ini naik tidak?", 0.67),
        ("Cuaca besok hujan nggak", 0.66),
        ("Saya kurang sehat", 0.90),
        ("Kenapa internet di rumah lama?", 0.99),
    ],
)
def test_generic_complaint_rejected(
    service, text, confidence
):
    result = service.evaluate(
        text=text,
        predicted_intent="keluhan",
        confidence=confidence,
        product_names=[],
    )

    assert result.accepted is False
    assert result.domain_passed is True
    assert result.confidence_passed is True
    assert result.evidence_passed is False
    assert result.reason == "no_operational_evidence"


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
def test_operational_complaint_remains_accepted(
    service, text, product_names
):
    result = service.evaluate(
        text=text,
        predicted_intent="keluhan",
        confidence=0.90,
        product_names=product_names,
    )

    assert result.accepted is True
    assert result.evidence_passed is True
    assert result.reason == "accepted"


def test_missing_complaint_context_catalog_unavailable(
    service,
):
    result = service.evaluate(
        text="Produk Contoh Delta rusak",
        predicted_intent="keluhan",
        confidence=0.90,
        product_names=None,
    )

    assert result.accepted is None
    assert result.evidence_passed is None
    assert result.catalog_available is False
    assert result.reason == "product_context_unavailable"



def test_generic_money_complaint_rejected(service):
    result = service.evaluate(
        text="Uang kuliah adikku kurang",
        predicted_intent="keluhan",
        confidence=0.906377,
        product_names=[],
    )

    assert result.accepted is False
    assert result.domain_passed is True
    assert result.confidence_passed is True
    assert result.evidence_passed is False
    assert result.reason == "no_operational_evidence"


@pytest.mark.parametrize(
    "text",
    [
        "Uang kasir kurang",
        "Pembayaran QR gagal",
        "Wastafel mampet",
    ],
)
def test_extended_operational_complaint_accepted(
    service, text
):
    result = service.evaluate(
        text=text,
        predicted_intent="keluhan",
        confidence=0.95,
        product_names=[],
    )

    assert result.accepted is True
    assert result.evidence_passed is True
    assert result.reason == "accepted"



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
def test_refined_non_operational_context_rejected(
    service, text
):
    result = service.evaluate(
        text=text,
        predicted_intent="keluhan",
        confidence=0.95,
        product_names=[],
    )

    assert result.accepted is False
    assert result.domain_passed is True
    assert result.confidence_passed is True
    assert result.evidence_passed is False
    assert result.reason == "no_operational_evidence"


@pytest.mark.parametrize(
    "text",
    [
        "Uang kasir kurang",
        "Pembayaran QR di toko gagal",
        "Wastafel dapur toko mampet",
        "Tutup gelas pesanan pelanggan rusak",
    ],
)
def test_refined_operational_context_accepted(
    service, text
):
    result = service.evaluate(
        text=text,
        predicted_intent="keluhan",
        confidence=0.95,
        product_names=[],
    )

    assert result.accepted is True
    assert result.evidence_passed is True
    assert result.reason == "accepted"
