"""One-time, non-independent C2-R4B validation evaluation."""

import argparse
import csv
import json
import math
import sys

from numbers import Real
from pathlib import Path

if __package__:
    from . import evaluate_guardrail_final as final
else:
    import evaluate_guardrail_final as final


VALIDATION_PATHS = {
    "valid": "data-science/datasets/intent_val.csv",
    "oos": "data-science/datasets/oos_val.csv",
}

VALIDATION_STARTED_PATH = (
    final.RESULT_DIR / "validation_started.json"
)

VALIDATION_RESULT_PATH = (
    final.RESULT_DIR / "validation_results.json"
)


def load_rows(path, is_oos):
    with Path(path).open(
        encoding="utf-8-sig",
        newline="",
    ) as file:
        reader = csv.DictReader(file)

        required = {"id", "text"}

        if not is_oos:
            required.add("intent")

        final.require(
            required.issubset(reader.fieldnames or []),
            "Invalid dataset schema",
        )

        rows = list(reader)

    final.require(bool(rows), "Empty dataset")

    ids = [row["id"] for row in rows]

    final.require(
        len(ids) == len(set(ids)),
        "Duplicate dataset IDs",
    )

    for row in rows:
        final.require(
            bool(row["id"].strip()),
            "Empty sample ID",
        )

        final.require(
            bool(row["text"].strip()),
            "Empty sample text",
        )

        if not is_oos:
            final.require(
                row["intent"] in final.EXPECTED_CLASSES,
                "Unsupported expected intent",
            )

    return rows


def evaluate_rows(
    rows,
    classifier,
    guardrail,
    catalog,
    is_oos,
):
    """Evaluate samples with strict classifier output validation."""

    records = []

    for row in rows:
        prediction, confidence = classifier.predict(
            row["text"]
        )

        final.require(
            isinstance(prediction, str)
            and prediction in final.EXPECTED_CLASSES,
            "Unsupported predicted intent",
        )

        final.require(
            isinstance(confidence, Real)
            and not isinstance(confidence, bool)
            and 0.0 <= confidence <= 1.0
            and math.isfinite(confidence),
            "Invalid prediction confidence",
        )

        decision = guardrail.evaluate(
            text=row["text"],
            predicted_intent=prediction,
            confidence=confidence,
            product_names=catalog,
        )

        final.require(
            decision.accepted is True
            or decision.accepted is False,
            "Unavailable guardrail decision",
        )

        records.append({
            "id": row["id"],
            "expected_intent": (
                "out_of_scope"
                if is_oos
                else row["intent"]
            ),
            "predicted_intent": prediction,
            "confidence": float(confidence),
            "accepted": decision.accepted,
            "reason": decision.reason,
        })

    return records


def summarize(valid_records, oos_records):
    """Calculate metrics using the shared evaluation implementation."""

    return final.summarize_validation_records(
        valid_records,
        oos_records,
    )


def verify_validation_lock(manifest, lock):
    """Verify the shared configuration before validation starts."""

    final.require(
        manifest["protocol"][
            "evaluation_protocol_agreed"
        ] is True,
        "Evaluation protocol agreement missing",
    )

    final.require(
        manifest["protocol"][
            "configuration_locked"
        ] is True,
        "Candidate configuration not locked",
    )

    final.verify_extended_lock(
        manifest,
        lock,
    )

    final.require(
        final.sha256_file(Path(__file__))
        == lock.get("validation_evaluator_sha256"),
        "Validation evaluator fingerprint mismatch",
    )

    final.require(
        not final.STARTED_PATH.exists()
        and not final.RESULT_PATH.exists(),
        "OOS final evaluation already started",
    )

    final.require(
        not (
            final.RESULT_DIR / "blind_started.json"
        ).exists()
        and not (
            final.RESULT_DIR / "blind_results.json"
        ).exists(),
        "Fresh blind evaluation already started",
    )

    expected_blobs = lock.get(
        "validation_git_blobs"
    )

    final.require(
        isinstance(expected_blobs, dict)
        and set(expected_blobs)
        == set(VALIDATION_PATHS.values()),
        "Validation dataset references missing",
    )


