"""Unit tests for Gemini-Ollama generation failover."""

import asyncio
from unittest.mock import AsyncMock

import httpx
import pytest

from app.services import failover_service


PROMPT = "Jelaskan prosedur berdasarkan konteks SOP."


@pytest.fixture
def mock_providers(monkeypatch):
    """Replace real providers with asynchronous mocks."""

    gemini = AsyncMock(
        return_value="Jawaban Gemini"
    )

    ollama = AsyncMock(
        return_value="Jawaban Ollama"
    )

    monkeypatch.setattr(
        failover_service.gemini_service,
        "generate_response_async",
        gemini,
    )

    monkeypatch.setattr(
        failover_service.ollama_service,
        "generate_response_async",
        ollama,
    )

    return gemini, ollama


def test_gemini_success(mock_providers):
    gemini, ollama = mock_providers

    result = asyncio.run(
        failover_service.generate_with_failover(PROMPT)
    )

    assert isinstance(
        result,
        failover_service.GenerationResult,
    )

    assert result.answer == "Jawaban Gemini"
    assert result.source == "rag"
    assert result.fallback is False
    assert result.engine == "gemini"

    gemini.assert_awaited_once_with(PROMPT)
    ollama.assert_not_awaited()


@pytest.mark.parametrize(
    "error",
    [
        TimeoutError("Gemini timeout"),
        RuntimeError("Gemini unavailable"),
        ValueError("Invalid Gemini configuration"),
        httpx.ConnectError("Connection failed"),
    ],
)
def test_gemini_failure_ollama_success(
    mock_providers,
    error,
):
    gemini, ollama = mock_providers

    gemini.side_effect = error

    result = asyncio.run(
        failover_service.generate_with_failover(PROMPT)
    )

    assert result.answer == "Jawaban Ollama"
    assert result.source == "rag"
    assert result.fallback is False
    assert result.engine == "ollama"

    gemini.assert_awaited_once_with(PROMPT)
    ollama.assert_awaited_once_with(PROMPT)


@pytest.mark.parametrize(
    "answer",
    [
        None,
        "",
        "   ",
        123,
    ],
)
def test_invalid_gemini_answer(
    mock_providers,
    answer,
):
    gemini, ollama = mock_providers

    gemini.return_value = answer

    result = asyncio.run(
        failover_service.generate_with_failover(PROMPT)
    )

    assert result.answer == "Jawaban Ollama"
    assert result.source == "rag"
    assert result.fallback is False
    assert result.engine == "ollama"

    gemini.assert_awaited_once_with(PROMPT)
    ollama.assert_awaited_once_with(PROMPT)


def test_both_providers_fail(mock_providers):
    gemini, ollama = mock_providers

    gemini.side_effect = TimeoutError(
        "Gemini timeout"
    )

    ollama.side_effect = httpx.ConnectError(
        "Ollama unavailable"
    )

    result = asyncio.run(
        failover_service.generate_with_failover(PROMPT)
    )

    assert result.answer == (
        failover_service.FALLBACK_RESPONSE
    )

    assert result.source == "fallback"
    assert result.fallback is True
    assert result.engine is None

    gemini.assert_awaited_once_with(PROMPT)
    ollama.assert_awaited_once_with(PROMPT)


@pytest.mark.parametrize(
    "answer",
    [
        None,
        "",
        "   ",
        123,
    ],
)
def test_invalid_ollama_answer(
    mock_providers,
    answer,
):
    gemini, ollama = mock_providers

    gemini.side_effect = RuntimeError(
        "Gemini unavailable"
    )

    ollama.return_value = answer

    result = asyncio.run(
        failover_service.generate_with_failover(PROMPT)
    )

    assert result.answer == (
        failover_service.FALLBACK_RESPONSE
    )

    assert result.source == "fallback"
    assert result.fallback is True
    assert result.engine is None

    gemini.assert_awaited_once_with(PROMPT)
    ollama.assert_awaited_once_with(PROMPT)


@pytest.mark.parametrize(
    "prompt",
    [
        None,
        "",
        "   ",
    ],
)
def test_invalid_prompt(mock_providers, prompt):
    gemini, ollama = mock_providers

    with pytest.raises(ValueError):
        asyncio.run(
            failover_service.generate_with_failover(
                prompt
            )
        )

    gemini.assert_not_awaited()
    ollama.assert_not_awaited()


def test_gemini_cancellation_propagates(
    mock_providers,
):
    gemini, ollama = mock_providers

    gemini.side_effect = asyncio.CancelledError()

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(
            failover_service.generate_with_failover(
                PROMPT
            )
        )

    gemini.assert_awaited_once_with(PROMPT)
    ollama.assert_not_awaited()


def test_ollama_cancellation_propagates(
    mock_providers,
):
    gemini, ollama = mock_providers

    gemini.side_effect = RuntimeError(
        "Gemini unavailable"
    )

    ollama.side_effect = asyncio.CancelledError()

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(
            failover_service.generate_with_failover(
                PROMPT
            )
        )

    gemini.assert_awaited_once_with(PROMPT)
    ollama.assert_awaited_once_with(PROMPT)

