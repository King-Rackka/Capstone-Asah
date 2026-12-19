import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import CHROMA_PATH
from app.routers.chat import router as chat_router
from app.routers.health import router as health_router
from app.routers.intent import router as intent_router
from app.routers.sentiment import router as sentiment_router
from app.services.chat_runtime import chat_runtime
from app.services.guardrail_service import GuardrailService
from app.services.intent_service import IntentService
from app.services.failover_service import generate_sop_with_failover
from app.services.sop_runtime import build_sop_rag_provider
from app.services.sop_service import SopResult


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load E13, guardrail, and RAG once per application lifespan."""

    app.state.intent_service = IntentService()

    try:
        # Use the reviewed AI-09 guardrail by default.
        # Preserve explicit dependency overrides, including None,
        # so missing-guardrail tests remain fail-closed.
        if hasattr(app.state, "chat_guardrail"):
            guardrail = app.state.chat_guardrail
        else:
            guardrail = GuardrailService()

        # AI-07 RAG is optional; preserve explicit overrides.
        if hasattr(app.state, "chat_rag_provider"):
            rag_provider = app.state.chat_rag_provider
        elif guardrail is None:
            rag_provider = None
        else:
            try:
                rag_provider = await build_sop_rag_provider(
                    CHROMA_PATH,
                    failover=generate_sop_with_failover,
                    result_factory=SopResult,
                )
            except Exception:
                logger.warning(
                    "SOP RAG initialization failed; "
                    "continuing without SOP RAG provider."
                )
                rag_provider = None

        async with chat_runtime(
            app.state.intent_service,
            guardrail=guardrail,
            rag_provider=rag_provider,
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
