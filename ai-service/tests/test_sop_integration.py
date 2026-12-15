
import asyncio
from unittest.mock import AsyncMock

import pytest

from app.services import sop_service as sop_module
from app.services.sop_service import (
    SOP_UNAVAILABLE_ANSWER,
    SopResult,
    SopService,
)


QUESTION = "Bagaimana prosedur stock opname?"


def run_answer(
    service,
    text=QUESTION,
):

    return asyncio.run(
        service.answer(text)
    )


@pytest.fixture
def rag_provider():

    provider = AsyncMock()

    provider.answer.return_value = SopResult(
        answer="Jawaban berdasarkan dokumen pengujian.",
        source="rag",
        fallback=False,
    )

    return provider


def test_f47_03_sop_without_rag_provider():
    """Return a service-unavailable fallback when no provider is configured."""

    service = SopService()

    result = run_answer(service)

    assert isinstance(result, SopResult)

    assert result.answer == (
        "Maaf, layanan SOP sementara belum tersedia. "
        "Silakan coba kembali beberapa saat lagi."
    )

    assert result.source == "fallback"
    assert result.fallback is True

    assert result.answer != SOP_UNAVAILABLE_ANSWER


def test_sop_information_not_found(
    rag_provider,
):

    rag_provider.answer.return_value = None

    service = SopService(rag_provider)

    result = run_answer(service)

    assert result.answer == SOP_UNAVAILABLE_ANSWER
    assert result.source == "rag"
    assert result.fallback is False

    rag_provider.answer.assert_awaited_once_with(
        QUESTION
    )


def test_successful_rag_response(
    rag_provider,
):

    service = SopService(rag_provider)

    result = run_answer(service)

    assert result.answer == (
        "Jawaban berdasarkan dokumen pengujian."
    )

    assert result.source == "rag"
    assert result.fallback is False


def test_generation_fallback_response(
    rag_provider,
):

    rag_provider.answer.return_value = SopResult(
        answer="Maaf, layanan SOP sedang tidak tersedia.",
        source="fallback",
        fallback=True,
    )

    service = SopService(rag_provider)

    result = run_answer(service)

    assert result.source == "fallback"
    assert result.fallback is True


def test_question_whitespace_is_trimmed(
    rag_provider,
):

    service = SopService(rag_provider)

    run_answer(
        service,
        f"   {QUESTION}   ",
    )

    rag_provider.answer.assert_awaited_once_with(
        QUESTION
    )


def test_answer_whitespace_is_trimmed(
    rag_provider,
):

    rag_provider.answer.return_value = SopResult(
        answer="   Jawaban SOP pengujian.   ",
        source="rag",
        fallback=False,
    )

    service = SopService(rag_provider)

    result = run_answer(service)

    assert result.answer == (
        "Jawaban SOP pengujian."
    )


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        None,
        123,
        "a" * 2001,
    ],
)
def test_invalid_sop_input(
    text,
    rag_provider,
):

    service = SopService(rag_provider)

    with pytest.raises(ValueError):

        run_answer(
            service,
            text,
        )

    rag_provider.answer.assert_not_awaited()


def test_maximum_input_length(
    rag_provider,
):

    service = SopService(rag_provider)

    text = "a" * 2000

    result = run_answer(
        service,
        text,
    )

    assert result.source == "rag"

    rag_provider.answer.assert_awaited_once_with(
        text
    )


@pytest.mark.parametrize(
    "response",
    [
        "",
        {},
        SopResult(
            answer="",
            source="rag",
            fallback=False,
        ),
        SopResult(
            answer="   ",
            source="rag",
            fallback=False,
        ),
        SopResult(
            answer=None,
            source="rag",
            fallback=False,
        ),
        SopResult(
            answer="Test answer",
            source="unknown",
            fallback=False,
        ),
        SopResult(
            answer="Test answer",
            source="rag",
            fallback="false",
        ),
        SopResult(
            answer="Test answer",
            source="rag",
            fallback=True,
        ),
        SopResult(
            answer="Test answer",
            source="fallback",
            fallback=False,
        ),
    ],
)
def test_invalid_rag_response(
    response,
    rag_provider,
):

    rag_provider.answer.return_value = response

    service = SopService(rag_provider)

    with pytest.raises(RuntimeError):

        run_answer(service)


def test_rag_provider_failure_is_propagated(
    rag_provider,
):

    rag_provider.answer.side_effect = RuntimeError(
        "Simulated RAG provider failure"
    )

    service = SopService(rag_provider)

    with pytest.raises(
        RuntimeError,
        match="Simulated RAG provider failure",
    ):

        run_answer(service)

# ============================================================
# AI-06 — F47-02: Generation Failure Handling
# ============================================================


F47_02_FALLBACK_ANSWER = (
    "Maaf, layanan SOP sedang mengalami gangguan. "
    "Silakan coba kembali beberapa saat lagi."
)


def test_f47_02_terminal_provider_timeout_returns_fallback(
    rag_provider,
):
    """Convert a terminal provider timeout into a static fallback."""

    rag_provider.answer.side_effect = TimeoutError(
        "Simulated terminal generation timeout"
    )

    service = SopService(rag_provider)

    result = run_answer(service)

    assert isinstance(result, SopResult)
    assert result.answer == F47_02_FALLBACK_ANSWER
    assert result.source == "fallback"
    assert result.fallback is True

    assert (
        "Simulated terminal generation timeout"
        not in result.answer
    )

    rag_provider.answer.assert_awaited_once_with(
        QUESTION
    )


