"""Request and response schemas for chatbot routing (AI-06)."""

from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)


ChatIntent = Literal[
    "cek_stok_potongan",
    "cek_omzet",
    "tanya_sop",
    "keluhan",
    "out_of_scope",
]


ChatSource = Literal[
    "database",
    "rag",
    "keluhan",
    "out_of_scope",
    "fallback",
]


ChatUserRole = Literal["owner"]


class ChatRequest(BaseModel):
    """Request schema for POST /chat."""

    text: Annotated[
        str,
        StringConstraints(
            strict=True,
            strip_whitespace=True,
            min_length=1,
            max_length=2000,
        ),
    ] = Field(
        description="Pertanyaan atau pesan owner kepada chatbot.",
        examples=["Paha atas di freezer sisa berapa?"],
    )

    user_role: ChatUserRole = Field(
        description=(
            "Role pengguna yang telah diverifikasi backend. "
            "Chatbot MVP hanya dapat digunakan oleh owner."
        ),
        examples=["owner"],
    )


MAX_CLARIFICATION_OPTIONS = 5


class ClarificationOption(BaseModel):
    """One choice. Its text is a complete question, ready to send (AI-13)."""

    label: Annotated[
        str,
        StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=120),
    ] = Field(
        description="Teks pada tombol pilihan.",
        examples=["Ayam di freezer"],
    )

    text: Annotated[
        str,
        StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=2000),
    ] = Field(
        description="Pertanyaan lengkap yang dikirim ke POST /chat saat dipilih.",
        examples=["Berapa stok ayam di freezer?"],
    )


class Clarification(BaseModel):
    """Choices offered when the chatbot asks the owner back (AI-13)."""

    options: list[ClarificationOption] = Field(
        min_length=1,
        max_length=MAX_CLARIFICATION_OPTIONS,
    )


class ChatResponse(BaseModel):
    """Response schema for POST /chat."""

    intent: ChatIntent = Field(
        description=(
            "Intent yang digunakan untuk routing chatbot, "
            "termasuk out_of_scope dari guardrail."
        ),
        examples=["cek_stok_potongan"],
    )

    confidence: float | None = Field(
        strict=True,
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
        description=(
            "Confidence klasifikasi intent pada skala 0 sampai 1 "
            "untuk empat intent yang didukung. Dibulatkan menjadi "
            "maksimal empat angka desimal pada response API. "
            "Bernilai null khusus untuk intent out_of_scope."
        ),
        examples=[0.9801, None],
    )

    answer: Annotated[
        str,
        StringConstraints(
            strict=True,
            strip_whitespace=True,
            min_length=1,
        ),
    ] = Field(
        description="Jawaban chatbot kepada owner.",
        examples=[
            "Paha Atas di freezer tersisa 12 potong."
        ],
    )

    source: ChatSource = Field(
        description="Sumber atau jalur penyusunan jawaban.",
        examples=["database"],
    )

    fallback: bool = Field(
        strict=True,
        description=(
            "Bernilai true hanya ketika jawaban cadangan "
            "generation digunakan pada jalur SOP."
        ),
        examples=[False],
    )

    clarification: Clarification | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
        description=(
            "Pilihan jawaban ketika chatbot bertanya balik. "
            "AI service tidak menyertakan field ini pada jawaban biasa; "
            "backend mengubahnya menjadi null untuk frontend. "
            "Hanya untuk intent stok dan omzet."
        ),
    )

    @field_validator("confidence")
    @classmethod
    def round_confidence(
        cls,
        confidence: float | None,
    ) -> float | None:
        """Round numeric confidence and preserve explicit null."""

        if confidence is None:
            return None

        return round(confidence, 4)

    @model_validator(mode="after")
    def validate_routing_consistency(self) -> Self:
        """Ensure intent, confidence, source, and fallback are consistent."""

        if self.intent == "out_of_scope":
            if self.confidence is not None:
                raise ValueError(
                    "Out-of-scope confidence must be null."
                )
        elif self.confidence is None:
            raise ValueError(
                "Supported intents require numeric confidence."
            )

        if self.clarification is not None and self.intent not in (
            "cek_stok_potongan",
            "cek_omzet",
        ):
            raise ValueError(
                "Clarification is only allowed for stock and sales intents."
            )

        expected_sources = {
            "cek_stok_potongan": "database",
            "cek_omzet": "database",
            "keluhan": "keluhan",
            "out_of_scope": "out_of_scope",
        }

        if self.intent == "tanya_sop":

            if self.source not in ("rag", "fallback"):
                raise ValueError(
                    "SOP intent must use rag or fallback source."
                )

            if self.fallback != (self.source == "fallback"):
                raise ValueError(
                    "SOP source and fallback flag are inconsistent."
                )

            return self

        expected_source = expected_sources[self.intent]

        if self.source != expected_source:
            raise ValueError(
                "Intent and source are inconsistent."
            )

        if self.fallback:
            raise ValueError(
                "Generation fallback is only allowed for SOP intent."
            )

        return self