"""Adapt a validator-aware generation failover provider for AI-07."""

from typing import Literal, Protocol

from app.services.sop_rag_service import (
    GroundingValidator,
)


class SopGenerationUnavailable(RuntimeError):
    """All configured generation candidates failed."""

    def __init__(self, answer: str):
        super().__init__("SOP generation unavailable.")
        self.answer = answer


class FailoverResult(Protocol):
    """Structural contract compatible with AI-08 generation results."""

    @property
    def answer(self) -> str:
        ...

    @property
    def source(self) -> Literal["rag", "fallback"]:
        ...

    @property
    def fallback(self) -> bool:
        ...

    @property
    def engine(self) -> Literal["gemini", "ollama"] | None:
        ...


class ValidatingFailoverProvider(Protocol):
    """Proposed AI-08 contract with per-candidate validation."""

    async def __call__(
        self,
        prompt: str,
        *,
        validator: GroundingValidator,
    ) -> FailoverResult:
        ...


class SopGenerationAdapter:
    """Bridge AI-07 generation to an injected AI-08 failover provider.

    Provider ordering, engine timeouts, and retry behavior remain
    the responsibility of the failover provider.
    """

    def __init__(
        self,
        failover: ValidatingFailoverProvider,
    ):
        if not callable(failover):
            raise TypeError("Failover provider must be callable.")

        self._failover = failover

    async def __call__(
        self,
        prompt: str,
        validator: GroundingValidator,
    ) -> str:

        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt must not be empty.")

        if not callable(validator):
            raise TypeError("Grounding validator must be callable.")

        result = await self._failover(
            prompt,
            validator=validator,
        )

        if (
            not isinstance(result.answer, str)
            or not result.answer.strip()
        ):
            raise RuntimeError("Invalid generation result answer.")

        if result.source not in ("rag", "fallback"):
            raise RuntimeError("Invalid generation result source.")

        if type(result.fallback) is not bool:
            raise RuntimeError("Invalid generation fallback flag.")

        if result.fallback != (result.source == "fallback"):
            raise RuntimeError("Inconsistent generation result.")

        if result.fallback:
            if result.engine is not None:
                raise RuntimeError("Invalid fallback engine.")

            # Static fallback is not grounded JSON.
            # Preserve it for the integration layer.
            raise SopGenerationUnavailable(
                result.answer.strip()
            )

        if result.engine not in ("gemini", "ollama"):
            raise RuntimeError("Invalid successful generation engine.")

        raw = result.answer.strip()

        # Defense in depth: never return an unvalidated candidate.
        # None from the validator is a valid unavailable response.
        validator(raw)

        return raw
