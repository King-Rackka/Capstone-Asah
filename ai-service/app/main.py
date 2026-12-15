from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.routers.chat import router as chat_router
from app.routers.health import router as health_router
from app.routers.intent import router as intent_router
from app.routers.sentiment import router as sentiment_router
from app.services.chat_runtime import chat_runtime
from app.services.intent_service import IntentService


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load E13 once and manage chatbot dependencies for this process."""

    app.state.intent_service = IntentService()

    try:
        # AI-09 and AI-07 providers are injected here after integration review.
        # No default accept-all guardrail or mock provider in production.
        async with chat_runtime(
            app.state.intent_service,
            guardrail=getattr(app.state, "chat_guardrail", None),
            rag_provider=getattr(app.state, "chat_rag_provider", None),
        ) as service:
            app.state.chat_service = service
            try:
                yield
            finally:
                del app.state.chat_service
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
app.include_router(chat_router)


@app.get("/")
def root():
    return {"message": "MFC AI Service is running"}
