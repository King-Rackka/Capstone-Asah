
import math

from app.schemas.sentiment import (
    SentimentRequest,
    SentimentResponse,
)


class SentimentService:
    def __init__(self, model):
        self.model = model

        self.classes = [
            str(label) for label in model.classes_
        ]

        if (
            len(self.classes) != 2
            or set(self.classes) != {"positif", "negatif"}
        ):
            raise ValueError(
                "Model harus memiliki kelas positif dan negatif"
            )

        if not callable(getattr(model, "predict", None)):
            raise ValueError(
                "Model tidak mendukung predict"
            )

        if not callable(
            getattr(model, "predict_proba", None)
        ):
            raise ValueError(
                "Model tidak mendukung predict_proba"
            )

    def analyze(self, text: str) -> SentimentResponse:
        request = SentimentRequest(text=text)

        predictions = self.model.predict(
            [request.text]
        )

        if len(predictions) != 1:
            raise ValueError(
                "Jumlah hasil prediksi tidak valid"
            )

        label = str(predictions[0])

        if label not in self.classes:
            raise ValueError(
                "Model menghasilkan label yang tidak valid"
            )

        probability_rows = self.model.predict_proba(
            [request.text]
        )

        if len(probability_rows) != 1:
            raise ValueError(
                "Jumlah hasil probabilitas tidak valid"
            )

        probabilities = [
            float(value)
            for value in probability_rows[0]
        ]

        if len(probabilities) != len(self.classes):
            raise ValueError(
                "Jumlah probabilitas tidak sesuai kelas model"
            )

        if any(
            not math.isfinite(value)
            or not 0.0 <= value <= 1.0
            for value in probabilities
        ):
            raise ValueError(
                "Model menghasilkan probabilitas tidak valid"
            )

        if not math.isclose(
            sum(probabilities),
            1.0,
            rel_tol=1e-6,
            abs_tol=1e-6,
        ):
            raise ValueError(
                "Total probabilitas model tidak valid"
            )

        label_index = self.classes.index(label)

        confidence = probabilities[label_index]

        return SentimentResponse(
            label=label,
            confidence=confidence,
        )
