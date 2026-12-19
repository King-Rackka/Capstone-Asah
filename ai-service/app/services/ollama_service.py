"""Ollama generation service with bounded asynchronous requests."""

import asyncio

import httpx

from app import config
from app.services.ollama_auth import build_ollama_connection

from app.config import (
    OLLAMA_URL,
    OLLAMA_MODEL,
    SLM_TIMEOUT_SECONDS,
)


async def generate_response_async(
    prompt: str,
    *,
    response_json_schema: dict | None = None,
) -> str:
    """Generate an Ollama response within the configured timeout.

    An optional JSON schema enables structured SOP generation.
    Ordinary generation retains its existing token budget.
    """

    if not OLLAMA_URL:
        raise ValueError("Ollama URL belum tersedia")

    if not OLLAMA_MODEL:
        raise ValueError("Model Ollama belum ditentukan")

    if SLM_TIMEOUT_SECONDS <= 0:
        raise ValueError("Timeout Ollama harus lebih dari 0")

    origin, auth = build_ollama_connection(
        OLLAMA_URL,
        config.OLLAMA_AUTH_USERNAME,
        config.OLLAMA_AUTH_PASSWORD,
    )

    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "keep_alive": "5m",
        "options": {
            "num_ctx": 4096,
            "num_predict": 128,
            "temperature": 0.3,
        },
    }

    if response_json_schema is not None:
        payload["format"] = response_json_schema
        payload["options"]["num_predict"] = 256

    # Enforce the application-level generation budget (C1).
    async with asyncio.timeout(SLM_TIMEOUT_SECONDS):
        async with httpx.AsyncClient(
            timeout=SLM_TIMEOUT_SECONDS,
            follow_redirects=False,
            trust_env=False,
            auth=auth,
        ) as client:
            response = await client.post(
                f"{origin}/api/generate",
                json=payload,
            )

            response.raise_for_status()

            result = response.json()

            if not isinstance(result, dict):
                raise RuntimeError(
                    "Format respons Ollama tidak valid"
                )

            answer = result.get("response")

            if not isinstance(answer, str):
                raise RuntimeError(
                    "Format jawaban Ollama tidak valid"
                )

            answer = answer.strip()

            if not answer:
                raise RuntimeError("Respons Ollama kosong")

            return answer


def generate_response(prompt: str) -> str:
    """Provide synchronous compatibility for existing callers."""

    return asyncio.run(generate_response_async(prompt))