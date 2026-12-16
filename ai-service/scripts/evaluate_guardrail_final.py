import os
import tempfile
import argparse
import hashlib
import json
import subprocess
import sys

from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
AI_SERVICE_DIR = ROOT_DIR / "ai-service"

CANDIDATE_PATH = (
    ROOT_DIR
    / "docs/testing/AI-09/guardrail_candidate.json"
)

LOCK_PATH = (
    AI_SERVICE_DIR
    / "models/guardrail_lock.json"
)

MODEL_PATH = (
    AI_SERVICE_DIR
    / "models/intent_e13.joblib"
)

RESULT_DIR = (
    Path.home()
    / "AI09-Backup"
    / "final-evaluation"
)

STARTED_PATH = RESULT_DIR / "started.json"
RESULT_PATH = RESULT_DIR / "final_oos_results.json"

EXPECTED_MODEL_SHA256 = (
    "7d172d7acd1a9554b717cb5d9b381bd1e"
    "54b3c0d4e3ed554b095b8eb2e27b5df"
)

EXPECTED_CLASSES = {
    "cek_stok_potongan",
    "cek_omzet",
    "tanya_sop",
    "keluhan",
}

DATASET_RELATIVE_PATH = (
    "data-science/datasets/oos_test.csv"
)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha256_file(path):
    data = path.read_bytes()

    if path.suffix.lower() in {
        ".py",
        ".csv",
        ".json",
    }:
        data = data.replace(
            b"\r\n",
            b"\n",
        )

    return hashlib.sha256(
        data
    ).hexdigest()


def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def publish_result_exclusive(
    path,
    payload,
    *,
    existing_error,
):
    """Publish a complete JSON result without overwriting."""

    path = Path(path)

    require(
        not path.exists(),
        existing_error,
    )

    # Complete serialization before creating any result file.
    serialized = json.dumps(
        payload,
        indent=2,
        allow_nan=False,
        ensure_ascii=False,
    ).encode("utf-8")

    temporary_path = None

    try:
        # Keep temporary and destination files on the same filesystem.
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=f".{path.name}.",
            suffix=".tmp",
            dir=path.parent,
            delete=False,
        ) as temporary_file:
            temporary_path = Path(
                temporary_file.name
            )

            temporary_file.write(serialized)
            temporary_file.flush()

            os.fsync(
                temporary_file.fileno()
            )

        # Atomically publish without replacing an existing file.
        os.link(
            temporary_path,
            path,
        )

    except FileExistsError:
        raise RuntimeError(
            existing_error
        ) from None

    except OSError:
        raise RuntimeError(
            "Unable to publish evaluation result"
        ) from None

    finally:
        if temporary_path is not None:
            temporary_path.unlink(
                missing_ok=True
            )


def utc_now():
    return datetime.now(
        timezone.utc
    ).isoformat()


def git_output(*args):
    return subprocess.check_output(
        ["git", *args],
        cwd=ROOT_DIR,
        text=True,
    ).strip()


def verify_candidate():
    require(
        CANDIDATE_PATH.is_file(),
        "Candidate manifest not found",
    )

    manifest = read_json(CANDIDATE_PATH)

    require(
        manifest["task"] == "AI-09",
        "Invalid task",
    )

    require(
        manifest["configuration"]["confidence_threshold"]
        == 0.39,
        "Confidence threshold mismatch",
    )

    require(
        manifest["configuration"]["evidence_mode"]
        == "C2",
        "Evidence mode mismatch",
    )

    require(
        manifest["configuration"].get("candidate_id")
        == "C2-R4B",
        "Candidate ID mismatch",
    )

    require(
        manifest["protocol"]["model_retrained"] is False,
        "Model retraining is not permitted",
    )

    require(
        manifest["protocol"]["validation_tuning"] is False,
        "Validation tuning is not permitted",
    )

    require(
        sha256_file(MODEL_PATH)
        == manifest["model"]["sha256"]
        == EXPECTED_MODEL_SHA256,
        "Model fingerprint mismatch",
    )

    for filename, expected in (
        manifest["implementation_sha256"].items()
    ):
        actual = sha256_file(ROOT_DIR / filename)

        require(
            actual == expected,
            f"Implementation mismatch: {filename}",
        )

    catalog = manifest["evaluation_catalog"]["products"]

    require(
        len(catalog) == len(set(catalog)) == 44,
        "Evaluation catalog mismatch",
    )

    catalog_hash = hashlib.sha256(
        "\n".join(catalog).encode("utf-8")
    ).hexdigest()

    require(
        catalog_hash
        == manifest["evaluation_catalog"]["sha256"],
        "Catalog fingerprint mismatch",
    )


    environment = {
        "Python": (
            f"{sys.version_info.major}."
            f"{sys.version_info.minor}"
        ),
        "scikit-learn": version("scikit-learn"),
        "numpy": version("numpy"),
        "pandas": version("pandas"),
        "joblib": version("joblib"),
    }


    for name, actual in environment.items():
        require(
            actual == manifest["environment"][name],
            f"Environment mismatch: {name}",
        )

    print("Model fingerprint: MATCH")
    print("Implementation fingerprints: MATCH")
    print("Evaluation catalog: MATCH")
    print("Environment: MATCH")
    print("Confidence threshold: 0.39")
    print("CANDIDATE PREFLIGHT: PASSED")

    return manifest


