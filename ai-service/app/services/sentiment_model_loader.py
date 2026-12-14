
import hashlib

from functools import lru_cache
from io import BytesIO

import joblib

from app.config import BASE_DIR
from app.services.sentiment_service import SentimentService


SENTIMENT_MODEL_PATH = (
    BASE_DIR / "models" / "sentiment_model.joblib"
)

SENTIMENT_MODEL_SHA256 = (
    "41bf560c13aec6f4c2188207f60bb93f9"
    "f4fa83d2d1ea6abe28c48febe15be3d"
)


class SentimentModelUnavailableError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def get_sentiment_service() -> SentimentService:
    if not SENTIMENT_MODEL_PATH.is_file():
        raise SentimentModelUnavailableError(
            "Sentiment model is not available"
        )

    try:
        model_bytes = SENTIMENT_MODEL_PATH.read_bytes()

        actual_sha256 = hashlib.sha256(
            model_bytes
        ).hexdigest()

    except OSError as exc:
        raise SentimentModelUnavailableError(
            "Sentiment model could not be read"
        ) from exc

    if actual_sha256 != SENTIMENT_MODEL_SHA256:
        raise SentimentModelUnavailableError(
            "Sentiment model checksum mismatch"
        )

    try:
        model = joblib.load(
            BytesIO(model_bytes)
        )

        return SentimentService(model)

    except Exception as exc:
        raise SentimentModelUnavailableError(
            "Sentiment model could not be loaded"
        ) from exc
