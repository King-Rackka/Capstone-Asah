import asyncio

from google import genai
from google.genai import types

from app.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GEMINI_TIMEOUT_SECONDS,
)


async def generate_response_async(
    prompt: str,
    *,
    response_json_schema: dict | None = None,
) -> str:
    if not GEMINI_API_KEY:
        raise ValueError("Gemini API key belum tersedia")

    if not GEMINI_MODEL:
        raise ValueError("Model Gemini belum ditentukan")

    # Pembatas waktu aplikasi sesuai keputusan C1.
    async with asyncio.timeout(GEMINI_TIMEOUT_SECONDS):
        async with genai.Client(
            api_key=GEMINI_API_KEY,
            http_options=types.HttpOptions(
                timeout=GEMINI_TIMEOUT_SECONDS * 1000,
                headers={
                    "X-Server-Timeout": str(
                        max(GEMINI_TIMEOUT_SECONDS, 10)
                    )
                },
                retry_options=types.HttpRetryOptions(
                    attempts=1
                ),
            ),
        ).aio as client:
            generation_options = {}

            if response_json_schema is not None:
                generation_options["config"] = types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_json_schema=response_json_schema,
                )

            response = await client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                **generation_options,
            )

            if not response.text:
                raise RuntimeError("Respons Gemini kosong")

            return response.text


def generate_response(prompt: str) -> str:
    return asyncio.run(generate_response_async(prompt))