# Validator-aware generation regression tests.


@pytest.mark.parametrize(
    "validated",
    [object(), None],
    ids=["grounded_answer", "unavailable"],
)
def test_validator_accepts_gemini(mock_providers, validated):
    gemini, ollama = mock_providers
    gemini.return_value = "  Jawaban Gemini  "
    calls = []

    def validator(answer):
        calls.append(answer)
        return validated

    result = asyncio.run(
        failover_service.generate_with_failover(
            PROMPT,
            validator=validator,
        )
    )

    assert result.answer == "Jawaban Gemini"
    assert result.source == "rag"
    assert result.fallback is False
    assert result.engine == "gemini"
    assert calls == ["Jawaban Gemini"]

    gemini.assert_awaited_once_with(PROMPT)
    ollama.assert_not_awaited()


def test_validator_rejects_gemini_accepts_ollama(mock_providers):
    gemini, ollama = mock_providers
    calls = []

    def validator(answer):
        calls.append(answer)

        if answer == "Jawaban Gemini":
            raise ValueError("Invalid grounded answer")

        return object()

    result = asyncio.run(
        failover_service.generate_with_failover(
            PROMPT,
            validator=validator,
        )
    )

    assert result.answer == "Jawaban Ollama"
    assert result.source == "rag"
    assert result.fallback is False
    assert result.engine == "ollama"
    assert calls == ["Jawaban Gemini", "Jawaban Ollama"]

    gemini.assert_awaited_once_with(PROMPT)
    ollama.assert_awaited_once_with(PROMPT)


def test_validator_rejects_both_candidates(mock_providers):
    gemini, ollama = mock_providers
    calls = []

    def validator(answer):
        calls.append(answer)
        raise ValueError("Invalid grounded answer")

    result = asyncio.run(
        failover_service.generate_with_failover(
            PROMPT,
            validator=validator,
        )
    )

    assert result.answer == failover_service.FALLBACK_RESPONSE
    assert result.source == "fallback"
    assert result.fallback is True
    assert result.engine is None
    assert calls == ["Jawaban Gemini", "Jawaban Ollama"]

    gemini.assert_awaited_once_with(PROMPT)
    ollama.assert_awaited_once_with(PROMPT)


def test_validator_skips_invalid_provider_output(mock_providers):
    gemini, ollama = mock_providers
    gemini.return_value = "   "
    calls = []

    def validator(answer):
        calls.append(answer)
        return object()

    result = asyncio.run(
        failover_service.generate_with_failover(
            PROMPT,
            validator=validator,
        )
    )

    assert result.answer == "Jawaban Ollama"
    assert result.source == "rag"
    assert result.fallback is False
    assert result.engine == "ollama"
    assert calls == ["Jawaban Ollama"]

    gemini.assert_awaited_once_with(PROMPT)
    ollama.assert_awaited_once_with(PROMPT)


def test_validator_non_callable_rejected(mock_providers):
    gemini, ollama = mock_providers

    with pytest.raises(
        TypeError,
        match="validator must be callable",
    ):
        asyncio.run(
            failover_service.generate_with_failover(
                PROMPT,
                validator=123,
            )
        )

    gemini.assert_not_awaited()
    ollama.assert_not_awaited()


def test_validator_cancellation_propagates(mock_providers):
    gemini, ollama = mock_providers

    def validator(answer):
        raise asyncio.CancelledError()

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(
            failover_service.generate_with_failover(
                PROMPT,
                validator=validator,
            )
        )

    gemini.assert_awaited_once_with(PROMPT)
    ollama.assert_not_awaited()


def test_validator_unexpected_error_propagates(mock_providers):
    gemini, ollama = mock_providers

    def validator(answer):
        raise RuntimeError("Unexpected validator failure")

    with pytest.raises(
        RuntimeError,
        match="Unexpected validator failure",
    ):
        asyncio.run(
            failover_service.generate_with_failover(
                PROMPT,
                validator=validator,
            )
        )

    gemini.assert_awaited_once_with(PROMPT)
    ollama.assert_not_awaited()


def test_validator_ollama_rejected_after_gemini_failure(
    mock_providers,
):
    gemini, ollama = mock_providers
    gemini.side_effect = TimeoutError("Gemini timeout")
    calls = []

    def validator(answer):
        calls.append(answer)
        raise ValueError("Invalid grounded answer")

    result = asyncio.run(
        failover_service.generate_with_failover(
            PROMPT,
            validator=validator,
        )
    )

    assert result.answer == failover_service.FALLBACK_RESPONSE
    assert result.source == "fallback"
    assert result.fallback is True
    assert result.engine is None
    assert calls == ["Jawaban Ollama"]

    gemini.assert_awaited_once_with(PROMPT)
    ollama.assert_awaited_once_with(PROMPT)