"""Manage AI-06 dependencies and the shared backend HTTP client."""

import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncIterator

import httpx
from dotenv import load_dotenv

from app.services.backend_client import create_backend_client
from app.services.chat_service import ChatService
from app.services.classification_service import (
    ClassificationService,
    GuardrailEvaluator,
    IntentClassifier,
)
from app.services.sop_service import RagProvider, SopService


logger = logging.getLogger(__name__)


@asynccontextmanager
async def chat_runtime(
    intent_service: IntentClassifier,
    *,
    guardrail: GuardrailEvaluator | None = None,
    rag_provider: RagProvider | None = None,
) -> AsyncIterator[ChatService | None]:
    """Yield a ready service or None; never bypass an absent guardrail.

    The composition root must provide the reviewed guardrail.

    The RAG provider is optional. When it is not configured, SOP requests
    return a service-unavailable fallback with source="fallback" and
    fallback=True.

    Missing RAG configuration does not disable database routing, complaint
    handling, or out-of-scope handling.
    """
    if guardrail is None:
        logger.info("Chat runtime disabled: guardrail is not configured.")
        yield None
        return

    load_dotenv(override=False)
    backend_url = os.getenv("BACKEND_URL", "")
    internal_token = os.getenv("INTERNAL_SERVICE_TOKEN", "")

    try:
        timeout_ms = int(os.getenv("INTERNAL_REQUEST_TIMEOUT_MS", "2000"))
        if not 1 <= timeout_ms <= 2000:
            raise ValueError("Invalid internal timeout")
        client = create_backend_client(backend_url, internal_token, timeout_ms)
    except (ValueError, httpx.InvalidURL):
        # Do not expose configuration values or exception text.
        logger.warning("Chat runtime disabled: invalid backend configuration.")
        yield None
        return

    async with client:
        yield ChatService(
            classification_service=ClassificationService(intent_service, guardrail),
            sop_service=SopService(rag_provider),
            backend_client=client,
        )