def verify_lock():
    require(
        LOCK_PATH.is_file(),
        "Configuration lock not found",
    )

    lock = read_json(LOCK_PATH)

    require(
        lock["status"] == "locked",
        "Configuration has not been locked",
    )

    require(
        bool(lock.get("approved_by")),
        "Configuration approval is missing",
    )

    require(
        bool(lock.get("approved_at")),
        "Approval timestamp is missing",
    )

    require(
        sha256_file(CANDIDATE_PATH)
        == lock["candidate_sha256"],
        "Candidate manifest fingerprint mismatch",
    )

    require(
        sha256_file(Path(__file__))
        == lock["evaluation_script_sha256"],
        "Evaluation script fingerprint mismatch",
    )

    expected_blob = git_output(
        "rev-parse",
        f"{lock['dataset_commit']}:{DATASET_RELATIVE_PATH}",
    )

    require(
        expected_blob == lock["oos_test_git_blob"],
        "Final dataset reference mismatch",
    )

    return lock

def is_hex_digest(value, length):
    """Validate a lowercase hexadecimal fingerprint."""

    return (
        isinstance(value, str)
        and len(value) == length
        and all(
            character in "0123456789abcdef"
            for character in value
        )
    )


def verify_extended_lock(manifest, lock):
    """Verify the shared lock contract for all evaluation stages.

    This helper inspects configuration, evaluator fingerprints,
    and Git metadata. It does not read held-out dataset contents.
    """

    require(
        isinstance(manifest, dict)
        and isinstance(lock, dict),
        "Invalid extended lock structure",
    )

    require(
        LOCK_PATH.is_file(),
        "Configuration lock not found",
    )

    require(
        read_json(LOCK_PATH) == lock,
        "Configuration lock content mismatch",
    )

    require(
        lock.get("status") == "locked",
        "Configuration has not been locked",
    )

    require(
        manifest["configuration"].get("candidate_id")
        == "C2-R4B",
        "Extended lock candidate mismatch",
    )

    protocol = manifest["protocol"]

    require(
        protocol.get("evaluation_protocol_agreed")
        is True,
        "Evaluation protocol agreement is missing",
    )

    require(
        protocol.get("configuration_locked") is True,
        "Candidate configuration not locked",
    )

    require(
        protocol.get("validation_tuning") is False
        and protocol.get("model_retrained") is False,
        "Post-lock tuning or retraining is not permitted",
    )

    required_hashes = (
        "candidate_sha256",
        "evaluation_script_sha256",
        "validation_evaluator_sha256",
        "blind_evaluator_sha256",
        "oos_test_sha256",
        "blind_dataset_sha256",
        "blind_protocol_sha256",
    )

    for field in required_hashes:
        require(
            is_hex_digest(lock.get(field), 64),
            f"Missing or invalid lock fingerprint: {field}",
        )

    require(
        read_json(CANDIDATE_PATH) == manifest
        and sha256_file(CANDIDATE_PATH)
        == lock["candidate_sha256"],
        "Candidate manifest fingerprint mismatch",
    )

    evaluator_paths = {
        "evaluation_script_sha256": (
            ROOT_DIR
            / "ai-service/scripts/evaluate_guardrail_final.py"
        ),
        "validation_evaluator_sha256": (
            ROOT_DIR
            / "ai-service/scripts/evaluate_guardrail_validation.py"
        ),
        "blind_evaluator_sha256": (
            ROOT_DIR
            / "ai-service/scripts/evaluate_guardrail_blind.py"
        ),
    }

    for field, path in evaluator_paths.items():
        require(
            path.is_file(),
            f"Locked evaluator missing: {field}",
        )

        require(
            sha256_file(path) == lock[field],
            f"Locked evaluator fingerprint mismatch: {field}",
        )

    dataset_commit = lock.get("dataset_commit")

    require(
        is_hex_digest(dataset_commit, 40),
        "Invalid locked dataset commit",
    )

    reference_commit = manifest.get(
        "references", {}
    ).get("ds05_dataset_commit")

    require(
        isinstance(reference_commit, str)
        and bool(reference_commit.strip()),
        "Candidate dataset reference missing",
    )

    resolved_commit = git_output(
        "rev-parse",
        f"{reference_commit}^{{commit}}",
    )

    require(
        resolved_commit == dataset_commit,
        "Locked dataset commit mismatch",
    )

    validation_paths = {
        "data-science/datasets/intent_val.csv",
        "data-science/datasets/oos_val.csv",
    }

    validation_blobs = lock.get(
        "validation_git_blobs"
    )

    require(
        isinstance(validation_blobs, dict)
        and set(validation_blobs) == validation_paths,
        "Locked validation dataset references missing",
    )

    dataset_blobs = {
        **validation_blobs,
        DATASET_RELATIVE_PATH: lock.get(
            "oos_test_git_blob"
        ),
    }

    for relative_path, expected_blob in (
        dataset_blobs.items()
    ):
        require(
            is_hex_digest(expected_blob, 40),
            f"Invalid dataset blob: {relative_path}",
        )

        committed_blob = git_output(
            "rev-parse",
            f"{dataset_commit}:{relative_path}",
        )

        require(
            committed_blob == expected_blob,
            f"Locked dataset blob mismatch: {relative_path}",
        )

    print("Extended configuration lock: PASSED")

    return lock

