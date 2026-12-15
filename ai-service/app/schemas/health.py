"""Response schema for AI Service health checks."""

from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """AI Service health response based on contract C6."""

    status: Literal["ok"] = Field(
        description="Status AI Service.",
        examples=["ok"],
    )

    gemini: Literal["up", "down", "unknown"] = Field(
        description="Status pemeriksaan Gemini API.",
        examples=["up"],
    )

    slm: Literal["up", "down", "unknown"] = Field(
        description="Status pemeriksaan Ollama SLM.",
        examples=["down"],
    )

    model: str = Field(
        description="Model Gemini yang dikonfigurasi.",
        examples=["gemini-3.5-flash-lite"],
    )

    version: str = Field(
        description="Versi AI Service.",
        examples=["0.1.0"],
    )