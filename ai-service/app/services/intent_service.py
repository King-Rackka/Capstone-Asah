"""Intent classification service using the locked E13 model (AI-05)."""

import hashlib
import math
import re
from pathlib import Path

import joblib


MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "models"
    / "intent_e13.joblib"
)

MODEL_SHA256 = (
    "7d172d7acd1a9554b717cb5d9b381bd1e"
    "54b3c0d4e3ed554b095b8eb2e27b5df"
)

SUPPORTED_INTENTS = frozenset({
    "cek_stok_potongan",
    "cek_omzet",
    "tanya_sop",
    "keluhan",
})


def preprocess_text(text: str) -> str:
    """Apply the same preprocessing used during E13 training."""
    return re.sub(r"\s+", " ", text.lower()).strip()


class IntentService:
    """Load and reuse the fitted E13 classification pipeline."""

    def __init__(self, model_path: Path = MODEL_PATH):
        model_path = Path(model_path)

        if not model_path.is_file():
            raise FileNotFoundError(
                "Intent classification model was not found."
            )

        # Verify the official E13 artifact before deserialization.
        actual_hash = hashlib.sha256(
            model_path.read_bytes()
        ).hexdigest()

        if actual_hash != MODEL_SHA256:
            raise RuntimeError(
                "Intent classification model checksum mismatch."
            )

        self._model = joblib.load(model_path)

        self._classes = [
            str(label) for label in self._model.classes_
        ]

        if (
            len(self._classes) != len(SUPPORTED_INTENTS)
            or set(self._classes) != SUPPORTED_INTENTS
        ):
            raise RuntimeError(
                "Model classes do not match the intent contract."
            )

    def predict(self, text: str) -> tuple[str, float]:
        """Return the predicted intent and its confidence."""
        processed_text = preprocess_text(text)

        if not processed_text:
            raise ValueError("Text must not be empty.")

        intent = str(
            self._model.predict([processed_text])[0]
        )

        probabilities = self._model.predict_proba(
            [processed_text]
        )[0]

        if intent not in SUPPORTED_INTENTS:
            raise RuntimeError(
                "Model returned an unsupported intent."
            )

        confidence = float(
            probabilities[self._classes.index(intent)]
        )

        if (
            not math.isfinite(confidence)
            or not 0.0 <= confidence <= 1.0
        ):
            raise RuntimeError(
                "Model returned an invalid confidence value."
            )

        return intent, confidence