def summarize_validation_records(valid_records, oos_records):
    """Calculate shared validation and blind evaluation metrics."""

    require(
        bool(valid_records) and bool(oos_records),
        "Both valid and OOS samples are required",
    )

    for record in valid_records + oos_records:
        require(
            record["accepted"] is True
            or record["accepted"] is False,
            "Unavailable evaluation decision",
        )

    valid_total = len(valid_records)
    oos_total = len(oos_records)

    valid_rejected = sum(
        row["accepted"] is False
        for row in valid_records
    )

    valid_accepted = valid_total - valid_rejected

    oos_rejected = sum(
        row["accepted"] is False
        for row in oos_records
    )

    per_intent = {}

    for intent in sorted(EXPECTED_CLASSES):
        records = [
            row for row in valid_records
            if row["expected_intent"] == intent
        ]

        total = len(records)

        accepted = sum(
            row["accepted"] is True
            for row in records
        )

        correct_and_accepted = sum(
            row["accepted"] is True
            and row["predicted_intent"] == intent
            for row in records
        )

        per_intent[intent] = {
            "total": total,
            "accepted": accepted,
            "rejected": total - accepted,
            "correct_and_accepted": correct_and_accepted,
            "effective_recall": (
                correct_and_accepted / total
                if total
                else None
            ),
        }

    return {
        "valid_total": valid_total,
        "valid_accepted": valid_accepted,
        "valid_rejected": valid_rejected,
        "valid_acceptance_rate": (
            valid_accepted / valid_total
        ),
        "false_rejection_rate": (
            valid_rejected / valid_total
        ),
        "oos_total": oos_total,
        "oos_rejected": oos_rejected,
        "oos_accepted": oos_total - oos_rejected,
        "oos_rejection_rate": (
            oos_rejected / oos_total
        ),
        "per_intent": per_intent,
        "effective_complaint_recall": (
            per_intent["keluhan"]["effective_recall"]
        ),
    }

