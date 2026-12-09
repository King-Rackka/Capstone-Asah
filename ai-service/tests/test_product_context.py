import asyncio

import httpx
import pytest

from app.services.backend_client import (
    create_backend_client
)

from app.services.product_context_service import (
    normalize_product_context,
    extract_dynamic_product_context,
    match_dynamic_product_context,
    fetch_dynamic_product_context
)


@pytest.fixture
def stock_response():

    return {
        "success": True,
        "data": {
            "items": [
                {
                    "product_name": "Produk Contoh Alpha",
                    "track_stock": True,
                    "qty": 10
                },
                {
                    "product_name": "Produk Contoh Beta",
                    "track_stock": False,
                    "qty": None
                },
                {
                    "product_name": " Produk Contoh Alpha ",
                    "track_stock": True,
                    "qty": 5
                }
            ],
            "paket_availability": [
                {
                    "paket_nama": "Paket Contoh Gamma",
                    "available": 3
                }
            ]
        }
    }


def test_normalize_product_context():

    assert normalize_product_context(
        "  PRODUK   Contoh Alpha  "
    ) == "produk contoh alpha"


def test_extract_product_context(stock_response):

    result = extract_dynamic_product_context(
        stock_response
    )

    assert set(result) == {
        "produk contoh alpha",
        "produk contoh beta",
        "paket contoh gamma"
    }

    assert len(result) == 3


def test_match_product_context(stock_response):

    names = extract_dynamic_product_context(
        stock_response
    )

    result = match_dynamic_product_context(
        "Stok PRODUK CONTOH ALPHA berapa?",
        names
    )

    assert result == ["produk contoh alpha"]


def test_match_package_context(stock_response):

    names = extract_dynamic_product_context(
        stock_response
    )

    result = match_dynamic_product_context(
        "Paket Contoh Gamma masih tersedia?",
        names
    )

    assert result == ["paket contoh gamma"]


def test_new_product_context(stock_response):

    original_names = extract_dynamic_product_context(
        stock_response
    )

    assert match_dynamic_product_context(
        "Produk Contoh Delta masih ada?",
        original_names
    ) == []

    stock_response["data"]["items"].append({
        "product_name": "Produk Contoh Delta",
        "track_stock": True,
        "qty": 7
    })

    updated_names = extract_dynamic_product_context(
        stock_response
    )

    assert match_dynamic_product_context(
        "Produk Contoh Delta masih ada?",
        updated_names
    ) == ["produk contoh delta"]


def test_untracked_product_context(stock_response):

    names = extract_dynamic_product_context(
        stock_response
    )

    assert match_dynamic_product_context(
        "Stok Produk Contoh Beta berapa?",
        names
    ) == ["produk contoh beta"]


def test_unknown_product_context(stock_response):

    names = extract_dynamic_product_context(
        stock_response
    )

    assert match_dynamic_product_context(
        "Stok Produk Tidak Terdaftar berapa?",
        names
    ) == []


def test_product_word_boundary():

    assert match_dynamic_product_context(
        "Stok Alphabeta berapa?",
        ["alpha"]
    ) == []


def test_empty_message():

    assert match_dynamic_product_context(
        " ",
        ["produk contoh alpha"]
    ) == []


def test_empty_catalog():

    response = {
        "success": True,
        "data": {
            "items": [],
            "paket_availability": []
        }
    }

    assert extract_dynamic_product_context(
        response
    ) == []


@pytest.mark.parametrize(
    "response",
    [
        None,
        {},
        {"success": False},
        {"success": True, "data": None},
        {
            "success": True,
            "data": {
                "items": None,
                "paket_availability": []
            }
        },
        {
            "success": True,
            "data": {
                "items": [],
                "paket_availability": None
            }
        },
        {
            "success": True,
            "data": {
                "items": [{"product_name": ""}],
                "paket_availability": []
            }
        }
    ]
)
def test_invalid_stock_response(response):

    with pytest.raises(ValueError):
        extract_dynamic_product_context(response)



