"""Request and response schemas for intent classification (AI-05)."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints


IntentLabel = Literal[
    "cek_stok_potongan",
    "cek_omzet",
    "tanya_sop",
    "keluhan",
]


class PredictIntentRequest(BaseModel):
    """Request schema for POST /predict-intent."""

    text: Annotated[
        str,
        StringConstraints(
            strict=True,
            strip_whitespace=True,
            min_length=1,
            max_length=2000,
        ),
    ] = Field(
        description="Pesan pengguna untuk klasifikasi intent.",
        examples=["Paha atas di freezer sisa berapa?"],
    )


class PredictIntentResponse(BaseModel):
    """Response schema for POST /predict-intent."""

    intent: IntentLabel = Field(
        description="Label intent hasil klasifikasi model E13.",
        examples=["cek_stok_potongan"],
    )

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
        description=(
            "Confidence klasifikasi pada skala 0 sampai 1, "
            "maksimal empat angka desimal pada respons API."
        ),
        examples=[0.9801],
    )
