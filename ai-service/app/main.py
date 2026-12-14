from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.routers.health import router as health_router
from app.routers.intent import router as intent_router
from app.routers.sentiment import router as sentiment_router
from app.services.intent_service import IntentService


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the intent model once during application startup."""

    app.state.intent_service = IntentService()

    try:
        yield
    finally:
        del app.state.intent_service


app = FastAPI(
    title="Madani Fried Chicken AI Service",
    description="AI Service untuk chatbot Madani Fried Chicken",
    version="0.1.0",
    lifespan=lifespan,
)


app.include_router(intent_router)
app.include_router(health_router)
app.include_router(sentiment_router)


@app.get("/")
def root():
    return {"message": "MFC AI Service is running"}
