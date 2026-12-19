
import math
from dataclasses import dataclass
from numbers import Real

from app.services.domain_rules import check_domain
from app.services.intent_evidence import (
    extract_intent_evidence,
)


SUPPORTED_INTENTS = frozenset({
    "cek_stok_potongan",
    "cek_omzet",
    "tanya_sop",
    "keluhan",
})

DEFAULT_CONFIDENCE_THRESHOLD = 0.39


@dataclass(frozen=True)
class GuardrailDecision:
    accepted: bool | None
    predicted_intent: str
    confidence: float
    threshold: float
    domain_passed: bool
    evidence_passed: bool | None
    confidence_passed: bool
    catalog_available: bool
    reason: str


def validate_probability(
    value: float,
    name: str,
) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, Real)
    ):
        raise ValueError(
            f"{name} must be numeric"
        )

    value = float(value)

    if (
        not math.isfinite(value)
        or not 0.0 <= value <= 1.0
    ):
        raise ValueError(
            f"{name} must be between 0 and 1"
        )

    return value


class GuardrailService:

    def __init__(
        self,
        confidence_threshold: float = (
            DEFAULT_CONFIDENCE_THRESHOLD
        ),
    ):
        self._confidence_threshold = (
            validate_probability(
                confidence_threshold,
                "Confidence threshold",
            )
        )

    @property
    def confidence_threshold(self) -> float:
        return self._confidence_threshold

    def evaluate(
        self,
        text: str,
        predicted_intent: str,
        confidence: float,
        product_names: list[str] | None,
    ) -> GuardrailDecision:

        if not isinstance(text, str):
            raise ValueError(
                "Text must be a string"
            )

        if (
            not isinstance(predicted_intent, str)
            or predicted_intent not in SUPPORTED_INTENTS
        ):
            raise ValueError(
                "Unsupported predicted intent"
            )

        confidence = validate_probability(
            confidence,
            "Confidence",
        )

        catalog_available = product_names is not None

        domain_passed, domain_reason = check_domain(
            text
        )

        confidence_passed = (
            confidence >= self.confidence_threshold
        )

        evidence = extract_intent_evidence(
            text,
            product_names if catalog_available else [],
        )

        evidence_passed = any(evidence.values())

        if not evidence_passed and not catalog_available:
            evidence_passed = None

        if not domain_passed:
            accepted = False
            reason = domain_reason

        elif not confidence_passed:
            accepted = False
            reason = "low_confidence"

        elif evidence_passed is None:
            accepted = None
            reason = "product_context_unavailable"

        elif not evidence_passed:
            accepted = False
            reason = "no_operational_evidence"

        else:
            accepted = True
            reason = "accepted"

        return GuardrailDecision(
            accepted=accepted,
            predicted_intent=predicted_intent,
            confidence=confidence,
            threshold=self.confidence_threshold,
            domain_passed=domain_passed,
            evidence_passed=evidence_passed,
            confidence_passed=confidence_passed,
            catalog_available=catalog_available,
            reason=reason,
        )
