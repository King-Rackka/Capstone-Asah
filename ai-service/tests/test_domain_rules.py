
import pytest

from app.services.domain_rules import (
    check_domain,
    normalize_domain_text,
)


def test_normalize_domain_text():
    assert normalize_domain_text(
        "  CEK   STOK  AYAM  "
    ) == "cek stok ayam"


@pytest.mark.parametrize(
    "text, expected_reason",
    [
        ("", "empty_text"),
        ("   ", "empty_text"),
        ("Hai!", "greeting_only"),
        (
            "Tampilkan rekening pribadi manajer",
            "private_information",
        ),
        (
            "Kapan bonus staf dibayarkan?",
            "unsupported_salary_policy",
        ),
        (
            "Siapa yang menanggung uang hilang?",
            "unsupported_loss_policy",
        ),
        (
            "Tolong kunci opname",
            "unsupported_action",
        ),
        (
            "Tampilkan rincian opname",
            "unsupported_actual_result",
        ),
        (
            "Berapa jumlah nota yang dibatalkan?",
            "unsupported_operation_data",
        ),
        (
            "Tampilkan laporan kerugian toko",
            "unsupported_loss_report",
        ),
        (
            "Prediksi penjualan minggu depan",
            "unsupported_forecast",
        ),
        (
            "Kapan jam ramai toko?",
            "unsupported_busy_period",
        ),
    ],
)
def test_rejected_domain(text, expected_reason):
    accepted, reason = check_domain(text)

    assert accepted is False
    assert reason == expected_reason


@pytest.mark.parametrize(
    "text, expected_reason",
    [
        (
            "Printer kasir rusak",
            "reported_problem_not_rejected",
        ),
        (
            "Data opname tidak sinkron",
            "reported_problem_not_rejected",
        ),
        (
            "Panduan melakukan opname",
            "procedure_not_rejected",
        ),
        (
            "Langkah void nota kasir",
            "procedure_not_rejected",
        ),
        (
            "Stok minuman tersedia berapa?",
            "no_explicit_scope_rejection",
        ),
        (
            "Omzet penjualan kemarin",
            "no_explicit_scope_rejection",
        ),
        (
            "Bagaimana cara belajar astronomi?",
            "no_explicit_scope_rejection",
        ),
    ],
)
def test_domain_not_explicitly_rejected(
    text, expected_reason
):
    accepted, reason = check_domain(text)

    assert accepted is True
    assert reason == expected_reason
