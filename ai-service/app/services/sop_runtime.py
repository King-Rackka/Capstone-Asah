"""Startup factory for a reusable SOP RAG provider."""

import asyncio
import os

from pathlib import Path
from typing import TypeVar

from app.services.sop_bm25_service import (
    SopBM25RetrievalService,
)
from app.services.sop_generation_adapter import (
    SopGenerationAdapter,
    ValidatingFailoverProvider,
)
from app.services.sop_rag_provider import (
    SopRagProvider,
    SopResultFactory,
)
from app.services.sop_rag_service import SopRagService
from app.services.sop_retrieval_service import (
    SopRetrievalService,
)


ResultT = TypeVar("ResultT")

WARMUP_QUERY = "Prosedur operasional toko"

RETRIEVER_ENV = "SOP_RETRIEVER_MODE"
DEFAULT_RETRIEVER_MODE = "R3"


def resolve_retriever_mode() -> str:
    """Read the configured retrieval mode at startup."""

    mode = (
        os.getenv(RETRIEVER_ENV) or ""
    ).strip().upper() or DEFAULT_RETRIEVER_MODE

    if mode not in {"R3", "R4C"}:
        raise ValueError(
            "SOP_RETRIEVER_MODE must be R3 or R4C."
        )

    return mode


async def build_sop_rag_provider(
    index_path: str | Path | None,
    *,
    failover: ValidatingFailoverProvider,
    result_factory: SopResultFactory[ResultT],
) -> SopRagProvider[ResultT]:
    """Build and warm a RAG provider once per application lifespan.

    The caller owns the provider lifecycle and must reuse the
    returned instance across requests.

    Startup does not call either generation provider.
    Initialization errors propagate to the lifecycle owner.
    """

    generation = SopGenerationAdapter(failover)

    if not callable(result_factory):
        raise TypeError("SOP result factory must be callable.")

    mode = resolve_retriever_mode()

    if mode == "R4C" and index_path is None:
        raise ValueError("R4C requires an existing SOP index path.")

    def initialize_retrieval():
        if mode == "R3":
            retrieval = SopBM25RetrievalService.from_documents()
        else:
            retrieval = SopRetrievalService.from_existing_index(
                str(index_path)
            )

        warmup = retrieval.retrieve(WARMUP_QUERY)

        if not warmup:
            raise RuntimeError(
                "SOP retrieval warmup returned no context."
            )

        return retrieval

    retrieval = await asyncio.to_thread(
        initialize_retrieval
    )

    rag_service = SopRagService(
        retrieval=retrieval,
        generate=generation,
    )

    return SopRagProvider(
        rag_service=rag_service,
        result_factory=result_factory,
    )
