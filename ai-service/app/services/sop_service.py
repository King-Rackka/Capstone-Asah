"""Connect SOP routing to an injected RAG provider."""

import asyncio
import logging
from dataclasses import dataclass
from typing import Literal, Protocol


logger = logging.getLogger(__name__)


SopSource = Literal["rag", "fallback"]

SOP_UNAVAILABLE_ANSWER = (
    "Maaf, informasi SOP yang Anda tanyakan "
    "belum tersedia dalam dokumen SOP toko."
)

SOP_PROVIDER_UNAVAILABLE_ANSWER = (
    "Maaf, layanan SOP sementara belum tersedia. "
    "Silakan coba kembali beberapa saat lagi."
)

SOP_GENERATION_BUDGET_SECONDS = 20

SOP_GENERATION_FALLBACK_ANSWER = (
    "Maaf, layanan SOP sedang mengalami gangguan. "
    "Silakan coba kembali beberapa saat lagi."
)

@dataclass(frozen=True)
class SopResult:

    answer: str
    source: SopSource
    fallback: bool


class RagProvider(Protocol):
    """Contract for the injected SOP retrieval and generation provider."""

    async def answer(
        self,
        text: str,
    ) -> SopResult | None:
        """Return a grounded answer, a fallback, or no relevant information.

        Return a valid SopResult with source="rag" and fallback=False
        when grounded generation succeeds, including secondary-engine
        success.

        Return None only when retrieval finds no relevant information.

        Handle expected generation failures through the AI-08 failover
        mechanism. If all generation engines fail, return a valid
        SopResult with source="fallback" and fallback=True.

        A TimeoutError escaping this method represents a terminal
        provider timeout, not an individual engine timeout that still
        permits failover.

        Unexpected programming errors and cancellation must propagate.
        """
        ...

class SopService:

    def __init__(
        self,
        rag_provider: RagProvider | None = None,
    ):
        self._rag_provider = rag_provider

    @staticmethod
    def _validate_text(text: str) -> str:

        if not isinstance(text, str):
            raise ValueError(
                "Text must be a string."
            )

        text = text.strip()

        if not text:
            raise ValueError(
                "Text must not be empty."
            )

        if len(text) > 2000:
            raise ValueError(
                "Text must not exceed 2000 characters."
            )

        return text

    @staticmethod
    def _unavailable_response() -> SopResult:

        return SopResult(
            answer=SOP_UNAVAILABLE_ANSWER,
            source="rag",
            fallback=False,
        )

    @staticmethod
    def _provider_unavailable_response() -> SopResult:
        """Return a fallback when no RAG provider is configured."""

        return SopResult(
            answer=SOP_PROVIDER_UNAVAILABLE_ANSWER,
            source="fallback",
            fallback=True,
        )

    @staticmethod
    def _generation_fallback_response() -> SopResult:
        """Return a static response for terminal generation timeouts."""

        return SopResult(
            answer=SOP_GENERATION_FALLBACK_ANSWER,
            source="fallback",
            fallback=True,
        )

    @staticmethod
    def _validate_result(
        result: SopResult,
    ) -> SopResult:

        if not isinstance(result, SopResult):
            raise RuntimeError(
                "RAG provider returned an invalid result."
            )

        if (
            not isinstance(result.answer, str)
            or not result.answer.strip()
        ):
            raise RuntimeError(
                "RAG provider returned an invalid answer."
            )

        if result.source not in ("rag", "fallback"):
            raise RuntimeError(
                "RAG provider returned an invalid source."
            )

        if not isinstance(result.fallback, bool):
            raise RuntimeError(
                "RAG provider returned an invalid fallback flag."
            )

        if result.fallback != (
            result.source == "fallback"
        ):
            raise RuntimeError(
                "RAG source and fallback flag are inconsistent."
            )

        return SopResult(
            answer=result.answer.strip(),
            source=result.source,
            fallback=result.fallback,
        )

    async def answer(
        self,
        text: str,
    ) -> SopResult:
        """Resolve a SOP request within the configured generation budget."""

        text = self._validate_text(text)

        if self._rag_provider is None:
            return self._provider_unavailable_response()

        try:
            async with asyncio.timeout(
                SOP_GENERATION_BUDGET_SECONDS
            ):
                result = await self._rag_provider.answer(
                    text
                )

        except TimeoutError:
            # Handle terminal provider timeouts and budget exhaustion.
            # Never expose prompts, credentials, or raw exception details.
            logger.warning(
                "SOP provider timed out; using static fallback."
            )

            return self._generation_fallback_response()

        if result is None:
            return self._unavailable_response()

        return self._validate_result(result)