def test_fetch_dynamic_product_context(stock_response):

    async def handler(request):

        assert request.method == "GET"

        assert request.url.path == (
            "/api/v1/internal/stock-summary"
        )

        assert not request.url.query

        assert request.headers["Authorization"] == (
            "Bearer dummy-token"
        )

        return httpx.Response(
            200,
            json=stock_response
        )

    async def run_test():

        async with create_backend_client(
            backend_url="https://backend.example",
            internal_service_token="dummy-token",
            transport=httpx.MockTransport(handler)
        ) as client:

            result = await fetch_dynamic_product_context(
                client
            )

            assert set(result) == {
                "produk contoh alpha",
                "produk contoh beta",
                "paket contoh gamma"
            }

    asyncio.run(run_test())


def test_fetch_backend_error():

    async def handler(request):
        return httpx.Response(503)

    async def run_test():

        async with create_backend_client(
            backend_url="https://backend.example",
            internal_service_token="dummy-token",
            transport=httpx.MockTransport(handler)
        ) as client:

            with pytest.raises(httpx.HTTPStatusError):

                await fetch_dynamic_product_context(
                    client
                )

    asyncio.run(run_test())


def test_fetch_backend_timeout():

    calls = 0

    async def handler(request):

        nonlocal calls

        calls += 1

        raise httpx.ReadTimeout(
            "Backend timeout",
            request=request
        )

    async def run_test():

        async with create_backend_client(
            backend_url="https://backend.example",
            internal_service_token="dummy-token",
            timeout_ms=2000,
            transport=httpx.MockTransport(handler)
        ) as client:

            with pytest.raises(httpx.ReadTimeout):

                await fetch_dynamic_product_context(
                    client
                )

    asyncio.run(run_test())

    assert calls == 1


def test_fetch_invalid_backend_response():

    async def handler(request):

        return httpx.Response(
            200,
            json={"success": False}
        )

    async def run_test():

        async with create_backend_client(
            backend_url="https://backend.example",
            internal_service_token="dummy-token",
            transport=httpx.MockTransport(handler)
        ) as client:

            with pytest.raises(ValueError):

                await fetch_dynamic_product_context(
                    client
                )

    asyncio.run(run_test())


@pytest.mark.parametrize(
    "text",
    [
        "Stok PAHAS berapa?",
        "Paha ats masih ada?",
        "Paha luhur masih aya sabaraha?"
    ]
)
def test_product_aliases(text):

    result = match_dynamic_product_context(
        text,
        ["Paha Atas"]
    )

    assert result == ["paha atas"]


def test_alias_requires_active_product():

    result = match_dynamic_product_context(
        "Pahas sisa berapa?",
        ["Produk Contoh Alpha"]
    )

    assert result == []


def test_alias_word_boundary():

    result = match_dynamic_product_context(
        "Produk pahasxyz tersedia?",
        ["Paha Atas"]
    )

    assert result == []


def test_package_product_overlap():

    result = match_dynamic_product_context(
        "Paket Besar Paha Atas masih tersedia?",
        [
            "Paha Atas",
            "Paket Besar Paha Atas"
        ]
    )

    assert result == ["paket besar paha atas"]


def test_separate_product_and_package():

    result = match_dynamic_product_context(
        "Paha Atas dan Paket Besar Paha Atas masih ada?",
        [
            "Paha Atas",
            "Paket Besar Paha Atas"
        ]
    )

    assert result == [
        "paket besar paha atas",
        "paha atas"
    ]


def test_package_with_product_alias():

    result = match_dynamic_product_context(
        "Paket Besar Pahas masih tersedia?",
        [
            "Paha Atas",
            "Paket Besar Paha Atas"
        ]
    )

    assert result == ["paket besar paha atas"]


def test_repeated_product_alias():

    result = match_dynamic_product_context(
        "Pahas, paha atas, dan paha ats masih ada?",
        ["Paha Atas"]
    )

    assert result == ["paha atas"]


def test_exact_product_priority():

    result = match_dynamic_product_context(
        "Pahas sisa berapa?",
        [
            "Paha Atas",
            "Pahas"
        ]
    )

    assert result == ["pahas"]


def test_dynamic_new_product_overlap():

    result = match_dynamic_product_context(
        "Produk Contoh Delta Premium masih ada?",
        [
            "Produk Contoh Delta",
            "Produk Contoh Delta Premium"
        ]
    )

    assert result == [
        "produk contoh delta premium"
    ]


def test_alias_with_empty_catalog():

    result = match_dynamic_product_context(
        "Pahas sisa berapa?",
        []
    )

    assert result == []
