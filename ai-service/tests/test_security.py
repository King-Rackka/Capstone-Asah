
import pytest

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app import config
from app.security import require_service_token


app = FastAPI()


@app.get(
    "/protected",
    dependencies=[Depends(require_service_token)],
)
def protected():
    return {"authenticated": True}


client = TestClient(app)


@pytest.fixture(autouse=True)
def configure_token(monkeypatch):
    monkeypatch.setattr(
        config,
        "AI_SERVICE_TOKEN",
        "dummy-service-token",
    )


def test_valid_service_token():
    response = client.get(
        "/protected",
        headers={
            "Authorization": "Bearer dummy-service-token"
        },
    )

    assert response.status_code == 200
    assert response.json() == {"authenticated": True}


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer wrong-token"},
        {"Authorization": "Basic dummy-service-token"},
        {"Authorization": "Bearer"},
    ],
)
def test_invalid_service_token(headers):
    response = client.get(
        "/protected",
        headers=headers,
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer dummy-service-token"},
    ],
)
def test_missing_server_token(monkeypatch, headers):
    monkeypatch.setattr(
        config,
        "AI_SERVICE_TOKEN",
        "",
    )

    response = client.get(
        "/protected",
        headers=headers,
    )

    assert response.status_code == 503
