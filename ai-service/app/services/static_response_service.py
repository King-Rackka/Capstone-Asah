"""Deterministic complaint and out-of-scope responses for AI-06."""

from app.schemas.chat import ChatResponse


COMPLAINT_ANSWER = (
    "Terima kasih, keluhan Anda telah diterima dan akan dicatat "
    "dalam riwayat chatbot untuk ditinjau."
)

OUT_OF_SCOPE_ANSWER = (
    "Maaf, pertanyaan tersebut berada di luar cakupan chatbot. "
    "Coba tanyakan kembali dengan kata lain, misalnya mengenai "
    "pengecekan stok, omzet per tanggal, informasi SOP toko, "
    "atau keluhan operasional."
)


def build_complaint_response(confidence: float) -> ChatResponse:
    """Acknowledge a complaint; the backend persists the chat log."""
    return ChatResponse(
        intent="keluhan",
        confidence=confidence,
        answer=COMPLAINT_ANSWER,
        source="keluhan",
        fallback=False,
    )


def build_out_of_scope_response() -> ChatResponse:
    """Respond to an explicit guardrail rejection, not a service failure."""
    return ChatResponse(
        intent="out_of_scope",
        confidence=None,
        answer=OUT_OF_SCOPE_ANSWER,
        source="out_of_scope",
        fallback=False,
    )
