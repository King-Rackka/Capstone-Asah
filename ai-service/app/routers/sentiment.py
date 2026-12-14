
import logging

from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas.sentiment import (
    SentimentRequest,
    SentimentResponse,
)
from app.security import require_service_token
from app.services.sentiment_model_loader import (
    SentimentModelUnavailableError,
    get_sentiment_service,
)


logger = logging.getLogger(__name__)

router = APIRouter(tags=["Sentiment Analysis"])


@router.post(
    "/analyze-sentiment",
    response_model=SentimentResponse,
    dependencies=[Depends(require_service_token)],
    summary="Analyze customer review sentiment",
    description=(
        "Classify a customer review into positive or "
        "negative sentiment and return model confidence."
    ),
    responses={
        401: {
            "description": "Invalid or missing service token"
        },
        500: {
            "description": "Sentiment analysis failed"
        },
        503: {
            "description": "Sentiment service unavailable"
        },
    },
)
def analyze_sentiment(
    request: SentimentRequest,
) -> SentimentResponse:
    try:
        service = get_sentiment_service()

    except SentimentModelUnavailableError:
        logger.warning("Sentiment model unavailable")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Sentiment model is unavailable",
        ) from None

    try:
        return service.analyze(request.text)

    except Exception as exc:
        logger.error(
            "Sentiment inference failed: %s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Sentiment analysis failed",
        ) from None
