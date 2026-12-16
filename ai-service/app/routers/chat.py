"""Authenticated chatbot endpoint (AI-06)."""

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.schemas.chat import ChatRequest, ChatResponse
from app.security import require_service_token
from app.services.chat_service import ChatRoutingUnavailable, ChatService
from app.services.sales_service import SalesDataUnavailable
from app.services.stock_service import StockDataUnavailable


router = APIRouter(tags=["Chatbot"])


@router.post(
    "/chat",
    response_model=ChatResponse,
    dependencies=[Depends(require_service_token)],
    summary="Chat with Madani Fried Chicken assistant",
    responses={
        401: {"description": "Invalid or missing service token"},
        503: {"description": "Chat, authentication, or backend unavailable"},
    },
)
async def chat(payload: ChatRequest, request: Request) -> ChatResponse:
    """Delegate an authenticated owner request to the routing service."""
    service: ChatService | None = getattr(request.app.state, "chat_service", None)
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "CHAT_UNAVAILABLE",
                "message": "Layanan chatbot belum tersedia.",
            },
        )

    # Provisional C4 mapping; confirm status and error envelope with FS.
    try:
        return await service.answer(payload)
    except (StockDataUnavailable, SalesDataUnavailable):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "BACKEND_UNAVAILABLE",
                "message": "Data backend belum tersedia. Silakan coba lagi.",
            },
        ) from None
    except ChatRoutingUnavailable:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "CHAT_UNAVAILABLE",
                "message": "Layanan chatbot belum tersedia. Silakan coba lagi.",
            },
        ) from None