def verify_validation_dataset_contents(lock):
    """Verify working-tree dataset contents after execution registration."""

    expected_blobs = lock["validation_git_blobs"]

    for relative_path in VALIDATION_PATHS.values():
        dataset_path = (
            final.ROOT_DIR / relative_path
        )

        final.require(
            dataset_path.is_file(),
            "Validation dataset not found",
        )

        actual_blob = final.git_output(
            "hash-object",
            relative_path,
        )

        final.require(
            actual_blob == expected_blobs[relative_path],
            "Validation dataset fingerprint mismatch",
        )

    print("Validation dataset fingerprints: MATCH")




def register_validation(lock):
    final.RESULT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    final.require(
        not VALIDATION_RESULT_PATH.exists(),
        "Validation results already exist",
    )

    record = {
        "task": "AI-09",
        "stage": "validation",
        "started_at": final.utc_now(),
        "candidate_sha256": lock["candidate_sha256"],
        "configuration_lock_sha256": (
            final.sha256_file(final.LOCK_PATH)
        ),
        "status": "started",
    }

    try:
        with VALIDATION_STARTED_PATH.open(
            "x",
            encoding="utf-8",
        ) as file:
            json.dump(record, file, indent=2)

    except FileExistsError as error:
        raise RuntimeError(
            "Validation already started. "
            "Do not rerun without team review."
        ) from error


def run_validation(manifest, lock):
    verify_validation_lock(manifest, lock)

    register_validation(lock)

    execution_lock_hash = final.verify_registered_lock(
        lock,
        VALIDATION_STARTED_PATH,
    )

    verify_validation_dataset_contents(lock)

    sys.path.insert(
        0,
        str(final.AI_SERVICE_DIR),
    )

    from app.services.intent_service import IntentService
    from app.services.guardrail_service import GuardrailService

    classifier = IntentService(
        model_path=final.MODEL_PATH,
    )

    guardrail = GuardrailService(
        confidence_threshold=0.39
    )

    catalog = manifest[
        "evaluation_catalog"
    ]["products"]

    valid_rows = load_rows(
        final.ROOT_DIR / VALIDATION_PATHS["valid"],
        is_oos=False,
    )

    oos_rows = load_rows(
        final.ROOT_DIR / VALIDATION_PATHS["oos"],
        is_oos=True,
    )

    final.require(
        {row["intent"] for row in valid_rows}
        == final.EXPECTED_CLASSES,
        "Missing validation intent classes",
    )

    valid_records = evaluate_rows(
        valid_rows,
        classifier,
        guardrail,
        catalog,
        is_oos=False,
    )

    oos_records = evaluate_rows(
        oos_rows,
        classifier,
        guardrail,
        catalog,
        is_oos=True,
    )

    metrics = summarize(
        valid_records,
        oos_records,
    )

    final.require(
        final.verify_registered_lock(
            lock,
            VALIDATION_STARTED_PATH,
        ) == execution_lock_hash,
        "Configuration lock changed during evaluation",
    )

    result = {
        "task": "AI-09",
        "candidate_id": "C2-R4B",
        "status": "completed",
        "completed_at": final.utc_now(),
        "independent": False,
        "historical_heldout_text_exposure": True,
        "validation_tuning": False,
        "confidence_threshold": 0.39,
        "configuration_lock_sha256": execution_lock_hash,
        "dataset_git_blobs": (
            lock["validation_git_blobs"]
        ),
        "metrics": metrics,
        "valid_predictions": valid_records,
        "oos_predictions": oos_records,
    }

    final.publish_result_exclusive(
        VALIDATION_RESULT_PATH,
        result,
        existing_error="Validation results already exist",
    )

    print(json.dumps(metrics, indent=2))

    print("Validation independent: NO")
    print("Raw dataset text displayed: NO")
    print("OOS final test executed: NO")
    print("VALIDATION EVALUATION: COMPLETED")


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--run-validation",
        action="store_true",
    )

    args = parser.parse_args()

    manifest = final.verify_candidate()

    if not args.run_validation:
        print("Validation executed: NO")
        print("VALIDATION PREFLIGHT: COMPLETED")
        return

    lock = final.verify_lock()

    run_validation(manifest, lock)


if __name__ == "__main__":
    main()