def verify_validation_prediction_records(records, *, is_oos):
    """Validate saved predictions before recomputing metrics."""

    require(
        isinstance(records, list) and bool(records),
        "Invalid validation prediction records",
    )

    seen_ids = set()
    expected_intents = set()

    for record in records:
        require(
            isinstance(record, dict),
            "Invalid validation prediction structure",
        )

        sample_id = record.get("id")

        require(
            isinstance(sample_id, str)
            and bool(sample_id.strip())
            and sample_id not in seen_ids,
            "Invalid or duplicate validation sample ID",
        )

        seen_ids.add(sample_id)

        expected = record.get("expected_intent")

        require(
            isinstance(expected, str)
            and (
                expected == "out_of_scope"
                if is_oos
                else expected in EXPECTED_CLASSES
            ),
            "Invalid validation ground-truth intent",
        )

        expected_intents.add(expected)

        predicted = record.get("predicted_intent")

        require(
            isinstance(predicted, str)
            and predicted in EXPECTED_CLASSES,
            "Invalid validation predicted intent",
        )

        confidence = record.get("confidence")

        require(
            type(confidence) in (int, float)
            and 0.0 <= confidence <= 1.0,
            "Invalid validation prediction confidence",
        )

        require(
            record.get("accepted") is True
            or record.get("accepted") is False,
            "Invalid validation guardrail decision",
        )

    if not is_oos:
        require(
            expected_intents == EXPECTED_CLASSES,
            "Missing validation intent classes",
        )

def verify_registered_lock(lock, started_path):
    """Verify that the current lock matches the registered execution."""

    try:
        current_lock = read_json(LOCK_PATH)

        current_hash = sha256_file(LOCK_PATH)

        started = read_json(started_path)

    except (OSError, ValueError):
        raise RuntimeError(
            "Unable to verify registered configuration lock"
        ) from None

    require(
        isinstance(current_lock, dict)
        and isinstance(started, dict),
        "Invalid registered configuration lock",
    )

    require(
        current_lock == lock,
        "Configuration lock changed during evaluation",
    )

    require(
        started.get("configuration_lock_sha256")
        == current_hash,
        "Configuration lock changed during evaluation",
    )

    require(
        started.get("candidate_sha256")
        == lock.get("candidate_sha256"),
        "Registered candidate fingerprint mismatch",
    )

    return current_hash


def verify_validation_completed(lock):
    """Verify that validation completed under the same lock."""

    validation_started_path = (
        RESULT_DIR / "validation_started.json"
    )

    validation_result_path = (
        RESULT_DIR / "validation_results.json"
    )

    require(
        validation_started_path.is_file(),
        "Validation execution marker missing",
    )

    require(
        validation_result_path.is_file(),
        "Validation results missing",
    )

    try:
        started = read_json(validation_started_path)
        result = read_json(validation_result_path)

    except (OSError, ValueError) as error:
        raise RuntimeError(
            "Invalid validation evaluation artifact"
        ) from error

    require(
        isinstance(started, dict)
        and isinstance(result, dict),
        "Invalid validation evaluation structure",
    )

    lock_sha256 = sha256_file(LOCK_PATH)

    candidate_sha256 = lock.get("candidate_sha256")

    require(
        isinstance(candidate_sha256, str)
        and bool(candidate_sha256),
        "Candidate fingerprint missing from lock",
    )

    require(
        started.get("task") == "AI-09"
        and started.get("stage") == "validation"
        and started.get("status") == "started",
        "Invalid validation execution marker",
    )

    require(
        started.get("candidate_sha256")
        == candidate_sha256,
        "Validation marker candidate mismatch",
    )

    require(
        started.get("configuration_lock_sha256")
        == lock_sha256,
        "Validation marker lock mismatch",
    )

    require(
        result.get("task") == "AI-09"
        and result.get("candidate_id") == "C2-R4B"
        and result.get("status") == "completed",
        "Validation result is not completed for C2-R4B",
    )

    require(
        result.get("configuration_lock_sha256")
        == lock_sha256,
        "Validation result lock mismatch",
    )

    require(
        result.get("independent") is False
        and result.get("historical_heldout_text_exposure")
        is True
        and result.get("validation_tuning") is False,
        "Validation protocol disclosure mismatch",
    )

    require(
        result.get("confidence_threshold") == 0.39,
        "Validation confidence threshold mismatch",
    )

    expected_blobs = lock.get("validation_git_blobs")

    require(
        isinstance(expected_blobs, dict)
        and set(expected_blobs) == {
            "data-science/datasets/intent_val.csv",
            "data-science/datasets/oos_val.csv",
        },
        "Locked validation dataset references missing",
    )

    require(
        result.get("dataset_git_blobs")
        == expected_blobs,
        "Validation result dataset mismatch",
    )

    require(
        isinstance(started.get("started_at"), str)
        and bool(started["started_at"].strip())
        and isinstance(result.get("completed_at"), str)
        and bool(result["completed_at"].strip()),
        "Validation execution timestamp missing",
    )

    metrics = result.get("metrics")

    require(
        isinstance(metrics, dict),
        "Validation metrics missing",
    )

    for group in ("valid", "oos"):
        total = metrics.get(f"{group}_total")
        predictions = result.get(f"{group}_predictions")

        require(
            type(total) is int
            and total > 0
            and isinstance(predictions, list)
            and len(predictions) == total,
            "Invalid validation result counts",
        )

    valid_records = result["valid_predictions"]
    oos_records = result["oos_predictions"]

    verify_validation_prediction_records(
        valid_records,
        is_oos=False,
    )

    verify_validation_prediction_records(
        oos_records,
        is_oos=True,
    )

    recomputed_metrics = summarize_validation_records(
        valid_records,
        oos_records,
    )

    require(
        json.dumps(metrics, sort_keys=True)
        == json.dumps(recomputed_metrics, sort_keys=True),
        "Validation metrics integrity mismatch",
    )

    print("Validation metrics integrity: PASSED")
    print("Validation prerequisite: PASSED")

    return result