def test_f47_02_global_provider_deadline_returns_fallback(
    rag_provider,
    monkeypatch,
):
    """Enforce the overall RAG provider deadline."""

    monkeypatch.setattr(
        sop_module,
        "SOP_GENERATION_BUDGET_SECONDS",
        0.01,
        raising=False,
    )

    cancelled = False

    async def slow_provider(text):
        nonlocal cancelled

        try:
            await asyncio.sleep(0.05)

            return SopResult(
                answer="Late generation response.",
                source="rag",
                fallback=False,
            )

        except asyncio.CancelledError:
            cancelled = True
            raise

    rag_provider.answer.side_effect = slow_provider

    service = SopService(rag_provider)

    result = run_answer(service)

    assert isinstance(result, SopResult)
    assert result.answer == F47_02_FALLBACK_ANSWER
    assert result.source == "fallback"
    assert result.fallback is True

    assert result.answer != "Late generation response."
    assert cancelled is True

    rag_provider.answer.assert_awaited_once_with(
        QUESTION
    )


@pytest.mark.parametrize(
    "error",
    [
        RuntimeError("Unexpected runtime error"),
        TypeError("Unexpected programming error"),
        ValueError("Unexpected value error"),
    ],
    ids=[
        "runtime_error",
        "type_error",
        "value_error",
    ],
)
def test_f47_02_unexpected_errors_are_propagated(
    rag_provider,
    error,
):
    """Do not hide unexpected provider errors as fallback."""

    rag_provider.answer.side_effect = error

    service = SopService(rag_provider)

    with pytest.raises(type(error)) as exc_info:
        run_answer(service)

    assert exc_info.value is error

    rag_provider.answer.assert_awaited_once_with(
        QUESTION
    )


def test_f47_02_provider_cancellation_is_propagated(
    rag_provider,
):
    """Preserve cancellation instead of returning a fallback."""

    rag_provider.answer.side_effect = (
        asyncio.CancelledError()
    )

    service = SopService(rag_provider)

    with pytest.raises(asyncio.CancelledError):
        run_answer(service)

    rag_provider.answer.assert_awaited_once_with(
        QUESTION
    )

def test_f47_02_external_task_cancellation_propagates(
    rag_provider,
):
    """Preserve cancellation initiated by the request caller."""

    async def run():

        started = asyncio.Event()
        provider_cancelled = False

        async def pending_provider(text):
            nonlocal provider_cancelled

            started.set()

            try:
                await asyncio.Event().wait()

            except asyncio.CancelledError:
                provider_cancelled = True
                raise

        rag_provider.answer.side_effect = pending_provider

        service = SopService(rag_provider)

        task = asyncio.create_task(
            service.answer(QUESTION)
        )

        try:
            await asyncio.wait_for(
                started.wait(),
                timeout=2,
            )

            task.cancel()

            with pytest.raises(asyncio.CancelledError):
                await task

            assert task.cancelled() is True
            assert provider_cancelled is True

            rag_provider.answer.assert_awaited_once_with(
                QUESTION
            )

        finally:
            if not task.done():
                task.cancel()

                with pytest.raises(asyncio.CancelledError):
                    await task

    asyncio.run(run())

def test_f47_02_timeout_logging_hides_private_details(
    rag_provider,
    caplog,
):
    """Log timeout events without exposing provider details."""

    private_detail = "synthetic-private-provider-detail"
    private_question = "synthetic-private-sop-question"

    rag_provider.answer.side_effect = TimeoutError(
        private_detail
    )

    service = SopService(rag_provider)

    with caplog.at_level(
        "WARNING",
        logger=sop_module.__name__,
    ):
        result = run_answer(
            service,
            private_question,
        )

    assert result.answer == F47_02_FALLBACK_ANSWER
    assert result.source == "fallback"
    assert result.fallback is True

    assert (
        "SOP provider timed out; using static fallback."
        in caplog.text
    )

    assert private_detail not in caplog.text
    assert private_question not in caplog.text
    assert private_detail not in result.answer

    rag_provider.answer.assert_awaited_once_with(
        private_question
    )

# ============================================================
# AI-06 — F47-03: Missing RAG Provider
# ============================================================


def test_f47_03_distinguishes_missing_provider_from_other_outcomes(
    rag_provider,
):
    """Distinguish absent providers, missing information, and timeouts."""

    async def run():

        missing_provider_service = SopService()

        missing_provider = await missing_provider_service.answer(
            QUESTION
        )

        rag_provider.answer.return_value = None

        configured_service = SopService(
            rag_provider
        )

        information_not_found = await configured_service.answer(
            QUESTION
        )

        rag_provider.answer.side_effect = TimeoutError(
            "Simulated terminal timeout"
        )

        terminal_timeout = await configured_service.answer(
            QUESTION
        )

        # Missing provider must have its own fallback response.
        assert missing_provider.answer == (
            "Maaf, layanan SOP sementara belum tersedia. "
            "Silakan coba kembali beberapa saat lagi."
        )

        assert missing_provider.source == "fallback"
        assert missing_provider.fallback is True

        # Retrieval completed but found no relevant information.
        assert (
            information_not_found.answer
            == SOP_UNAVAILABLE_ANSWER
        )

        assert information_not_found.source == "rag"
        assert information_not_found.fallback is False

        # Preserve the terminal timeout response from F47-02.
        assert (
            terminal_timeout.answer
            == F47_02_FALLBACK_ANSWER
        )

        assert terminal_timeout.source == "fallback"
        assert terminal_timeout.fallback is True

        # All three outcomes must be distinguishable.
        assert len(
            {
                missing_provider.answer,
                information_not_found.answer,
                terminal_timeout.answer,
            }
        ) == 3

        assert rag_provider.answer.await_count == 2

        assert all(
            call.args == (QUESTION,)
            for call in rag_provider.answer.await_args_list
        )

    asyncio.run(run())
