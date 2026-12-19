"""Health checks for Gemini and Ollama services."""

import asyncio
import logging
from typing import Literal

import httpx
from google import genai
from google.genai import types

from app import config
from app.services.ollama_auth import build_ollama_connection


logger = logging.getLogger(__name__)

EngineStatus = Literal["up", "down", "unknown"]

HEALTH_TIMEOUT_SECONDS = 3


async def check_gemini() -> EngineStatus:
    """Check Gemini model availability without generation."""

    api_key = (config.GEMINI_API_KEY or "").strip()
    model = (config.GEMINI_MODEL or "").strip()

    if not api_key or not model:
        return "unknown"

    try:
        async with asyncio.timeout(HEALTH_TIMEOUT_SECONDS):
            async with genai.Client(
                api_key=api_key,
                http_options=types.HttpOptions(
                    timeout=HEALTH_TIMEOUT_SECONDS * 1000,
                    retry_options=types.HttpRetryOptions(
                        attempts=1
                    ),
                ),
            ).aio as client:
                metadata = await client.models.get(
                    model=model
                )

                if not getattr(metadata, "name", None):
                    return "down"

                return "up"

    except Exception as exc:
        logger.warning(
            "Gemini health check failed (%s)",
            type(exc).__name__,
        )

        return "down"


async def check_ollama() -> EngineStatus:
    """Check Ollama connectivity and configured model availability."""

    url = config.OLLAMA_URL or ""
    model = (config.OLLAMA_MODEL or "").strip()

    if not url or not model:
        return "unknown"

    try:
        origin, auth = build_ollama_connection(
            url,
            config.OLLAMA_AUTH_USERNAME,
            config.OLLAMA_AUTH_PASSWORD,
        )

        async with asyncio.timeout(HEALTH_TIMEOUT_SECONDS):
            async with httpx.AsyncClient(
                timeout=HEALTH_TIMEOUT_SECONDS,
                follow_redirects=False,
                trust_env=False,
                auth=auth,
            ) as client:
                response = await client.get(
                    f"{origin}/api/tags"
                )

                response.raise_for_status()

                payload = response.json()

                if not isinstance(payload, dict):
                    return "down"

                models = payload.get("models")

                if not isinstance(models, list):
                    return "down"

                for item in models:
                    if not isinstance(item, dict):
                        continue

                    if (
                        item.get("name") == model
                        or item.get("model") == model
                    ):
                        return "up"

                return "down"

    except Exception as exc:
        logger.warning(
            "Ollama health check failed (%s)",
            type(exc).__name__,
        )

        return "down"


async def get_health(
    version: str = "0.1.0",
) -> dict:
    """Return AI Service and generation engine health status."""

    gemini_status, slm_status = await asyncio.gather(
        check_gemini(),
        check_ollama(),
    )

    return {
        "status": "ok",
        "gemini": gemini_status,
        "slm": slm_status,
        "model": (
            (config.GEMINI_MODEL or "").strip()
            or "unknown"
        ),
        "version": version,
    }