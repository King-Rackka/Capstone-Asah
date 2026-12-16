"""Compose AI-06 routing services without reclassifying or generating DB answers."""

import httpx

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.classification_service import ClassificationService
from app.services.sales_service import answer_sales
from app.services.sop_service import SopService
from app.services.static_response_service import (
    build_complaint_response,
    build_out_of_scope_response,
)
from app.services.stock_service import (
    StockDataUnavailable,
    StockSnapshot,
    build_stock_answer,
    fetch_stock_summary,
)


class ChatRoutingUnavailable(RuntimeError):
    """Guardrail could not decide; do not turn this into an OOS response."""


class ChatService:
    """Route one validated owner request using injected dependencies.

    The caller owns the backend client lifecycle. Actual guardrail and RAG
    providers are injected separately; this service never bypasses guardrail.
    """

    def __init__(
        self,
        classification_service: ClassificationService,
        sop_service: SopService,
        backend_client: httpx.AsyncClient,
    ):
        self._classification_service = classification_service
        self._sop_service = sop_service
        self._backend_client = backend_client

    async def answer(self, request: ChatRequest) -> ChatResponse:
        # Fetch at most one stock snapshot for catalog and stock answers.
        # A failed fetch is not an empty catalog; the guardrail receives None.
        snapshot: StockSnapshot | None = None
        stock_error: StockDataUnavailable | None = None
        try:
            snapshot = await fetch_stock_summary(self._backend_client)
        except StockDataUnavailable as exc:
            stock_error = exc

        result = self._classification_service.classify(
            request.text,
            product_names=snapshot.product_names if snapshot is not None else None,
        )
        # Preserve raw classifier confidence for supported intents.
        # OOS responses do not expose classifier confidence.
        confidence = result.confidence
        intent = result.routing_intent
        if result.accepted is None:
            raise ChatRoutingUnavailable("Keputusan guardrail tidak tersedia") from stock_error
        if result.accepted is False:
            if intent != "out_of_scope":
                raise RuntimeError("Inconsistent guardrail rejection")
            return build_out_of_scope_response()
        if result.accepted is not True or intent != result.predicted_intent:
            raise RuntimeError("Inconsistent classification result")

        if intent == "cek_stok_potongan":
            if snapshot is None:
                raise StockDataUnavailable("Data stok backend tidak tersedia") from stock_error
            answer = build_stock_answer(request.text, snapshot)
        elif intent == "cek_omzet":
            answer = await answer_sales(
                request.text,
                self._backend_client,
                product_names=(
                    snapshot.product_names
                    if snapshot is not None
                    else None
                ),
            )
        elif intent == "tanya_sop":
            sop = await self._sop_service.answer(request.text)
            return ChatResponse(
                intent="tanya_sop", confidence=confidence, answer=sop.answer,
                source=sop.source, fallback=sop.fallback,
            )
        elif intent == "keluhan":
            return build_complaint_response(confidence)
        else:
            raise RuntimeError("Unsupported routing intent")

        return ChatResponse(
            intent=intent, confidence=confidence, answer=answer,
            source="database", fallback=False,
        )
