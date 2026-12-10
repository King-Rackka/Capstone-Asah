"""Intent classification endpoint (AI-05)."""

from fastapi import APIRouter, Depends, Request

from app.schemas.intent import (
    PredictIntentRequest,
    PredictIntentResponse,
)
from app.security import require_service_token
from app.services.intent_service import IntentService


router = APIRouter(tags=["Intent Classification"])


@router.post(
    "/predict-intent",
    response_model=PredictIntentResponse,
    dependencies=[Depends(require_service_token)],
    summary="Predict user intent",
    description=(
        "Mengklasifikasikan teks ke salah satu dari empat "
        "intent menggunakan model E13."
    ),
    responses={
        401: {"description": "Invalid or missing service token"},
        503: {"description": "Service authentication unavailable"},
    },
)
def predict_intent(
    payload: PredictIntentRequest,
    request: Request,
) -> PredictIntentResponse:
    """Predict intent and return its classification confidence."""

    service: IntentService = request.app.state.intent_service

    intent, confidence = service.predict(payload.text)

    return PredictIntentResponse(
        intent=intent,
        confidence=round(confidence, 4),
    )
