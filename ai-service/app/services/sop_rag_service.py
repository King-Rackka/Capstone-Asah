"""Asynchronous SOP RAG orchestration for AI-07."""

import asyncio

from typing import (
    Callable,
    Protocol,
    Sequence,
)

from app.services.sop_document_service import (
    SopChunk,
)

from app.services.sop_grounding_service import (
    GroundedAnswer,
    build_sop_prompt,
    parse_grounded_answer,
    validate_question,
)


DEFAULT_TOP_K = 3


GroundingValidator = Callable[
    [str],
    GroundedAnswer | None,
]


class RetrievalProvider(Protocol):
    """Internal retrieval contract."""

    def retrieve(
        self,
        question: str,
        top_k: int = DEFAULT_TOP_K,
    ) -> Sequence[SopChunk]:
        ...


class GenerationProvider(Protocol):
    """Internal asynchronous generation contract."""

    async def __call__(
        self,
        prompt: str,
        validator: GroundingValidator,
    ) -> str:
        ...


class SopRagService:
    """Combine retrieval and grounded generation.

    External generation and failover behavior are
    injected independently of the retrieval pipeline.
    """

    def __init__(
        self,
        retrieval: RetrievalProvider,
        generate: GenerationProvider,
        top_k: int = DEFAULT_TOP_K,
    ):
        if type(top_k) is not int or top_k <= 0:
            raise ValueError(
                "top_k must be a positive integer."
            )

        self._retrieval = retrieval

        self._generate = generate

        self._top_k = top_k

    async def answer(
        self,
        question: str,
    ) -> GroundedAnswer | None:
        """Return a validated answer or explicit unavailable.

        Retrieval and generation failures are propagated
        to the integration layer rather than represented
        as unavailable SOP information.
        """

        question = validate_question(
            question
        )

        retrieved = await asyncio.to_thread(
            self._retrieval.retrieve,
            question,
            top_k=self._top_k,
        )

        chunks = tuple(retrieved)

        if not chunks:
            raise RuntimeError(
                "SOP retrieval returned no context."
            )

        prompt = build_sop_prompt(
            question,
            chunks,
        )

        def validator(
            raw: str,
        ) -> GroundedAnswer | None:
            return parse_grounded_answer(
                raw,
                chunks,
            )

        raw = await self._generate(
            prompt,
            validator,
        )

        # Always validate the returned output, even
        # if an injected provider skips validation.
        return validator(raw)