def verify_historical_oos_completed(lock):
    """Verify historical OOS completion under the same lock."""

    require(
        STARTED_PATH.is_file(),
        "Historical OOS execution marker missing",
    )

    require(
        RESULT_PATH.is_file(),
        "Historical OOS results missing",
    )

    try:
        started = read_json(STARTED_PATH)
        result = read_json(RESULT_PATH)

    except (OSError, ValueError) as error:
        raise RuntimeError(
            "Invalid historical OOS artifact"
        ) from error

    require(
        isinstance(started, dict)
        and isinstance(result, dict),
        "Invalid historical OOS structure",
    )

    lock_hash = sha256_file(LOCK_PATH)

    candidate_hash = lock.get("candidate_sha256")

    require(
        isinstance(candidate_hash, str)
        and bool(candidate_hash),
        "Candidate fingerprint missing from lock",
    )

    require(
        started.get("task") == "AI-09"
        and started.get("status") == "started",
        "Invalid historical OOS execution marker",
    )

    require(
        started.get("candidate_sha256")
        == candidate_hash,
        "Historical OOS marker candidate mismatch",
    )

    require(
        started.get("configuration_lock_sha256")
        == lock_hash,
        "Historical OOS marker lock mismatch",
    )

    require(
        result.get("task") == "AI-09"
        and result.get("configuration") == "C2-R4B",
        "Historical OOS candidate mismatch",
    )

    require(
        result.get("configuration_lock_sha256")
        == lock_hash,
        "Historical OOS result lock mismatch",
    )

    require(
        result.get("model_sha256")
        == EXPECTED_MODEL_SHA256,
        "Historical OOS model fingerprint mismatch",
    )

    require(
        result.get("confidence_threshold") == 0.39,
        "Historical OOS confidence threshold mismatch",
    )

    require(
        result.get("dataset")
        == Path(DATASET_RELATIVE_PATH).name,
        "Historical OOS dataset name mismatch",
    )

    expected_dataset_hash = lock.get(
        "oos_test_sha256"
    )

    require(
        isinstance(expected_dataset_hash, str)
        and len(expected_dataset_hash) == 64
        and all(
            character in "0123456789abcdef"
            for character in expected_dataset_hash
        ),
        "Locked historical OOS fingerprint missing or invalid",
    )

    require(
        result.get("dataset_sha256")
        == expected_dataset_hash,
        "Historical OOS dataset fingerprint mismatch",
    )

    try:
        started_at = datetime.fromisoformat(
            started["started_at"]
        )

        completed_at = datetime.fromisoformat(
            result["completed_at"]
        )

    except (KeyError, TypeError, ValueError) as error:
        raise RuntimeError(
            "Invalid historical OOS timestamp"
        ) from error

    require(
        started_at.utcoffset() is not None
        and completed_at.utcoffset() is not None
        and completed_at >= started_at,
        "Invalid historical OOS timestamp order",
    )

    total = result.get("total")
    accepted = result.get("accepted")
    rejected = result.get("rejected")
    unavailable = result.get("unavailable")

    require(
        all(
            type(value) is int
            for value in (
                total,
                accepted,
                rejected,
                unavailable,
            )
        ),
        "Invalid historical OOS count types",
    )

    require(
        total > 0
        and accepted >= 0
        and rejected >= 0
        and unavailable == 0
        and accepted + rejected == total,
        "Invalid historical OOS evaluation counts",
    )

    records = result.get("predictions")

    require(
        isinstance(records, list)
        and len(records) == total,
        "Invalid historical OOS prediction count",
    )

    seen_ids = set()

    for record in records:
        require(
            isinstance(record, dict),
            "Invalid historical OOS prediction structure",
        )

        sample_id = record.get("id")

        require(
            isinstance(sample_id, str)
            and bool(sample_id.strip())
            and sample_id not in seen_ids,
            "Invalid or duplicate historical OOS sample ID",
        )

        seen_ids.add(sample_id)

        predicted = record.get("predicted_intent")

        require(
            isinstance(predicted, str)
            and predicted in EXPECTED_CLASSES,
            "Invalid historical OOS predicted intent",
        )

        confidence = record.get("confidence")

        require(
            type(confidence) in (int, float)
            and 0.0 <= confidence <= 1.0,
            "Invalid historical OOS prediction confidence",
        )

        require(
            record.get("accepted") is True
            or record.get("accepted") is False,
            "Invalid historical OOS guardrail decision",
        )

    actual_rejected = sum(
        record["accepted"] is False
        for record in records
    )

    actual_accepted = sum(
        record["accepted"] is True
        for record in records
    )

    require(
        actual_rejected == rejected
        and actual_accepted == accepted,
        "Historical OOS prediction counts mismatch",
    )

    rate = result.get("oos_rejection_rate")

    require(
        type(rate) in (int, float)
        and rate == rejected / total,
        "Historical OOS rejection rate mismatch",
    )

    print("Historical OOS prerequisite: PASSED")

    return result


