"""Endpoint tests for the AI Service health contract."""

from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import app
from app.routers import health as health_router_module
from app.services import health_service


client = TestClient(app)

TEST_TOKEN = "test-ai-service-token"

VALID_HEADERS = {
    "Authorization": f"Bearer {TEST_TOKEN}"
}


@pytest.fixture(autouse=True)
def configure_service_token(monkeypatch):
    """Use a dummy service token for endpoint tests."""

    monkeypatch.setattr(
        config,
        "AI_SERVICE_TOKEN",
        TEST_TOKEN,
    )


@pytest.mark.parametrize(
    "gemini_status",
    ["up", "down", "unknown"],
)
@pytest.mark.parametrize(
    "slm_status",
    ["up", "down", "unknown"],
)
def test_health_endpoint(
    monkeypatch,
    gemini_status,
    slm_status,
):
    """Verify all supported provider status combinations."""

    gemini = AsyncMock(
        return_value=gemini_status
    )

    ollama = AsyncMock(
        return_value=slm_status
    )

    monkeypatch.setattr(
        health_service,
        "check_gemini",
        gemini,
    )

    monkeypatch.setattr(
        health_service,
        "check_ollama",
        ollama,
    )

    monkeypatch.setattr(
        health_service.config,
        "GEMINI_MODEL",
        "dummy-gemini-model",
    )

    response = client.get(
        "/health",
        headers=VALID_HEADERS,
    )

    assert response.status_code == 200

    assert response.json() == {
        "status": "ok",
        "gemini": gemini_status,
        "slm": slm_status,
        "model": "dummy-gemini-model",
        "version": app.version,
    }

    gemini.assert_awaited_once()
    ollama.assert_awaited_once()


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer wrong-token"},
        {"Authorization": "Basic invalid-token"},
        {"Authorization": "Bearer"},
    ],
    ids=[
        "missing-token",
        "wrong-token",
        "wrong-scheme",
        "empty-bearer",
    ],
)
def test_health_unauthorized(
    monkeypatch,
    headers,
):
    """Reject unauthorized requests before provider checks."""

    health_mock = AsyncMock()

    monkeypatch.setattr(
        health_router_module,
        "get_health",
        health_mock,
    )

    response = client.get(
        "/health",
        headers=headers,
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Invalid or missing service token."
    }

    assert (
        response.headers["WWW-Authenticate"]
        == "Bearer"
    )

    health_mock.assert_not_called()
    health_mock.assert_not_awaited()


@pytest.mark.parametrize(
    "headers",
    [
        {},
        VALID_HEADERS,
    ],
    ids=[
        "without-request-token",
        "with-request-token",
    ],
)
def test_health_unconfigured_server_token(
    monkeypatch,
    headers,
):
    """Return 503 if server authentication is unavailable."""

    monkeypatch.setattr(
        config,
        "AI_SERVICE_TOKEN",
        None,
    )

    health_mock = AsyncMock()

    monkeypatch.setattr(
        health_router_module,
        "get_health",
        health_mock,
    )

    response = client.get(
        "/health",
        headers=headers,
    )

    assert response.status_code == 503

    assert response.json() == {
        "detail": (
            "Service authentication is not configured."
        )
    }

    health_mock.assert_not_called()
    health_mock.assert_not_awaited()


def test_root_remains_public(monkeypatch):
    """Keep the root endpoint available for deployment probes."""

    monkeypatch.setattr(
        config,
        "AI_SERVICE_TOKEN",
        None,
    )

    health_mock = AsyncMock()

    monkeypatch.setattr(
        health_router_module,
        "get_health",
        health_mock,
    )

    response = client.get("/")

    assert response.status_code == 200

    assert response.json() == {
        "message": "MFC AI Service is running"
    }

    health_mock.assert_not_called()
    health_mock.assert_not_awaited()


def test_health_openapi():
    """Verify the health schema and authentication contract."""

    response = client.get("/openapi.json")

    assert response.status_code == 200

    schema = response.json()

    assert "/health" in schema["paths"]

    health_operation = (
        schema["paths"]["/health"]["get"]
    )

    assert "200" in health_operation["responses"]
    assert "401" in health_operation["responses"]
    assert "503" in health_operation["responses"]

    response_schema = (
        health_operation["responses"]["200"]
        ["content"]["application/json"]["schema"]
    )

    assert response_schema["$ref"] == (
        "#/components/schemas/HealthResponse"
    )

    assert {"AIServiceBearer": []} in (
        health_operation["security"]
    )

    security_scheme = (
        schema["components"]["securitySchemes"]
        ["AIServiceBearer"]
    )

    assert security_scheme["type"] == "http"
    assert security_scheme["scheme"] == "bearer"

    root_operation = schema["paths"]["/"]["get"]

    assert not root_operation.get("security")