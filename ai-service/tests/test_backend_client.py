
import asyncio

import httpx
import pytest

from app.services.backend_client import (
    normalize_backend_url,
    create_backend_client
)


@pytest.mark.parametrize(
    "url",
    [
        "https://backend.example",
        "https://backend.example/",
        "https://backend.example/api/v1",
        "https://backend.example/api/v1/"
    ]
)
def test_normalize_backend_url(url):

    assert normalize_backend_url(url) == (
        "https://backend.example/api/v1/"
    )


@pytest.mark.parametrize(
    "url",
    [
        "",
        " ",
        "backend.example",
        "ftp://backend.example",
        "https://backend.example/invalid"
    ]
)
def test_invalid_backend_url(url):

    with pytest.raises(ValueError):
        normalize_backend_url(url)


def test_missing_internal_token():

    with pytest.raises(ValueError):
        create_backend_client(
            backend_url="https://backend.example",
            internal_service_token=""
        )


@pytest.mark.parametrize("timeout_ms", [0, -100])
def test_invalid_timeout(timeout_ms):

    with pytest.raises(ValueError):
        create_backend_client(
            backend_url="https://backend.example",
            internal_service_token="dummy-token",
            timeout_ms=timeout_ms
        )


def test_backend_client_request():

    async def handler(request):

        assert request.method == "GET"

        assert request.url.path == (
            "/api/v1/internal/stock-summary"
        )

        assert not request.url.query

        assert request.headers["Authorization"] == (
            "Bearer dummy-token"
        )

        assert request.extensions["timeout"]["read"] == 2.0

        return httpx.Response(
            200,
            json={"success": True}
        )

    async def run_test():

        async with create_backend_client(
            backend_url="https://backend.example",
            internal_service_token="dummy-token",
            transport=httpx.MockTransport(handler)
        ) as client:

            response = await client.get(
                "internal/stock-summary"
            )

            assert response.status_code == 200
            assert response.json()["success"] is True

    asyncio.run(run_test())


def test_backend_timeout_without_retry():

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
            transport=httpx.MockTransport(handler)
        ) as client:

            with pytest.raises(httpx.ReadTimeout):

                await client.get(
                    "internal/stock-summary"
                )

    asyncio.run(run_test())

    assert calls == 1
