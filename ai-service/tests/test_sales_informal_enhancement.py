"""Regression tests for informal daily sales requests."""

from datetime import date

import pytest

from app.services.sales_service import (
    _sales_scope_rejection,
    resolve_sales_period,
)


TODAY = date(2026, 12, 19)

CATALOG = [
    "Paha Atas",
    "Dada Atas",
    "Es Teh",
    "Paket Hemat",
]


@pytest.mark.parametrize(
    "question,expected_date",
    [
        (
            "duit jualan hari ini dapet berapa?",
            date(2026, 12, 19),
        ),
        (
            "omset kmrn brp?",
            date(2026, 12, 18),
        ),
        (
            "duit jualan kmrn berapa?",
            date(2026, 12, 18),
        ),
        (
            "berapa duit jualan hari ini?",
            date(2026, 12, 19),
        ),
        (
            "OMSET KMRN BRP?",
            date(2026, 12, 18),
        ),
        (
            "berapa omzet kemarin?",
            date(2026, 12, 18),
        ),
        (
            "berapa omzet kemaren?",
            date(2026, 12, 18),
        ),
        (
            "berapa omzet hari ini?",
            date(2026, 12, 19),
        ),
    ],
)
def test_supported_informal_sales(question, expected_date):
    period = resolve_sales_period(
        question,
        today=TODAY,
    )

    assert period.business_date == expected_date
    assert period.answer is None

    assert _sales_scope_rejection(
        question,
        product_names=CATALOG,
    ) is None


@pytest.mark.parametrize(
    "today,expected_date",
    [
        (
            date(2027, 1, 1),
            date(2026, 12, 31),
        ),
        (
            date(2026, 12, 1),
            date(2026, 11, 30),
        ),
        (
            date(2028, 3, 1),
            date(2028, 2, 29),
        ),
    ],
)
def test_kmrn_calendar_boundaries(today, expected_date):
    period = resolve_sales_period(
        "omset kmrn brp?",
        today=today,
    )

    assert period.business_date == expected_date
    assert period.answer is None


@pytest.mark.parametrize(
    "question",
    [
        "duit jualan ayam hari ini berapa?",
        "duit jualan paha atas kmrn berapa?",
        "duit jualan qris hari ini berapa?",
        "duit jualan tunai kmrn berapa?",
        "duit jualan toko lain hari ini berapa?",
        "duit jualan selain ayam hari ini berapa?",
        "duit jualan tanpa qris hari ini berapa?",
        "duit jualan es teh kmrn berapa?",
        "berapa keuntungan hari ini?",
        "berapa laba dari duit jualan hari ini?",
        "duit pribadi hari ini berapa?",
        "duit jualanx hari ini berapa?",
        "omset kmrnx brp?",
    ],
)
def test_unsupported_scope_remains_rejected(question):
    period = resolve_sales_period(
        question,
        today=TODAY,
    )

    assert period.business_date is not None

    rejection = _sales_scope_rejection(
        question,
        product_names=CATALOG,
    )

    assert rejection is not None


@pytest.mark.parametrize(
    "question",
    [
        "omset hari ini dan kmrn berapa?",
        "omset kmrn dan kemarin berapa?",
        "omset kmrn lusa berapa?",
        "duit jualan minggu ini berapa?",
        "duit jualan bulan ini berapa?",
        "duit jualan kmrn sampai hari ini berapa?",
        "duit jualan kmrn pagi berapa?",
        "omset kmrn tanggal 17 desember 2026 berapa?",
    ],
)
def test_unsupported_period_remains_rejected(question):
    period = resolve_sales_period(
        question,
        today=TODAY,
    )

    assert period.business_date is None
    assert period.answer is not None
