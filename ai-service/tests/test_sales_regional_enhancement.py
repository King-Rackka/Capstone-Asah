"""Regression tests for regional daily sales requests."""

from datetime import date

import pytest

from app.services.sales_service import (
    RELATIVE_PATTERN,
    _sales_scope_rejection,
    resolve_sales_period,
)

from app.services.product_context_service import (
    normalize_product_context,
)


TODAY = date(2026, 12, 19)

CATALOG = [
    "Paha Atas",
    "Dada Atas",
    "Es Teh",
    "Paket Hemat",
    "Produk Baru",
]


@pytest.mark.parametrize(
    "question",
    [
        "omzet dinten ieu sabaraha?",
        "omzet dina iki pira?",
        "omset dinten ieu sabaraha?",
        "omset dina iki piro?",
        "sabaraha omzet dinten ieu?",
        "pira omzet dina iki?",
        "OMZET DINTEN IEU SABARAHA?",
        "OMZET DINA IKI PIRA?",
        "total omzet dinten ieu sabaraha?",
        "total omzet dina iki pira?",
        "omzet hari ini sabaraha?",
        "omzet hari ini pira?",
    ],
)
def test_supported_regional_sales(question):
    period = resolve_sales_period(
        question,
        today=TODAY,
    )

    assert period.business_date == TODAY
    assert period.answer is None

    assert _sales_scope_rejection(
        question,
        product_names=CATALOG,
    ) is None


@pytest.mark.parametrize(
    "question,expected_phrase",
    [
        (
            "omzet dinten ieu sabaraha?",
            "dinten ieu",
        ),
        (
            "omzet dina iki pira?",
            "dina iki",
        ),
        (
            "OMZET DINTEN IEU SABARAHA?",
            "dinten ieu",
        ),
        (
            "OMZET DINA IKI PIRA?",
            "dina iki",
        ),
    ],
)
def test_regional_date_explicitly_recognized(
    question,
    expected_phrase,
):
    normalized = normalize_product_context(question)

    matches = list(
        RELATIVE_PATTERN.finditer(normalized)
    )

    assert len(matches) == 1
    assert matches[0].group() == expected_phrase


@pytest.mark.parametrize(
    "question",
    [
        "omzet ayam dinten ieu sabaraha?",
        "omzet paha atas dina iki pira?",
        "omzet qris dinten ieu sabaraha?",
        "omzet tunai dina iki pira?",
        "omzet toko lain dinten ieu sabaraha?",
        "omzet tanpa qris dina iki pira?",
        "omzet produk baru dinten ieu sabaraha?",
        "omzet es teh dina iki pira?",
        "keuntungan dinten ieu sabaraha?",
        "laba dina iki pira?",
        "omzet dinten ieux sabaraha?",
        "omzet dina ikix pira?",
    ],
)
def test_regional_unsupported_scope(question):
    period = resolve_sales_period(
        question,
        today=TODAY,
    )

    assert period.business_date == TODAY

    rejection = _sales_scope_rejection(
        question,
        product_names=CATALOG,
    )

    assert rejection is not None


@pytest.mark.parametrize(
    "question",
    [
        "omzet dinten ieu dan kemarin sabaraha?",
        "omzet dina iki dan kmrn pira?",
        "omzet dinten ieu dan dina iki berapa?",
        "omzet hari ini dan dinten ieu sabaraha?",
        "omzet hari ini dan dina iki pira?",
        "omzet dinten ieu tanggal 17 desember 2026?",
        "omzet dina iki tanggal 17 desember 2026?",
        "omzet dinten ieu sampai kemarin sabaraha?",
        "omzet dina iki sampai kmrn pira?",
        "omzet minggu ini sabaraha?",
        "omzet bulan ini pira?",
        "omzet dinten ieu pagi sabaraha?",
        "omzet dina iki malam pira?",
    ],
)
def test_regional_unsupported_period(question):
    period = resolve_sales_period(
        question,
        today=TODAY,
    )

    assert period.business_date is None
    assert period.answer is not None


@pytest.mark.parametrize(
    "question",
    [
        "omzet dinten ieu sabaraha?",
        "omzet dina iki pira?",
    ],
)
def test_regional_date_at_year_boundary(question):
    today = date(2027, 1, 1)

    period = resolve_sales_period(
        question,
        today=today,
    )

    assert period.business_date == today
    assert period.answer is None
