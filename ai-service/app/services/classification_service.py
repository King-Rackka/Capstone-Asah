
import math
from dataclasses import dataclass
from numbers import Real
from typing import Protocol

from app.services.intent_service import SUPPORTED_INTENTS
from app.services.routing_recovery import RECOVERED_REASON, recover_intent


class IntentClassifier(Protocol):

    def predict(
        self,
        text: str,
    ) -> tuple[str, float]:
        ...


class GuardrailDecisionProtocol(Protocol):

    @property
    def accepted(self) -> bool | None:
        ...

    @property
    def reason(self) -> str:
        ...


class GuardrailEvaluator(Protocol):

    def evaluate(
        self,
        text: str,
        predicted_intent: str,
        confidence: float,
        product_names: list[str] | None,
    ) -> GuardrailDecisionProtocol:
        ...


@dataclass(frozen=True)
class ClassificationResult:

    predicted_intent: str
    confidence: float
    accepted: bool | None
    routing_intent: str | None
    reason: str


class ClassificationService:

    def __init__(
        self,
        intent_service: IntentClassifier,
        guardrail_service: GuardrailEvaluator,
    ):
        self._intent_service = intent_service
        self._guardrail_service = guardrail_service

    @staticmethod
    def _validate_text(text: str) -> str:

        if not isinstance(text, str):
            raise ValueError(
                "Text must be a string."
            )

        text = text.strip()

        if not text:
            raise ValueError(
                "Text must not be empty."
            )

        if len(text) > 2000:
            raise ValueError(
                "Text must not exceed 2000 characters."
            )

        return text

    @staticmethod
    def _validate_intent(intent: str) -> str:

        if (
            not isinstance(intent, str)
            or intent not in SUPPORTED_INTENTS
        ):
            raise RuntimeError(
                "Classifier returned an unsupported intent."
            )

        return intent

    @staticmethod
    def _validate_confidence(
        confidence: float,
    ) -> float:

        if (
            isinstance(confidence, bool)
            or not isinstance(confidence, Real)
        ):
            raise RuntimeError(
                "Classifier confidence must be numeric."
            )

        confidence = float(confidence)

        if not math.isfinite(confidence):
            raise RuntimeError(
                "Classifier confidence must be finite."
            )

        if not 0.0 <= confidence <= 1.0:
            raise RuntimeError(
                "Classifier confidence must be between 0 and 1."
            )

        return confidence

    def classify(
        self,
        text: str,
        product_names: list[str] | None,
    ) -> ClassificationResult:

        text = self._validate_text(text)

        predicted_intent, confidence = (
            self._intent_service.predict(text)
        )

        predicted_intent = self._validate_intent(
            predicted_intent
        )

        confidence = self._validate_confidence(
            confidence
        )

        decision = self._guardrail_service.evaluate(
            text=text,
            predicted_intent=predicted_intent,
            confidence=confidence,
            product_names=product_names,
        )

        accepted = decision.accepted
        reason = decision.reason

        if not isinstance(reason, str) or not reason.strip():
            raise RuntimeError(
                "Guardrail returned an invalid reason."
            )

        if accepted is True or accepted is False:
            recovered = recover_intent(
                text,
                predicted_intent,
                accepted,
                reason,
                product_names,
            )

            # predicted_intent keeps the raw classifier output.
            if recovered is not None:
                return ClassificationResult(
                    predicted_intent=predicted_intent,
                    confidence=confidence,
                    accepted=True,
                    routing_intent=recovered,
                    reason=RECOVERED_REASON,
                )

        if accepted is True:
            routing_intent = predicted_intent

        elif accepted is False:
            routing_intent = "out_of_scope"

        elif accepted is None:
            routing_intent = None

        else:
            raise RuntimeError(
                "Guardrail returned an invalid decision."
            )

        return ClassificationResult(
            predicted_intent=predicted_intent,
            confidence=confidence,
            accepted=accepted,
            routing_intent=routing_intent,
            reason=reason,
        )
