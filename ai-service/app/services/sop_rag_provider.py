"""Bridge AI-07 grounded RAG results to the AI-06 SOP contract."""

from typing import Generic, Literal, Protocol, TypeVar

from app.services.sop_generation_adapter import (
    SopGenerationUnavailable,
)

from app.services.sop_rag_service import (
    SopRagService,
)


ResultT = TypeVar("ResultT")

ResultT_co = TypeVar(
    "ResultT_co",
    covariant=True,
)


class SopResultFactory(Protocol[ResultT_co]):
    """Factory supplied by the AI-06 composition root."""

    def __call__(
        self,
        *,
        answer: str,
        source: Literal["rag", "fallback"],
        fallback: bool,
    ) -> ResultT_co:
        ...


class SopRagProvider(Generic[ResultT]):
    """Expose grounded RAG through the injected AI-06 result type.

    No direct dependency on an unmerged AI-06 implementation.
    The composition root supplies the real AI-06 SopResult class.
    """

    def __init__(
        self,
        rag_service: SopRagService,
        result_factory: SopResultFactory[ResultT],
    ):
        if not callable(result_factory):
            raise TypeError(
                "SOP result factory must be callable."
            )

        self._rag_service = rag_service
        self._result_factory = result_factory

    async def answer(
        self,
        text: str,
    ) -> ResultT | None:

        try:
            grounded = await self._rag_service.answer(
                text
            )

        except SopGenerationUnavailable as exc:

            # Expected terminal failure from AI-08.
            # Static fallback must never be parsed as grounded JSON.
            return self._result_factory(
                answer=exc.answer,
                source="fallback",
                fallback=True,
            )

        if grounded is None:
            # AI-06 SopService provides the unavailable message.
            return None

        return self._result_factory(
            answer=grounded.render_answer(),
            source="rag",
            fallback=False,
        )
