"""Offline Ollama authentication contract tests."""

import asyncio
import base64
import json

import httpx
import pytest

from app import config
from app.services import health_service, ollama_service
from app.services.ollama_auth import build_ollama_auth


USERNAME = "dummy-test-user"
PASSWORD = "dummy-test-password"
REMOTE = "https://ollama.example.invalid"
LOCAL = "http://127.0.0.1:11434"
MODEL = "dummy-model"

EXPECTED_AUTH = (
    "Basic "
    + base64.b64encode(
        f"{USERNAME}:{PASSWORD}".encode("ascii")
    ).decode("ascii")
)


@pytest.fixture(autouse=True)
def clean_auth_configuration(monkeypatch):
    monkeypatch.setattr(
        config, "OLLAMA_AUTH_USERNAME", None
    )
    monkeypatch.setattr(
        config, "OLLAMA_AUTH_PASSWORD", None
    )


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:11434",
        "http://127.0.0.1:11434",
        "http://[::1]:11434",
    ],
)
def test_local_without_credentials(url):
    assert build_ollama_auth(
        url, None, None
    ) is None


def test_remote_https_basic_auth():
    auth = build_ollama_auth(
        REMOTE, USERNAME, PASSWORD
    )

    assert isinstance(auth, httpx.BasicAuth)

    request = httpx.Request("GET", REMOTE)

    flow = auth.auth_flow(request)
    authenticated = next(flow)

    assert (
        authenticated.headers["Authorization"]
        == EXPECTED_AUTH
    )


@pytest.mark.parametrize(
    "url,username,password",
    [
        (REMOTE, None, None),
        (REMOTE, USERNAME, None),
        (REMOTE, None, PASSWORD),
        (REMOTE, "", PASSWORD),
        (REMOTE, USERNAME, " "),
        ("http://remote.invalid", USERNAME, PASSWORD),
        ("http://remote.invalid", None, None),
        (LOCAL, USERNAME, PASSWORD),
        ("https://user:pass@remote.invalid", USERNAME, PASSWORD),
        ("https://remote.invalid?token=x", USERNAME, PASSWORD),
        ("https://remote.invalid#fragment", USERNAME, PASSWORD),
        ("ftp://remote.invalid", USERNAME, PASSWORD),
        ("https://", USERNAME, PASSWORD),
        ("https://remote.invalid:bad", USERNAME, PASSWORD),
        (REMOTE, "invalid:user", PASSWORD),
        ("http://localhost.remote.invalid", None, None),
        ("http://127.0.0.1.remote.invalid", None, None),
    ],
)
def test_invalid_auth_policy(url, username, password):
    with pytest.raises(ValueError) as exc:
        build_ollama_auth(
            url, username, password
        )

    assert PASSWORD not in str(exc.value)


def configure(monkeypatch, url, username, password):
    monkeypatch.setattr(
        config, "OLLAMA_URL", url
    )
    monkeypatch.setattr(
        config, "OLLAMA_MODEL", MODEL
    )
    monkeypatch.setattr(
        config, "OLLAMA_AUTH_USERNAME", username
    )
    monkeypatch.setattr(
        config, "OLLAMA_AUTH_PASSWORD", password
    )
    monkeypatch.setattr(
        ollama_service, "OLLAMA_URL", url
    )
    monkeypatch.setattr(
        ollama_service, "OLLAMA_MODEL", MODEL
    )
    monkeypatch.setattr(
        ollama_service, "SLM_TIMEOUT_SECONDS", 8
    )


@pytest.fixture
def transport(monkeypatch):
    state = {
        "requests": [],
        "clients": [],
        "status": 200,
        "headers": {},
    }

    original_client = httpx.AsyncClient

    async def handler(request):
        state["requests"].append(request)

        if request.url.path == "/api/tags":
            body = {
                "models": [{"name": MODEL}]
            }
        else:
            body = {
                "response": "dummy response"
            }

        return httpx.Response(
            state["status"],
            json=body,
            headers=state["headers"],
        )

    def factory(*args, **kwargs):
        state["clients"].append(kwargs.copy())

        kwargs["transport"] = (
            httpx.MockTransport(handler)
        )

        return original_client(
            *args, **kwargs
        )

    monkeypatch.setattr(
        httpx, "AsyncClient", factory
    )

    return state