def register_execution(lock):
    RESULT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    require(
        not RESULT_PATH.exists(),
        "Final evaluation results already exist",
    )

    record = {
        "task": "AI-09",
        "started_at": utc_now(),
        "configuration_lock_sha256": (
            sha256_file(LOCK_PATH)
        ),
        "candidate_sha256": (
            lock["candidate_sha256"]
        ),
        "status": "started",
    }

    try:
        with STARTED_PATH.open(
            "x",
            encoding="utf-8",
        ) as file:
            json.dump(
                record,
                file,
                indent=2,
            )

    except FileExistsError as error:
        raise RuntimeError(
            "Final evaluation was already started. "
            "Do not rerun without team review."
        ) from error


def evaluate_final_oos(manifest, lock):
    import joblib
    import numpy as np
    import pandas as pd

    sys.path.insert(
        0,
        str(AI_SERVICE_DIR),
    )

    from app.services.intent_service import (
        preprocess_text,
    )

    from app.services.guardrail_service import (
        GuardrailService,
    )

    dataset_path = (
        ROOT_DIR / DATASET_RELATIVE_PATH
    )

    require(
        dataset_path.is_file(),
        "Final OOS dataset not found",
    )

    actual_blob = git_output(
        "hash-object",
        DATASET_RELATIVE_PATH,
    )

    require(
        actual_blob == lock["oos_test_git_blob"],
        "Final dataset content mismatch",
    )

    dataset_hash = sha256_file(dataset_path)

    require(
        dataset_hash == lock.get("oos_test_sha256"),
        "Final dataset SHA-256 mismatch",
    )

    execution_lock_hash = verify_registered_lock(
        lock,
        STARTED_PATH,
    )

    dataframe = pd.read_csv(
        dataset_path,
        encoding="utf-8",
        keep_default_na=False,
    )

    require(
        len(dataframe) > 0,
        "Final OOS dataset is empty",
    )

    require(
        {"id", "text"}.issubset(dataframe.columns),
        "Invalid dataset columns",
    )

    require(
        dataframe["id"].is_unique,
        "Duplicate dataset IDs",
    )

    require(
        dataframe["text"].str.strip().ne("").all(),
        "Empty dataset messages",
    )

    model = joblib.load(MODEL_PATH)

    classes = [
        str(label)
        for label in model.classes_
    ]

    require(
        len(classes) == 4
        and set(classes) == EXPECTED_CLASSES,
        "Model class mismatch",
    )

    guardrail = GuardrailService(
        confidence_threshold=0.39
    )

    catalog = manifest[
        "evaluation_catalog"
    ]["products"]

    raw_texts = dataframe["text"].tolist()

    texts = [
        preprocess_text(text)
        for text in raw_texts
    ]

    predictions = model.predict(texts)
    probabilities = model.predict_proba(texts)

    require(
        len(predictions) == len(texts),
        "Prediction count mismatch",
    )

    require(
        probabilities.shape
        == (len(texts), len(classes)),
        "Invalid probability shape",
    )

    require(
        np.isfinite(probabilities).all(),
        "Invalid model probability",
    )

    require(
        (
            (probabilities >= 0)
            & (probabilities <= 1)
        ).all(),
        "Probability out of range",
    )

    require(
        np.allclose(
            probabilities.sum(axis=1),
            1.0,
        ),
        "Invalid probability sum",
    )

    records = []

    for index, text in enumerate(raw_texts):
        predicted_intent = str(
            predictions[index]
        )

        class_index = classes.index(
            predicted_intent
        )

        confidence = float(
            probabilities[index, class_index]
        )

        decision = guardrail.evaluate(
            text=text,
            predicted_intent=predicted_intent,
            confidence=confidence,
            product_names=catalog,
        )

        records.append({
            "id": str(
                dataframe.iloc[index]["id"]
            ),
            "predicted_intent": predicted_intent,
            "confidence": confidence,
            "accepted": decision.accepted,
            "reason": decision.reason,
        })

    total = len(records)

    rejected = sum(
        record["accepted"] is False
        for record in records
    )

    accepted = sum(
        record["accepted"] is True
        for record in records
    )

    unavailable = sum(
        record["accepted"] is None
        for record in records
    )

    require(
        rejected + accepted + unavailable == total,
        "Invalid evaluation counts",
    )

    require(
        unavailable == 0,
        "Unexpected unavailable evaluation context",
    )

    require(
        verify_registered_lock(lock, STARTED_PATH)
        == execution_lock_hash,
        "Configuration lock changed during evaluation",
    )

    result = {
        "task": "AI-09",
        "completed_at": utc_now(),
        "configuration": manifest["configuration"]["candidate_id"],
        "confidence_threshold": 0.39,
        "model_sha256": EXPECTED_MODEL_SHA256,
        "configuration_lock_sha256": execution_lock_hash,
        "dataset": dataset_path.name,
        "dataset_sha256": dataset_hash,
        "total": total,
        "rejected": rejected,
        "accepted": accepted,
        "unavailable": unavailable,
        "oos_rejection_rate": rejected / total,
        "evaluation_catalog": "offline_seed_fixture",
        "predictions": records,
    }

    publish_result_exclusive(
        RESULT_PATH,
        result,
        existing_error="Final evaluation results already exist",
    )

    print("Total OOS:", total)
    print("Rejected:", rejected)
    print("Accepted:", accepted)
    print("Unavailable:", unavailable)

    print(
        f"OOS rejection rate: "
        f"{rejected / total:.2%}"
    )

    print("Results:", RESULT_PATH)
    print("FINAL OOS EVALUATION: COMPLETED")







def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--run-final",
        action="store_true",
    )

    args = parser.parse_args()

    manifest = verify_candidate()

    if not args.run_final:
        print("Configuration lock exists:", LOCK_PATH.exists())
        print("Final test accessed: NO")
        print("Final evaluation executed: NO")
        print("PREFLIGHT ONLY: COMPLETED")
        return

    lock = verify_lock()

    require(
        manifest["protocol"].get(
            "evaluation_protocol_agreed"
        ) is True,
        "Evaluation protocol agreement is missing",
    )

    verify_extended_lock(manifest, lock)

    verify_validation_completed(lock)

    register_execution(lock)

    evaluate_final_oos(
        manifest,
        lock,
    )


if __name__ == "__main__":
    main()