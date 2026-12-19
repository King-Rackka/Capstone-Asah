"""Production guardrail composition and lifecycle regression."""

from contextlib import asynccontextmanager
from unittest.mock import Mock

import pytest
from fastapi import FastAPI

from app import main
from app.services.guardrail_service import GuardrailService


@pytest.fixture
def runtime_setup(monkeypatch):
    """Isolate external I/O while exercising the actual lifespan."""
    app = FastAPI()
    app.state.chat_rag_provider = None
    intent = Mock()
    service = object()
    captured = []

    monkeypatch.setattr(
        main,
        "IntentService",
        Mock(return_value=intent),
    )

    @asynccontextmanager
    async def runtime(
        intent_service,
        *,
        guardrail=None,
        rag_provider=None,
    ):
        captured.append(
            {
                "intent_service": intent_service,
                "guardrail": guardrail,
                "rag_provider": rag_provider,
            }
        )
        yield service

    monkeypatch.setattr(main, "chat_runtime", runtime)

    return app, intent, service, captured


@pytest.mark.anyio
async def test_startup_uses_actual_guardrail_by_default(runtime_setup):
    app, intent, service, captured = runtime_setup

    async with main.lifespan(app):
        assert len(captured) == 1
        assert isinstance(
            captured[0]["guardrail"],
            GuardrailService,
        )
        assert captured[0]["intent_service"] is intent
        assert app.state.chat_service is service


@pytest.mark.anyio
async def test_startup_preserves_locked_threshold(runtime_setup):
    app, _, _, captured = runtime_setup

    async with main.lifespan(app):
        guardrail = captured[0]["guardrail"]
        assert guardrail.confidence_threshold == 0.39


@pytest.mark.anyio
async def test_guardrail_initialized_once_per_startup(
    runtime_setup,
    monkeypatch,
):
    app, _, _, captured = runtime_setup

    factory = Mock(wraps=GuardrailService)
    monkeypatch.setattr(main, "GuardrailService", factory)

    async with main.lifespan(app):
        factory.assert_called_once_with()
        assert len(captured) == 1

    async with main.lifespan(app):
        assert factory.call_count == 2
        assert len(captured) == 2

    assert captured[0]["guardrail"] is not captured[1]["guardrail"]


@pytest.mark.anyio
async def test_explicit_guardrail_override_is_preserved(
    runtime_setup,
    monkeypatch,
):
    app, _, _, captured = runtime_setup
    override = Mock()
    app.state.chat_guardrail = override

    factory = Mock(wraps=GuardrailService)
    monkeypatch.setattr(main, "GuardrailService", factory)

    async with main.lifespan(app):
        assert captured[0]["guardrail"] is override
        factory.assert_not_called()

    assert app.state.chat_guardrail is override


@pytest.mark.anyio
async def test_explicit_none_guardrail_is_not_replaced(
    runtime_setup,
    monkeypatch,
):
    app, _, _, captured = runtime_setup
    app.state.chat_guardrail = None

    factory = Mock(wraps=GuardrailService)
    monkeypatch.setattr(main, "GuardrailService", factory)

    async with main.lifespan(app):
        assert captured[0]["guardrail"] is None
        factory.assert_not_called()


@pytest.mark.anyio
async def test_explicit_rag_provider_override_remains_optional(runtime_setup):
    app, _, _, captured = runtime_setup

    async with main.lifespan(app):
        assert captured[0]["rag_provider"] is None

    provider = Mock()
    app.state.chat_rag_provider = provider

    async with main.lifespan(app):
        assert captured[1]["rag_provider"] is provider


@pytest.mark.anyio
async def test_shutdown_removes_owned_service_state(runtime_setup):
    app, intent, service, _ = runtime_setup

    async with main.lifespan(app):
        assert app.state.intent_service is intent
        assert app.state.chat_service is service

    assert not hasattr(app.state, "intent_service")
    assert not hasattr(app.state, "chat_service")
    assert not hasattr(app.state, "chat_guardrail")


@pytest.mark.anyio
async def test_guardrail_startup_failure_cleans_intent_state(
    runtime_setup,
    monkeypatch,
):
    app, _, _, captured = runtime_setup

    factory = Mock(
        side_effect=RuntimeError("Synthetic startup failure")
    )
    monkeypatch.setattr(main, "GuardrailService", factory)

    with pytest.raises(
        RuntimeError,
        match="Synthetic startup failure",
    ):
        async with main.lifespan(app):
            pytest.fail("Startup must not complete")

    assert captured == []
    assert not hasattr(app.state, "intent_service")
    assert not hasattr(app.state, "chat_service")


@pytest.fixture
def anyio_backend():
    return "asyncio"