@pytest.mark.parametrize(
    "url,username,password,expected",
    [
        (LOCAL, None, None, None),
        (REMOTE, USERNAME, PASSWORD, EXPECTED_AUTH),
    ],
)
def test_generation_authentication(
    monkeypatch, transport,
    url, username, password, expected,
):
    configure(
        monkeypatch, url, username, password
    )

    result = asyncio.run(
        ollama_service.generate_response_async(
            "dummy prompt"
        )
    )

    assert result == "dummy response"
    assert len(transport["requests"]) == 1

    request = transport["requests"][0]

    assert request.method == "POST"
    assert request.url.path == "/api/generate"

    assert (
        request.headers.get("Authorization")
        == expected
    )

    payload = json.loads(request.content)

    assert payload["options"]["num_predict"] == 128
    assert "format" not in payload

    client = transport["clients"][0]

    assert client["timeout"] == 8
    assert client["follow_redirects"] is False
    assert client["trust_env"] is False


@pytest.mark.parametrize(
    "url,username,password,expected",
    [
        (LOCAL, None, None, None),
        (REMOTE, USERNAME, PASSWORD, EXPECTED_AUTH),
    ],
)
def test_health_authentication(
    monkeypatch, transport,
    url, username, password, expected,
):
    configure(
        monkeypatch, url, username, password
    )

    result = asyncio.run(
        health_service.check_ollama()
    )

    assert result == "up"
    assert len(transport["requests"]) == 1

    request = transport["requests"][0]

    assert request.method == "GET"
    assert request.url.path == "/api/tags"

    assert (
        request.headers.get("Authorization")
        == expected
    )

    client = transport["clients"][0]

    assert client["timeout"] == 3
    assert client["follow_redirects"] is False
    assert client["trust_env"] is False


def test_authenticated_structured_generation(
    monkeypatch, transport,
):
    configure(
        monkeypatch, REMOTE, USERNAME, PASSWORD
    )

    schema = {
        "type": "object",
        "properties": {
            "answer": {"type": "string"}
        },
    }

    asyncio.run(
        ollama_service.generate_response_async(
            "dummy structured prompt",
            response_json_schema=schema,
        )
    )

    assert len(transport["requests"]) == 1

    request = transport["requests"][0]
    payload = json.loads(request.content)

    assert (
        request.headers["Authorization"]
        == EXPECTED_AUTH
    )

    assert payload["format"] == schema
    assert payload["options"]["num_predict"] == 256
    assert payload["options"]["num_ctx"] == 4096
    assert payload["options"]["temperature"] == 0.3


@pytest.mark.parametrize(
    "url,username,password",
    [
        (REMOTE, None, None),
        (REMOTE, USERNAME, None),
        (REMOTE, None, PASSWORD),
        ("http://remote.invalid", USERNAME, PASSWORD),
    ],
)
def test_invalid_configuration_blocks_network(
    monkeypatch, transport,
    url, username, password,
):
    configure(
        monkeypatch, url, username, password
    )

    with pytest.raises(ValueError):
        asyncio.run(
            ollama_service.generate_response_async(
                "dummy prompt"
            )
        )

    assert asyncio.run(
        health_service.check_ollama()
    ) == "down"

    assert transport["clients"] == []
    assert transport["requests"] == []


@pytest.mark.parametrize("status", [401, 403])
def test_authentication_rejected(
    monkeypatch, transport, status,
):
    configure(
        monkeypatch, REMOTE, USERNAME, PASSWORD
    )

    transport["status"] = status

    with pytest.raises(httpx.HTTPStatusError) as exc:
        asyncio.run(
            ollama_service.generate_response_async(
                "dummy prompt"
            )
        )

    assert exc.value.response.status_code == status

    assert asyncio.run(
        health_service.check_ollama()
    ) == "down"

    assert len(transport["requests"]) == 2


@pytest.mark.parametrize("status", [302, 307, 308])
def test_redirect_not_followed(
    monkeypatch, transport, status,
):
    configure(
        monkeypatch, REMOTE, USERNAME, PASSWORD
    )

    transport["status"] = status
    transport["headers"] = {
        "Location": "https://other.example.invalid"
    }

    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(
            ollama_service.generate_response_async(
                "dummy prompt"
            )
        )

    assert asyncio.run(
        health_service.check_ollama()
    ) == "down"

    assert len(transport["requests"]) == 2

    assert all(
        request.url.host == "ollama.example.invalid"
        for request in transport["requests"]
    )


def test_health_error_does_not_log_credentials(
    monkeypatch, transport, caplog,
):
    configure(
        monkeypatch, REMOTE, USERNAME, PASSWORD
    )

    transport["status"] = 401

    result = asyncio.run(
        health_service.check_ollama()
    )

    assert result == "down"
    assert USERNAME not in caplog.text
    assert PASSWORD not in caplog.text
    assert EXPECTED_AUTH not in caplog.text
