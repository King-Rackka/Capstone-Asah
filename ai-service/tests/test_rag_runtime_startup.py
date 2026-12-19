"""Combined RAG and guardrail application lifecycle regression."""

import asyncio
import logging
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import FastAPI

from app import main
from app.services.guardrail_service import GuardrailService
from app.services.sop_service import SopResult


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def runtime_setup(monkeypatch):
    """Exercise the real lifespan with isolated runtime dependencies."""

    app = FastAPI()
    intent = Mock()
    provider = Mock()
    service = object()
    captured = []

    factory = AsyncMock(return_value=provider)

    monkeypatch.setattr(
        main,
        "IntentService",
        Mock(return_value=intent),
    )

    monkeypatch.setattr(
        main,
        "build_sop_rag_provider",
        factory,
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

    return app, intent, provider, service, factory, captured


@pytest.mark.anyio
async def test_default_rag_is_initialized(runtime_setup):
    """LC-01: Default startup creates a RAG provider."""

    app, intent, provider, service, factory, captured = runtime_setup

    async with main.lifespan(app):
        factory.assert_awaited_once()
        assert len(captured) == 1

        assert captured[0]["intent_service"] is intent
        assert captured[0]["rag_provider"] is provider

        assert isinstance(
            captured[0]["guardrail"],
            GuardrailService,
        )

        assert app.state.chat_service is service


@pytest.mark.anyio
async def test_factory_uses_reviewed_dependencies(runtime_setup):
    """LC-02: Use actual AI-08 and AI-06 contracts."""

    app, _, _, _, factory, _ = runtime_setup

    async with main.lifespan(app):
        factory.assert_awaited_once_with(
            main.CHROMA_PATH,
            failover=main.generate_sop_with_failover,
            result_factory=SopResult,
        )


@pytest.mark.anyio
async def test_factory_called_once_per_lifespan(runtime_setup):
    """LC-03: A single provider is passed into chat runtime."""

    app, _, provider, service, factory, captured = runtime_setup

    async with main.lifespan(app):
        assert app.state.chat_service is service
        assert captured[0]["rag_provider"] is provider

        for _ in range(3):
            assert app.state.chat_service is service
            assert captured[0]["rag_provider"] is provider

        assert len(captured) == 1
        factory.assert_awaited_once()


@pytest.mark.anyio
async def test_restart_initializes_new_provider(runtime_setup):
    """LC-04: Sequential lifespans build independent providers."""

    app, _, _, _, factory, captured = runtime_setup

    first = Mock()
    second = Mock()
    factory.side_effect = [first, second]

    async with main.lifespan(app):
        assert captured[0]["rag_provider"] is first

    async with main.lifespan(app):
        assert captured[1]["rag_provider"] is second

    assert factory.await_count == 2
    assert first is not second


@pytest.mark.anyio
async def test_explicit_provider_override(runtime_setup):
    """LC-05: Do not replace an injected provider."""

    app, _, _, _, factory, captured = runtime_setup

    override = Mock()
    app.state.chat_rag_provider = override

    async with main.lifespan(app):
        assert captured[0]["rag_provider"] is override
        factory.assert_not_awaited()

    assert app.state.chat_rag_provider is override


@pytest.mark.anyio
async def test_explicit_none_provider_override(runtime_setup):
    """LC-06: None explicitly disables RAG initialization."""

    app, _, _, _, factory, captured = runtime_setup

    app.state.chat_rag_provider = None

    async with main.lifespan(app):
        assert captured[0]["rag_provider"] is None
        factory.assert_not_awaited()

    assert app.state.chat_rag_provider is None


@pytest.mark.anyio
async def test_missing_guardrail_skips_rag_startup(runtime_setup):
    """LC-07: No guardrail means no default RAG initialization."""

    app, _, _, _, factory, captured = runtime_setup

    app.state.chat_guardrail = None

    async with main.lifespan(app):
        assert captured[0]["guardrail"] is None
        assert captured[0]["rag_provider"] is None
        factory.assert_not_awaited()

    assert app.state.chat_guardrail is None


@pytest.mark.anyio
async def test_rag_startup_failure_cleans_state(
    runtime_setup,
    caplog,
):
    """LC-08: Optional RAG failure must not stop mandatory services."""

    app, intent, _, service, factory, captured = runtime_setup

    synthetic_secret = "SYNTHETIC_SECRET_LC08"

    factory.side_effect = RuntimeError(
        synthetic_secret
    )

    with caplog.at_level(
        logging.WARNING,
        logger=main.__name__,
    ):
        async with main.lifespan(app):

            assert app.state.intent_service is intent
            assert app.state.chat_service is service

            assert len(captured) == 1
            assert captured[0]["intent_service"] is intent
            assert captured[0]["rag_provider"] is None

            assert isinstance(
                captured[0]["guardrail"],
                GuardrailService,
            )

            assert (
                captured[0]["guardrail"].confidence_threshold
                == 0.39
            )

    factory.assert_awaited_once()

    warnings = [
        record
        for record in caplog.records
        if record.name == main.__name__
        and record.levelno == logging.WARNING
    ]

    assert len(warnings) == 1

    assert warnings[0].getMessage() == (
        "SOP RAG initialization failed; "
        "continuing without SOP RAG provider."
    )

    assert warnings[0].exc_info is None
    assert synthetic_secret not in caplog.text

    assert not hasattr(app.state, "intent_service")
    assert not hasattr(app.state, "chat_service")
    assert not hasattr(app.state, "chat_rag_provider")


@pytest.mark.anyio
async def test_runtime_startup_failure_cleans_state(
    runtime_setup,
    monkeypatch,
):
    """LC-09: Cleanup also applies to runtime startup failures."""

    app, _, _, _, factory, _ = runtime_setup

    @asynccontextmanager
    async def failed_runtime(*args, **kwargs):
        raise RuntimeError("Synthetic runtime startup failure")
        yield

    monkeypatch.setattr(
        main,
        "chat_runtime",
        failed_runtime,
    )

    with pytest.raises(
        RuntimeError,
        match="Synthetic runtime startup failure",
    ):
        async with main.lifespan(app):
            pytest.fail("Startup must not complete")

    factory.assert_awaited_once()
    assert not hasattr(app.state, "intent_service")
    assert not hasattr(app.state, "chat_service")


@pytest.mark.anyio
async def test_normal_shutdown_cleans_owned_state(runtime_setup):
    """LC-10: Remove owned state without creating override state."""

    app, intent, _, service, factory, _ = runtime_setup

    async with main.lifespan(app):
        assert app.state.intent_service is intent
        assert app.state.chat_service is service

    factory.assert_awaited_once()

    assert not hasattr(app.state, "intent_service")
    assert not hasattr(app.state, "chat_service")
    assert not hasattr(app.state, "chat_guardrail")
    assert not hasattr(app.state, "chat_rag_provider")


@pytest.mark.anyio
async def test_rag_startup_cancellation_propagates(
    runtime_setup,
    caplog,
):
    """LC-11: Cancellation must not become degraded startup."""

    app, _, _, _, factory, captured = runtime_setup

    factory.side_effect = asyncio.CancelledError()

    with caplog.at_level(
        logging.WARNING,
        logger=main.__name__,
    ):
        with pytest.raises(asyncio.CancelledError):
            async with main.lifespan(app):
                pytest.fail(
                    "Cancelled startup must not complete"
                )

    factory.assert_awaited_once()
    assert captured == []

    assert not any(
        record.name == main.__name__
        and "SOP RAG initialization failed"
        in record.getMessage()
        for record in caplog.records
    )

    assert not hasattr(app.state, "intent_service")
    assert not hasattr(app.state, "chat_service")


@pytest.mark.anyio
async def test_restart_recovers_after_rag_startup_failure(
    runtime_setup,
):
    """LC-12: A new lifespan may recover the optional provider."""

    app, _, provider, service, factory, captured = runtime_setup

    factory.side_effect = [
        RuntimeError("Synthetic transient RAG failure"),
        provider,
    ]

    async with main.lifespan(app):
        assert app.state.chat_service is service
        assert captured[0]["rag_provider"] is None

    assert not hasattr(app.state, "intent_service")
    assert not hasattr(app.state, "chat_service")
    assert not hasattr(app.state, "chat_rag_provider")

    async with main.lifespan(app):
        assert app.state.chat_service is service
        assert captured[1]["rag_provider"] is provider

    assert factory.await_count == 2

    assert not hasattr(app.state, "intent_service")
    assert not hasattr(app.state, "chat_service")
    assert not hasattr(app.state, "chat_rag_provider")
