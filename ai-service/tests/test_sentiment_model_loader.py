
import hashlib

from io import BytesIO
from unittest.mock import Mock

import pytest

from app.services import sentiment_model_loader as loader
from app.services.sentiment_service import SentimentService


MODEL_BYTES = b"simulated-sentiment-model"

EXPECTED_T09_SHA256 = (
    "41bf560c13aec6f4c2188207f60bb93f9"
    "f4fa83d2d1ea6abe28c48febe15be3d"
)


@pytest.fixture(autouse=True)
def clear_model_cache():
    loader.get_sentiment_service.cache_clear()
    yield
    loader.get_sentiment_service.cache_clear()


@pytest.fixture
def model_path(tmp_path, monkeypatch):
    path = tmp_path / "sentiment_model.joblib"

    monkeypatch.setattr(
        loader,
        "SENTIMENT_MODEL_PATH",
        path,
    )

    monkeypatch.setattr(
        loader,
        "SENTIMENT_MODEL_SHA256",
        hashlib.sha256(MODEL_BYTES).hexdigest(),
    )

    return path


@pytest.fixture
def mock_model():
    model = Mock()
    model.classes_ = ["negatif", "positif"]
    model.predict.return_value = ["positif"]
    model.predict_proba.return_value = [[0.03, 0.97]]

    return model


def test_official_model_configuration():
    assert (
        loader.SENTIMENT_MODEL_PATH.name
        == "sentiment_model.joblib"
    )

    assert (
        loader.SENTIMENT_MODEL_SHA256
        == EXPECTED_T09_SHA256
    )


def test_load_and_cache_model(
    model_path, mock_model, monkeypatch
):
    model_path.write_bytes(MODEL_BYTES)

    mock_load = Mock(return_value=mock_model)

    monkeypatch.setattr(
        loader.joblib,
        "load",
        mock_load,
    )

    first = loader.get_sentiment_service()
    second = loader.get_sentiment_service()

    assert isinstance(first, SentimentService)
    assert first is second

    mock_load.assert_called_once()

    stream = mock_load.call_args.args[0]

    assert isinstance(stream, BytesIO)
    assert stream.getvalue() == MODEL_BYTES


def test_missing_model_file(model_path, monkeypatch):
    mock_load = Mock()

    monkeypatch.setattr(
        loader.joblib,
        "load",
        mock_load,
    )

    with pytest.raises(
        loader.SentimentModelUnavailableError,
        match="Sentiment model is not available",
    ):
        loader.get_sentiment_service()

    mock_load.assert_not_called()


def test_checksum_mismatch(
    model_path, monkeypatch
):
    model_path.write_bytes(
        b"modified-model-content"
    )

    mock_load = Mock()

    monkeypatch.setattr(
        loader.joblib,
        "load",
        mock_load,
    )

    with pytest.raises(
        loader.SentimentModelUnavailableError,
        match="Sentiment model checksum mismatch",
    ):
        loader.get_sentiment_service()

    mock_load.assert_not_called()


def test_unreadable_model_file(
    model_path, monkeypatch
):
    model_path.write_bytes(MODEL_BYTES)

    mock_load = Mock()

    monkeypatch.setattr(
        loader.joblib,
        "load",
        mock_load,
    )

    def raise_permission_error(self):
        raise PermissionError("Access denied")

    monkeypatch.setattr(
        type(model_path),
        "read_bytes",
        raise_permission_error,
    )

    with pytest.raises(
        loader.SentimentModelUnavailableError,
        match="Sentiment model could not be read",
    ):
        loader.get_sentiment_service()

    mock_load.assert_not_called()


def test_corrupted_model_file(
    model_path, monkeypatch
):
    model_path.write_bytes(MODEL_BYTES)

    mock_load = Mock(
        side_effect=ValueError("Corrupted model")
    )

    monkeypatch.setattr(
        loader.joblib,
        "load",
        mock_load,
    )

    with pytest.raises(
        loader.SentimentModelUnavailableError,
        match="Sentiment model could not be loaded",
    ):
        loader.get_sentiment_service()

    mock_load.assert_called_once()


def test_incompatible_model(
    model_path, mock_model, monkeypatch
):
    model_path.write_bytes(MODEL_BYTES)

    mock_model.classes_ = ["positif", "netral"]

    monkeypatch.setattr(
        loader.joblib,
        "load",
        Mock(return_value=mock_model),
    )

    with pytest.raises(
        loader.SentimentModelUnavailableError,
        match="Sentiment model could not be loaded",
    ):
        loader.get_sentiment_service()


def test_retry_when_model_becomes_available(
    model_path, mock_model, monkeypatch
):
    with pytest.raises(
        loader.SentimentModelUnavailableError
    ):
        loader.get_sentiment_service()

    model_path.write_bytes(MODEL_BYTES)

    monkeypatch.setattr(
        loader.joblib,
        "load",
        Mock(return_value=mock_model),
    )

    service = loader.get_sentiment_service()

    result = service.analyze("Ayamnya enak")

    assert result.label == "positif"
    assert result.confidence == pytest.approx(0.97)


def test_retry_after_checksum_mismatch(
    model_path, mock_model, monkeypatch
):
    model_path.write_bytes(
        b"incorrect-model-content"
    )

    mock_load = Mock(return_value=mock_model)

    monkeypatch.setattr(
        loader.joblib,
        "load",
        mock_load,
    )

    with pytest.raises(
        loader.SentimentModelUnavailableError,
        match="Sentiment model checksum mismatch",
    ):
        loader.get_sentiment_service()

    mock_load.assert_not_called()

    model_path.write_bytes(MODEL_BYTES)

    service = loader.get_sentiment_service()

    assert isinstance(service, SentimentService)

    mock_load.assert_called_once()

    assert loader.get_sentiment_service() is service


def test_real_joblib_pipeline(
    model_path, monkeypatch
):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline

    texts = [
        "ayam enak",
        "pelayanan ramah",
        "ayam dingin",
        "pelayanan buruk",
    ]

    labels = [
        "positif",
        "positif",
        "negatif",
        "negatif",
    ]

    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer()),
        (
            "classifier",
            LogisticRegression(random_state=42),
        ),
    ])

    pipeline.fit(texts, labels)

    loader.joblib.dump(pipeline, model_path)

    actual_sha256 = hashlib.sha256(
        model_path.read_bytes()
    ).hexdigest()

    monkeypatch.setattr(
        loader,
        "SENTIMENT_MODEL_SHA256",
        actual_sha256,
    )

    service = loader.get_sentiment_service()

    for text in texts:
        expected_label = str(
            pipeline.predict([text])[0]
        )

        class_index = list(
            pipeline.classes_
        ).index(expected_label)

        expected_confidence = float(
            pipeline.predict_proba([text])[0][class_index]
        )

        result = service.analyze(text)

        assert result.label == expected_label

        assert result.confidence == pytest.approx(
            expected_confidence
        )

    assert loader.get_sentiment_service() is service
