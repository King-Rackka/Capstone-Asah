"""Compose AI-06 routing services without reclassifying or generating DB answers."""

import httpx

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.classification_service import ClassificationService
from app.services.clarification_service import clarify_sales, clarify_stock
from app.services import sales_service
from app.services.routing_recovery import RECOVERED_REASON
from app.services.sales_service import answer_sales
from app.services.sop_service import SopService
from app.services.static_response_service import (
    build_complaint_response,
    build_out_of_scope_response,
)
from app.services.stock_service import (
    StockDataUnavailable,
    StockSnapshot,
    build_low_stock_answer,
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
        if result.accepted is not True or (
            intent != result.predicted_intent
            and result.reason != RECOVERED_REASON
        ):
            raise RuntimeError("Inconsistent classification result")

        # AI-13: ask back only when the question has no useful answer yet.
        clarified = None

        if intent == "cek_stok_potongan":
            if snapshot is None:
                raise StockDataUnavailable("Data stok backend tidak tersedia") from stock_error
            answer = build_low_stock_answer(request.text, snapshot)
            if answer is None:
                clarified = clarify_stock(request.text, snapshot)
                if clarified is None:
                    answer = build_stock_answer(request.text, snapshot)
        elif intent == "cek_omzet":
            # Lewat modul agar satu sumber tanggal WIB (dan bisa dipatok di tes).
            today = sales_service.wib_today()
            product_names = (
                snapshot.product_names if snapshot is not None else None
            )
            clarified = clarify_sales(request.text, today, product_names)
            if clarified is None:
                answer = await answer_sales(
                    request.text,
                    self._backend_client,
                    today=today,
                    product_names=product_names,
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

        if clarified is not None:
            question, clarification = clarified
            return ChatResponse(
                intent=intent, confidence=confidence, answer=question,
                source="database", fallback=False, clarification=clarification,
            )

        return ChatResponse(
            intent=intent, confidence=confidence, answer=answer,
            source="database", fallback=False,
        )
