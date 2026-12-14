"""AI Service health check endpoint."""

from fastapi import APIRouter, Depends, Request

from app.schemas.health import HealthResponse
from app.security import require_service_token
from app.services.health_service import get_health


router = APIRouter(
    tags=["Health"],
)


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=200,
    dependencies=[Depends(require_service_token)],
    summary="Check AI Service health",
    description=(
        "Memeriksa status AI Service, Gemini, dan Ollama "
        "menggunakan autentikasi antar-service."
    ),
    responses={
        401: {
            "description": "Invalid or missing service token"
        },
        503: {
            "description": "Service authentication unavailable"
        },
    },
)
async def health(request: Request) -> HealthResponse:
    result = await get_health(
        version=request.app.version,
    )

    return HealthResponse(**result)
