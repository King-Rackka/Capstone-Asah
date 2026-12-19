"""Generation failover service for SOP-based chatbot responses."""

import logging
from dataclasses import dataclass
from typing import Callable, Literal

from app.services import gemini_service, ollama_service


logger = logging.getLogger(__name__)


FALLBACK_RESPONSE = (
    "Mohon maaf, layanan AI sedang mengalami gangguan. "
    "Silakan coba kembali beberapa saat lagi."
)


SOP_RESPONSE_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {
            "type": "string",
            "enum": ["answered", "unavailable"],
        },
        "answer": {"type": "string"},
        "evidence": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "chunk_id": {"type": "string"},
                    "quote": {"type": "string"},
                },
                "required": ["chunk_id", "quote"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["status", "answer", "evidence"],
    "additionalProperties": False,
}


@dataclass(frozen=True)
class GenerationResult:
    """Result of the generation failover process."""

    answer: str
    source: Literal["rag", "fallback"]
    fallback: bool
    engine: Literal["gemini", "ollama"] | None


async def generate_with_failover(
    prompt: str,
    *,
    validator: Callable[[str], object] | None = None,
    gemini_response_json_schema: dict | None = None,
    ollama_response_json_schema: dict | None = None,
) -> GenerationResult:
    """Try Gemini, then Ollama, then a static fallback response.

    An optional synchronous validator checks each non-empty
    generation candidate before it is accepted.

    Optional provider-specific JSON schemas enable
    structured generation without changing ordinary calls.

    The validator's return value is intentionally ignored.
    Returning None can represent a valid unavailable response.
    A ValueError rejects the candidate and continues failover.

    Unexpected validator exceptions and cancellation propagate
    to the caller. The static fallback is never validated.
    """

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt tidak boleh kosong")

    if validator is not None and not callable(validator):
        raise TypeError("validator must be callable")

    providers = (
        (
            "gemini",
            gemini_service.generate_response_async,
        ),
        (
            "ollama",
            ollama_service.generate_response_async,
        ),
    )

    for engine, generate in providers:
        try:
            if (
                engine == "gemini"
                and gemini_response_json_schema is not None
            ):
                answer = await generate(
                    prompt,
                    response_json_schema=gemini_response_json_schema,
                )
            elif (
                engine == "ollama"
                and ollama_response_json_schema is not None
            ):
                answer = await generate(
                    prompt,
                    response_json_schema=ollama_response_json_schema,
                )
            else:
                answer = await generate(prompt)

            if (
                not isinstance(answer, str)
                or not answer.strip()
            ):
                raise RuntimeError(
                    "Respons generation tidak valid"
                )

        except Exception as exc:
            # Isolate provider failures without logging
            # prompts, credentials, or raw error details.
            logger.warning(
                "Generation provider %s failed (%s)",
                engine,
                type(exc).__name__,
            )
            continue

        answer = answer.strip()

        if validator is not None:
            try:
                validator(answer)

            except ValueError as exc:
                # Reject invalid generation candidates without
                # exposing generated content or error details.
                logger.warning(
                    "Generation provider %s rejected by validator (%s)",
                    engine,
                    type(exc).__name__,
                )
                continue

        return GenerationResult(
            answer=answer,
            source="rag",
            fallback=False,
            engine=engine,
        )

    logger.warning(
        "All generation providers failed; using fallback"
    )

    return GenerationResult(
        answer=FALLBACK_RESPONSE,
        source="fallback",
        fallback=True,
        engine=None,
    )


async def generate_sop_with_failover(
    prompt: str,
    *,
    validator: Callable[[str], object],
) -> GenerationResult:
    """Enable structured provider output for grounded SOP generation."""

    if not callable(validator):
        raise TypeError("validator must be callable")

    return await generate_with_failover(
        prompt,
        validator=validator,
        gemini_response_json_schema=SOP_RESPONSE_JSON_SCHEMA,
        ollama_response_json_schema=SOP_RESPONSE_JSON_SCHEMA,
    )
