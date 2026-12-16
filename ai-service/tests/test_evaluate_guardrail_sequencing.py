"""Synthetic tests for evaluation sequencing safeguards."""

import json

import pytest

from scripts import evaluate_guardrail_final as final


def write_json(path, payload):
    path.write_text(
        json.dumps(payload, indent=2),
        encoding="utf-8",
    )


@pytest.fixture
def validation_artifacts(tmp_path, monkeypatch):
    result_dir = tmp_path / "evaluation"
    result_dir.mkdir()

    lock_path = tmp_path / "guardrail_lock.json"

    lock = {
        "status": "locked",
        "candidate_sha256": "a" * 64,
        "validation_git_blobs": {
            "data-science/datasets/intent_val.csv": (
                "b" * 40
            ),
            "data-science/datasets/oos_val.csv": (
                "c" * 40
            ),
        },
    }

    write_json(lock_path, lock)

    monkeypatch.setattr(
        final,
        "LOCK_PATH",
        lock_path,
    )

    monkeypatch.setattr(
        final,
        "RESULT_DIR",
        result_dir,
    )

    lock_sha256 = final.sha256_file(lock_path)

    started = {
        "task": "AI-09",
        "stage": "validation",
        "status": "started",
        "started_at": "2026-01-01T00:00:00+00:00",
        "candidate_sha256": lock["candidate_sha256"],
        "configuration_lock_sha256": lock_sha256,
    }

    result = {
        "task": "AI-09",
        "candidate_id": "C2-R4B",
        "status": "completed",
        "completed_at": "2026-01-01T00:01:00+00:00",
        "independent": False,
        "historical_heldout_text_exposure": True,
        "validation_tuning": False,
        "confidence_threshold": 0.39,
        "configuration_lock_sha256": lock_sha256,
        "dataset_git_blobs": lock["validation_git_blobs"],
        "valid_predictions": [
            {
                "id": f"synthetic-valid-{index}",
                "expected_intent": intent,
                "predicted_intent": intent,
                "confidence": 0.9,
                "accepted": True,
            }
            for index, intent in enumerate(
                sorted(final.EXPECTED_CLASSES)
            )
        ],
        "oos_predictions": [
            {
                "id": "synthetic-oos-01",
                "expected_intent": "out_of_scope",
                "predicted_intent": "keluhan",
                "confidence": 0.8,
                "accepted": False,
            }
        ],
    }

    result["metrics"] = final.summarize_validation_records(
        result["valid_predictions"],
        result["oos_predictions"],
    )

    started_path = (
        result_dir / "validation_started.json"
    )

    result_path = (
        result_dir / "validation_results.json"
    )

    write_json(started_path, started)
    write_json(result_path, result)

    return {
        "lock": lock,
        "lock_path": lock_path,
        "started": started,
        "result": result,
        "started_path": started_path,
        "result_path": result_path,
    }


def test_completed_validation_is_accepted(
    validation_artifacts,
):
    artifacts = validation_artifacts

    result = final.verify_validation_completed(
        artifacts["lock"]
    )

    assert result["status"] == "completed"

    assert result["candidate_id"] == "C2-R4B"


@pytest.mark.parametrize(
    "artifact_name,expected_error",
    [
        (
            "started_path",
            "Validation execution marker missing",
        ),
        (
            "result_path",
            "Validation results missing",
        ),
    ],
)
def test_missing_validation_artifact_is_rejected(
    validation_artifacts,
    artifact_name,
    expected_error,
):
    artifacts = validation_artifacts

    artifacts[artifact_name].unlink()

    with pytest.raises(
        RuntimeError,
        match=expected_error,
    ):
        final.verify_validation_completed(
            artifacts["lock"]
        )


@pytest.mark.parametrize(
    "artifact_name,key,value,expected_error",
    [
        (
            "started",
            "status",
            "invalid",
            "Invalid validation execution marker",
        ),
        (
            "started",
            "candidate_sha256",
            "wrong-candidate",
            "Validation marker candidate mismatch",
        ),
        (
            "started",
            "configuration_lock_sha256",
            "wrong-lock",
            "Validation marker lock mismatch",
        ),
        (
            "result",
            "status",
            "started",
            "Validation result is not completed",
        ),
        (
            "result",
            "candidate_id",
            "C2-R4",
            "Validation result is not completed",
        ),
        (
            "result",
            "configuration_lock_sha256",
            "wrong-lock",
            "Validation result lock mismatch",
        ),
        (
            "result",
            "independent",
            True,
            "Validation protocol disclosure mismatch",
        ),
        (
            "result",
            "historical_heldout_text_exposure",
            False,
            "Validation protocol disclosure mismatch",
        ),
        (
            "result",
            "validation_tuning",
            True,
            "Validation protocol disclosure mismatch",
        ),
        (
            "result",
            "confidence_threshold",
            0.40,
            "Validation confidence threshold mismatch",
        ),
        (
            "result",
            "dataset_git_blobs",
            {},
            "Validation result dataset mismatch",
        ),
        (
            "result",
            "completed_at",
            "",
            "Validation execution timestamp missing",
        ),
        (
            "result",
            "metrics",
            {},
            "Invalid validation result counts",
        ),
        (
            "result",
            "valid_predictions",
            [],
            "Invalid validation result counts",
        ),
    ],
)
def test_invalid_validation_artifact_is_rejected(
    validation_artifacts,
    artifact_name,
    key,
    value,
    expected_error,
):
    artifacts = validation_artifacts

    payload = artifacts[artifact_name]
    payload[key] = value

    path = artifacts[f"{artifact_name}_path"]

    write_json(path, payload)

    with pytest.raises(
        RuntimeError,
        match=expected_error,
    ):
        final.verify_validation_completed(
            artifacts["lock"]
        )


@pytest.mark.parametrize(
    "artifact_name",
    [
        "started_path",
        "result_path",
    ],
)
def test_malformed_json_is_rejected(
    validation_artifacts,
    artifact_name,
):
    artifacts = validation_artifacts

    artifacts[artifact_name].write_text(
        "{invalid-json",
        encoding="utf-8",
    )

    with pytest.raises(
        RuntimeError,
        match="Invalid validation evaluation artifact",
    ):
        final.verify_validation_completed(
            artifacts["lock"]
        )


def test_changed_lock_file_is_rejected(
    validation_artifacts,
):
    artifacts = validation_artifacts

    changed_lock = {
        **artifacts["lock"],
        "unexpected_change": True,
    }

    write_json(
        artifacts["lock_path"],
        changed_lock,
    )

    with pytest.raises(
        RuntimeError,
        match="Validation marker lock mismatch",
    ):
        final.verify_validation_completed(
            changed_lock
        )

@pytest.fixture
def historical_oos_artifacts(tmp_path, monkeypatch):
    """Create historical OOS artifacts using synthetic data."""

    result_dir = tmp_path / "historical-oos"
    result_dir.mkdir()

    lock_path = tmp_path / "guardrail_lock.json"

    started_path = result_dir / "started.json"

    result_path = (
        result_dir / "final_oos_results.json"
    )

    lock = {
        "status": "locked",
        "candidate_sha256": "a" * 64,
        "oos_test_git_blob": "b" * 40,
        "oos_test_sha256": "c" * 64,
    }

    write_json(lock_path, lock)

    monkeypatch.setattr(
        final, "LOCK_PATH", lock_path
    )

    monkeypatch.setattr(
        final, "RESULT_DIR", result_dir
    )

    monkeypatch.setattr(
        final, "STARTED_PATH", started_path
    )

    monkeypatch.setattr(
        final, "RESULT_PATH", result_path
    )

    lock_hash = final.sha256_file(lock_path)

    started = {
        "task": "AI-09",
        "status": "started",
        "started_at": "2026-01-01T00:02:00+00:00",
        "candidate_sha256": lock["candidate_sha256"],
        "configuration_lock_sha256": lock_hash,
    }

    result = {
        "task": "AI-09",
        "configuration": "C2-R4B",
        "completed_at": "2026-01-01T00:03:00+00:00",
        "confidence_threshold": 0.39,
        "model_sha256": final.EXPECTED_MODEL_SHA256,
        "configuration_lock_sha256": lock_hash,
        "dataset": "oos_test.csv",
        "dataset_sha256": lock["oos_test_sha256"],
        "total": 2,
        "accepted": 1,
        "rejected": 1,
        "unavailable": 0,
        "oos_rejection_rate": 0.5,
        "evaluation_catalog": "offline_seed_fixture",
        "predictions": [
            {
                "id": "synthetic-oos-01",
                "predicted_intent": "tanya_sop",
                "confidence": 0.85,
                "accepted": False,
                "reason": "synthetic_rejected",
            },
            {
                "id": "synthetic-oos-02",
                "predicted_intent": "cek_stok_potongan",
                "confidence": 0.8,
                "accepted": True,
                "reason": "synthetic_accepted",
            },
        ],
    }

    write_json(started_path, started)
    write_json(result_path, result)

    return {
        "lock": lock,
        "lock_path": lock_path,
        "started": started,
        "result": result,
        "started_path": started_path,
        "result_path": result_path,
    }


def test_completed_historical_oos_is_accepted(
    historical_oos_artifacts,
):
    artifacts = historical_oos_artifacts

    result = final.verify_historical_oos_completed(
        artifacts["lock"]
    )

    assert result["configuration"] == "C2-R4B"
    assert result["oos_rejection_rate"] == 0.5
    assert result["total"] == 2


@pytest.mark.parametrize(
    "artifact_name,expected_error",
    [
        (
            "started_path",
            "Historical OOS execution marker missing",
        ),
        (
            "result_path",
            "Historical OOS results missing",
        ),
    ],
)
def test_missing_historical_oos_artifacts(
    historical_oos_artifacts,
    artifact_name,
    expected_error,
):
    artifacts = historical_oos_artifacts

    artifacts[artifact_name].unlink()

    with pytest.raises(
        RuntimeError,
        match=expected_error,
    ):
        final.verify_historical_oos_completed(
            artifacts["lock"]
        )


@pytest.mark.parametrize(
    "artifact_name",
    [
        "started_path",
        "result_path",
    ],
)
def test_malformed_historical_oos_artifacts(
    historical_oos_artifacts,
    artifact_name,
):
    artifacts = historical_oos_artifacts

    artifacts[artifact_name].write_text(
        "{invalid-json",
        encoding="utf-8",
    )

    with pytest.raises(
        RuntimeError,
        match="Invalid historical OOS artifact",
    ):
        final.verify_historical_oos_completed(
            artifacts["lock"]
        )


@pytest.mark.parametrize(
    "artifact_name,key,value,expected_error",
    [
        (
            "started",
            "candidate_sha256",
            "wrong-candidate",
            "Historical OOS marker candidate mismatch",
        ),
        (
            "started",
            "configuration_lock_sha256",
            "wrong-lock",
            "Historical OOS marker lock mismatch",
        ),
        (
            "started",
            "task",
            "AI-08",
            "Invalid historical OOS execution marker",
        ),
        (
            "result",
            "configuration",
            "C2-R4",
            "Historical OOS candidate mismatch",
        ),
        (
            "result",
            "configuration_lock_sha256",
            "wrong-lock",
            "Historical OOS result lock mismatch",
        ),
        (
            "result",
            "model_sha256",
            "wrong-model",
            "Historical OOS model fingerprint mismatch",
        ),
        (
            "result",
            "confidence_threshold",
            0.40,
            "Historical OOS confidence threshold mismatch",
        ),
        (
            "result",
            "dataset",
            "oos_dev.csv",
            "Historical OOS dataset name mismatch",
        ),
        (
            "result",
            "dataset_sha256",
            "wrong-dataset-hash",
            "Historical OOS dataset fingerprint mismatch",
        ),
        (
            "result",
            "total",
            True,
            "Invalid historical OOS count types",
        ),
        (
            "result",
            "unavailable",
            1,
            "Invalid historical OOS evaluation counts",
        ),
        (
            "result",
            "rejected",
            3,
            "Invalid historical OOS evaluation counts",
        ),
        (
            "result",
            "oos_rejection_rate",
            1.0,
            "Historical OOS rejection rate mismatch",
        ),
        (
            "result",
            "completed_at",
            "invalid-timestamp",
            "Invalid historical OOS timestamp",
        ),
    ],
)
def test_invalid_historical_oos_artifact_fields(
    historical_oos_artifacts,
    artifact_name,
    key,
    value,
    expected_error,
):
    artifacts = historical_oos_artifacts

    payload = artifacts[artifact_name]
    payload[key] = value

    write_json(
        artifacts[f"{artifact_name}_path"],
        payload,
    )

    with pytest.raises(
        RuntimeError,
        match=expected_error,
    ):
        final.verify_historical_oos_completed(
            artifacts["lock"]
        )


def test_missing_locked_historical_dataset_hash(
    historical_oos_artifacts,
):
    artifacts = historical_oos_artifacts

    incomplete_lock = dict(artifacts["lock"])

    incomplete_lock.pop("oos_test_sha256")

    with pytest.raises(
        RuntimeError,
        match="Locked historical OOS fingerprint missing",
    ):
        final.verify_historical_oos_completed(
            incomplete_lock
        )


@pytest.mark.parametrize(
    "scenario,expected_error",
    [
        (
            "unavailable_decision",
            "Invalid historical OOS guardrail decision",
        ),
        (
            "duplicate_id",
            "Invalid or duplicate historical OOS sample ID",
        ),
        (
            "boolean_confidence",
            "Invalid historical OOS prediction confidence",
        ),
    ],
)
def test_invalid_historical_oos_predictions(
    historical_oos_artifacts,
    scenario,
    expected_error,
):
    artifacts = historical_oos_artifacts

    result = artifacts["result"]
    records = result["predictions"]

    if scenario == "unavailable_decision":
        records[0]["accepted"] = None

    elif scenario == "duplicate_id":
        records[1]["id"] = records[0]["id"]

    elif scenario == "boolean_confidence":
        records[0]["confidence"] = True

    write_json(
        artifacts["result_path"],
        result,
    )

    with pytest.raises(
        RuntimeError,
        match=expected_error,
    ):
        final.verify_historical_oos_completed(
            artifacts["lock"]
        )

@pytest.fixture
def extended_lock_artifacts(tmp_path, monkeypatch):
    """Create an extended lock using synthetic artifacts only."""

    root_dir = tmp_path / "repository"
    root_dir.mkdir()

    candidate_path = root_dir / "candidate.json"

    lock_path = root_dir / "guardrail_lock.json"

    scripts_dir = root_dir / "ai-service" / "scripts"

    scripts_dir.mkdir(parents=True)

    evaluator_files = {
        "evaluation_script_sha256": (
            scripts_dir / "evaluate_guardrail_final.py"
        ),
        "validation_evaluator_sha256": (
            scripts_dir / "evaluate_guardrail_validation.py"
        ),
        "blind_evaluator_sha256": (
            scripts_dir / "evaluate_guardrail_blind.py"
        ),
    }

    for field, path in evaluator_files.items():
        path.write_text(
            f"# Synthetic fixture: {field}\n",
            encoding="utf-8",
        )

    dataset_commit = "a" * 40

    dataset_blobs = {
        "data-science/datasets/intent_val.csv": (
            "b" * 40
        ),
        "data-science/datasets/oos_val.csv": (
            "c" * 40
        ),
        "data-science/datasets/oos_test.csv": (
            "d" * 40
        ),
    }

    manifest = {
        "task": "AI-09",
        "configuration": {
            "candidate_id": "C2-R4B",
            "confidence_threshold": 0.39,
        },
        "protocol": {
            "evaluation_protocol_agreed": True,
            "configuration_locked": True,
            "model_retrained": False,
            "validation_tuning": False,
        },
        "references": {
            "ds05_dataset_commit": "aaaaaaa",
        },
    }

    write_json(candidate_path, manifest)

    lock = {
        "status": "locked",
        "candidate_sha256": final.sha256_file(
            candidate_path
        ),
        "dataset_commit": dataset_commit,
        "validation_git_blobs": {
            "data-science/datasets/intent_val.csv": (
                dataset_blobs[
                    "data-science/datasets/intent_val.csv"
                ]
            ),
            "data-science/datasets/oos_val.csv": (
                dataset_blobs[
                    "data-science/datasets/oos_val.csv"
                ]
            ),
        },
        "oos_test_git_blob": dataset_blobs[
            "data-science/datasets/oos_test.csv"
        ],
        "oos_test_sha256": "e" * 64,
        "blind_dataset_sha256": "f" * 64,
        "blind_protocol_sha256": "1" * 64,
    }

    for field, path in evaluator_files.items():
        lock[field] = final.sha256_file(path)

    write_json(lock_path, lock)

    monkeypatch.setattr(
        final, "ROOT_DIR", root_dir
    )

    monkeypatch.setattr(
        final, "CANDIDATE_PATH", candidate_path
    )

    monkeypatch.setattr(
        final, "LOCK_PATH", lock_path
    )

    def fake_git_output(*args):
        assert args[0] == "rev-parse"

        reference = args[1]

        if reference == "aaaaaaa^{commit}":
            return dataset_commit

        prefix = f"{dataset_commit}:"

        assert reference.startswith(prefix)

        relative_path = reference[len(prefix):]

        return dataset_blobs[relative_path]

    monkeypatch.setattr(
        final,
        "git_output",
        fake_git_output,
    )

    return {
        "manifest": manifest,
        "lock": lock,
        "candidate_path": candidate_path,
        "lock_path": lock_path,
        "evaluator_files": evaluator_files,
    }


def test_valid_extended_lock(
    extended_lock_artifacts,
):
    artifacts = extended_lock_artifacts

    result = final.verify_extended_lock(
        artifacts["manifest"],
        artifacts["lock"],
    )

    assert result == artifacts["lock"]


@pytest.mark.parametrize(
    "field",
    [
        "candidate_sha256",
        "evaluation_script_sha256",
        "validation_evaluator_sha256",
        "blind_evaluator_sha256",
        "oos_test_sha256",
        "blind_dataset_sha256",
        "blind_protocol_sha256",
    ],
)
def test_missing_extended_lock_fingerprint(
    extended_lock_artifacts,
    field,
):
    artifacts = extended_lock_artifacts

    artifacts["lock"].pop(field)

    write_json(
        artifacts["lock_path"],
        artifacts["lock"],
    )

    with pytest.raises(
        RuntimeError,
        match="Missing or invalid lock fingerprint",
    ):
        final.verify_extended_lock(
            artifacts["manifest"],
            artifacts["lock"],
        )


@pytest.mark.parametrize(
    "field",
    [
        "evaluation_script_sha256",
        "validation_evaluator_sha256",
        "blind_evaluator_sha256",
    ],
)
def test_modified_locked_evaluator_is_rejected(
    extended_lock_artifacts,
    field,
):
    artifacts = extended_lock_artifacts

    path = artifacts["evaluator_files"][field]

    path.write_text(
        "# Modified synthetic evaluator\n",
        encoding="utf-8",
    )

    with pytest.raises(
        RuntimeError,
        match="Locked evaluator fingerprint mismatch",
    ):
        final.verify_extended_lock(
            artifacts["manifest"],
            artifacts["lock"],
        )


def test_extended_lock_content_mismatch(
    extended_lock_artifacts,
):
    artifacts = extended_lock_artifacts

    changed_lock = {
        **artifacts["lock"],
        "unexpected_change": True,
    }

    write_json(
        artifacts["lock_path"],
        changed_lock,
    )

    with pytest.raises(
        RuntimeError,
        match="Configuration lock content mismatch",
    ):
        final.verify_extended_lock(
            artifacts["manifest"],
            artifacts["lock"],
        )


def test_unlocked_candidate_is_rejected(
    extended_lock_artifacts,
):
    artifacts = extended_lock_artifacts

    artifacts["manifest"]["protocol"][
        "configuration_locked"
    ] = False

    with pytest.raises(
        RuntimeError,
        match="Candidate configuration not locked",
    ):
        final.verify_extended_lock(
            artifacts["manifest"],
            artifacts["lock"],
        )


def test_extended_lock_candidate_manifest_mismatch(
    extended_lock_artifacts,
):
    artifacts = extended_lock_artifacts

    modified_manifest = {
        **artifacts["manifest"],
        "unexpected_change": True,
    }

    write_json(
        artifacts["candidate_path"],
        modified_manifest,
    )

    with pytest.raises(
        RuntimeError,
        match="Candidate manifest fingerprint mismatch",
    ):
        final.verify_extended_lock(
            artifacts["manifest"],
            artifacts["lock"],
        )


def test_extended_lock_dataset_commit_mismatch(
    extended_lock_artifacts,
):
    artifacts = extended_lock_artifacts

    artifacts["lock"]["dataset_commit"] = "9" * 40

    write_json(
        artifacts["lock_path"],
        artifacts["lock"],
    )

    with pytest.raises(
        RuntimeError,
        match="Locked dataset commit mismatch",
    ):
        final.verify_extended_lock(
            artifacts["manifest"],
            artifacts["lock"],
        )


def test_extended_lock_dataset_blob_mismatch(
    extended_lock_artifacts,
):
    artifacts = extended_lock_artifacts

    artifacts["lock"]["oos_test_git_blob"] = (
        "9" * 40
    )

    write_json(
        artifacts["lock_path"],
        artifacts["lock"],
    )

    with pytest.raises(
        RuntimeError,
        match="Locked dataset blob mismatch",
    ):
        final.verify_extended_lock(
            artifacts["manifest"],
            artifacts["lock"],
        )


def test_extended_lock_missing_validation_references(
    extended_lock_artifacts,
):
    artifacts = extended_lock_artifacts

    artifacts["lock"]["validation_git_blobs"] = {}

    write_json(
        artifacts["lock_path"],
        artifacts["lock"],
    )

    with pytest.raises(
        RuntimeError,
        match="Locked validation dataset references missing",
    ):
        final.verify_extended_lock(
            artifacts["manifest"],
            artifacts["lock"],
        )

@pytest.fixture
def validation_execution_artifacts(
    extended_lock_artifacts,
    monkeypatch,
):
    """Prepare isolated fixtures for validation execution."""

    import sys
    from pathlib import Path
    from types import SimpleNamespace
    from unittest.mock import Mock

    from scripts import (
        evaluate_guardrail_validation as validation,
    )

    from app.services import (
        intent_service,
        guardrail_service,
    )

    artifacts = extended_lock_artifacts

    manifest = artifacts["manifest"]
    lock = artifacts["lock"]

    manifest["evaluation_catalog"] = {
        "products": ["Synthetic Product"],
    }

    write_json(
        artifacts["candidate_path"],
        manifest,
    )

    lock["candidate_sha256"] = final.sha256_file(
        artifacts["candidate_path"]
    )

    validation_source = Path(
        validation.__file__
    )

    validation_fixture_path = artifacts[
        "evaluator_files"
    ]["validation_evaluator_sha256"]

    validation_fixture_path.write_bytes(
        validation_source.read_bytes()
    )

    lock["validation_evaluator_sha256"] = (
        final.sha256_file(validation_fixture_path)
    )

    write_json(
        artifacts["lock_path"],
        lock,
    )

    result_dir = final.ROOT_DIR / "results"
    result_dir.mkdir()

    monkeypatch.setattr(
        final,
        "RESULT_DIR",
        result_dir,
    )

    monkeypatch.setattr(
        final,
        "STARTED_PATH",
        result_dir / "started.json",
    )

    monkeypatch.setattr(
        final,
        "RESULT_PATH",
        result_dir / "final_oos_results.json",
    )

    validation_started = (
        result_dir / "validation_started.json"
    )

    validation_result = (
        result_dir / "validation_results.json"
    )

    monkeypatch.setattr(
        validation,
        "VALIDATION_STARTED_PATH",
        validation_started,
    )

    monkeypatch.setattr(
        validation,
        "VALIDATION_RESULT_PATH",
        validation_result,
    )

    monkeypatch.setattr(
        sys,
        "path",
        sys.path.copy(),
    )

    valid_path = (
        final.ROOT_DIR
        / validation.VALIDATION_PATHS["valid"]
    )

    oos_path = (
        final.ROOT_DIR
        / validation.VALIDATION_PATHS["oos"]
    )

    valid_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    predictions = {}

    valid_lines = ["id,text,intent"]

    for index, intent in enumerate(
        sorted(final.EXPECTED_CLASSES)
    ):
        text = f"synthetic valid {index}"

        predictions[text] = intent

        valid_lines.append(
            f"V{index},{text},{intent}"
        )

    valid_path.write_text(
        "\n".join(valid_lines) + "\n",
        encoding="utf-8",
    )

    oos_path.write_text(
        "id,text\n"
        "O001,synthetic oos message\n",
        encoding="utf-8",
    )

    classifier = Mock()

    classifier.predict.side_effect = (
        lambda text: (
            predictions.get(text, "keluhan"),
            0.9,
        )
    )

    guardrail = Mock()

    guardrail.evaluate.side_effect = (
        lambda **kwargs: SimpleNamespace(
            accepted=not kwargs["text"].startswith(
                "synthetic oos"
            ),
            reason="synthetic_decision",
        )
    )

    classifier_factory = Mock(
        return_value=classifier
    )

    guardrail_factory = Mock(
        return_value=guardrail
    )

    monkeypatch.setattr(
        intent_service,
        "IntentService",
        classifier_factory,
    )

    monkeypatch.setattr(
        guardrail_service,
        "GuardrailService",
        guardrail_factory,
    )

    original_load_rows = validation.load_rows

    load_rows = Mock(
        wraps=original_load_rows
    )

    monkeypatch.setattr(
        validation,
        "load_rows",
        load_rows,
    )

    git_metadata = final.git_output

    hash_calls = []

    working_blobs = dict(
        lock["validation_git_blobs"]
    )

    def fake_git_output(*args):
        if args[0] == "hash-object":
            assert validation_started.is_file()

            relative_path = args[1]

            hash_calls.append(relative_path)

            return working_blobs[relative_path]

        return git_metadata(*args)

    monkeypatch.setattr(
        final,
        "git_output",
        fake_git_output,
    )

    return {
        **artifacts,
        "validation": validation,
        "result_dir": result_dir,
        "validation_started": validation_started,
        "validation_result": validation_result,
        "classifier": classifier,
        "guardrail": guardrail,
        "classifier_factory": classifier_factory,
        "guardrail_factory": guardrail_factory,
        "load_rows": load_rows,
        "hash_calls": hash_calls,
        "working_blobs": working_blobs,
    }


def test_successful_simulated_validation_execution(
    validation_execution_artifacts,
):
    artifacts = validation_execution_artifacts
    validation = artifacts["validation"]

    validation.run_validation(
        artifacts["manifest"],
        artifacts["lock"],
    )

    assert artifacts[
        "validation_started"
    ].is_file()

    assert artifacts[
        "validation_result"
    ].is_file()

    result = final.read_json(
        artifacts["validation_result"]
    )

    assert result["task"] == "AI-09"
    assert result["candidate_id"] == "C2-R4B"
    assert result["status"] == "completed"

    assert result["independent"] is False

    assert (
        result["historical_heldout_text_exposure"]
        is True
    )

    metrics = result["metrics"]

    assert metrics["valid_total"] == 4
    assert metrics["oos_total"] == 1

    assert metrics["false_rejection_rate"] == 0.0
    assert metrics["oos_rejection_rate"] == 1.0

    assert (
        metrics["effective_complaint_recall"]
        == 1.0
    )

    assert len(artifacts["hash_calls"]) == 2

    artifacts["classifier_factory"].assert_called_once_with(
        model_path=final.MODEL_PATH,
    )

    assert artifacts["load_rows"].call_count == 2
    assert artifacts["classifier"].predict.call_count == 5
    assert artifacts["guardrail"].evaluate.call_count == 5

    final.verify_validation_completed(
        artifacts["lock"]
    )

    with pytest.raises(
        RuntimeError,
        match="Validation results already exist",
    ):
        validation.run_validation(
            artifacts["manifest"],
            artifacts["lock"],
        )

    assert len(artifacts["hash_calls"]) == 2

    assert artifacts["load_rows"].call_count == 2
    assert artifacts["classifier"].predict.call_count == 5


@pytest.mark.parametrize(
    "scenario,expected_error",
    [
        (
            "missing_blind_commitment",
            "Missing or invalid lock fingerprint: blind_dataset_sha256",
        ),
        (
            "modified_blind_evaluator",
            "Locked evaluator fingerprint mismatch: blind_evaluator_sha256",
        ),
    ],
)
def test_validation_blocks_invalid_extended_lock(
    validation_execution_artifacts,
    scenario,
    expected_error,
):
    artifacts = validation_execution_artifacts

    if scenario == "missing_blind_commitment":
        artifacts["lock"].pop(
            "blind_dataset_sha256"
        )

        write_json(
            artifacts["lock_path"],
            artifacts["lock"],
        )

    elif scenario == "modified_blind_evaluator":
        path = artifacts["evaluator_files"][
            "blind_evaluator_sha256"
        ]

        path.write_text(
            "# Modified synthetic evaluator\n",
            encoding="utf-8",
        )

    with pytest.raises(
        RuntimeError,
        match=expected_error,
    ):
        artifacts["validation"].run_validation(
            artifacts["manifest"],
            artifacts["lock"],
        )

    assert not artifacts[
        "validation_started"
    ].exists()

    assert not artifacts[
        "validation_result"
    ].exists()

    assert artifacts["hash_calls"] == []

    artifacts["load_rows"].assert_not_called()
    artifacts["classifier_factory"].assert_not_called()
    artifacts["guardrail_factory"].assert_not_called()


@pytest.mark.parametrize(
    "marker_name,expected_error",
    [
        (
            "started.json",
            "OOS final evaluation already started",
        ),
        (
            "final_oos_results.json",
            "OOS final evaluation already started",
        ),
        (
            "blind_started.json",
            "Fresh blind evaluation already started",
        ),
        (
            "blind_results.json",
            "Fresh blind evaluation already started",
        ),
    ],
)
def test_validation_blocks_later_stage_artifacts(
    validation_execution_artifacts,
    marker_name,
    expected_error,
):
    artifacts = validation_execution_artifacts

    marker_path = (
        artifacts["result_dir"] / marker_name
    )

    write_json(marker_path, {})

    with pytest.raises(
        RuntimeError,
        match=expected_error,
    ):
        artifacts["validation"].run_validation(
            artifacts["manifest"],
            artifacts["lock"],
        )

    assert not artifacts[
        "validation_started"
    ].exists()

    assert artifacts["hash_calls"] == []

    artifacts["load_rows"].assert_not_called()
    artifacts["classifier_factory"].assert_not_called()


def test_validation_dataset_mismatch_blocks_inference(
    validation_execution_artifacts,
):
    artifacts = validation_execution_artifacts

    relative_path = artifacts[
        "validation"
    ].VALIDATION_PATHS["valid"]

    artifacts["working_blobs"][
        relative_path
    ] = "0" * 40

    with pytest.raises(
        RuntimeError,
        match="Validation dataset fingerprint mismatch",
    ):
        artifacts["validation"].run_validation(
            artifacts["manifest"],
            artifacts["lock"],
        )

    assert artifacts[
        "validation_started"
    ].exists()

    assert not artifacts[
        "validation_result"
    ].exists()

    artifacts["load_rows"].assert_not_called()
    artifacts["classifier_factory"].assert_not_called()
    artifacts["guardrail_factory"].assert_not_called()

    with pytest.raises(
        RuntimeError,
        match="Validation already started",
    ):
        artifacts["validation"].run_validation(
            artifacts["manifest"],
            artifacts["lock"],
        )

    assert len(artifacts["hash_calls"]) == 1

@pytest.fixture
def blind_execution_artifacts(
    validation_execution_artifacts,
    monkeypatch,
):
    """Prepare an isolated three-stage synthetic evaluation."""

    import hashlib

    from pathlib import Path
    from types import SimpleNamespace
    from unittest.mock import Mock

    from scripts import (
        evaluate_guardrail_blind as blind,
    )

    artifacts = validation_execution_artifacts

    manifest = artifacts["manifest"]
    lock = artifacts["lock"]
    result_dir = artifacts["result_dir"]

    dataset_path = final.ROOT_DIR / "synthetic_blind.json"
    protocol_path = final.ROOT_DIR / "synthetic_protocol.json"

    predictions = {}

    valid_rows = []

    for index, intent in enumerate(
        sorted(final.EXPECTED_CLASSES)
    ):
        text = f"blind synthetic valid {index}"

        predictions[text] = intent

        valid_rows.append({
            "id": f"BV{index}",
            "text": text,
            "intent": intent,
        })

    oos_rows = [{
        "id": "BO001",
        "text": "blind synthetic unrelated message",
        "intent": "out_of_scope",
    }]

    payload = {
        "valid": valid_rows,
        "oos": oos_rows,
    }

    write_json(dataset_path, payload)

    write_json(
        protocol_path,
        {
            "synthetic": True,
            "candidate_id": "C2-R4B",
        },
    )

    lock["blind_dataset_sha256"] = (
        hashlib.sha256(
            dataset_path.read_bytes()
        ).hexdigest()
    )

    lock["blind_protocol_sha256"] = (
        hashlib.sha256(
            protocol_path.read_bytes()
        ).hexdigest()
    )

    blind_source = Path(blind.__file__)

    blind_fixture_path = artifacts[
        "evaluator_files"
    ]["blind_evaluator_sha256"]

    blind_fixture_path.write_bytes(
        blind_source.read_bytes()
    )

    lock["blind_evaluator_sha256"] = (
        final.sha256_file(blind_fixture_path)
    )

    write_json(
        artifacts["lock_path"],
        lock,
    )

    # Complete validation using synthetic dependencies.
    artifacts["validation"].run_validation(
        manifest,
        lock,
    )

    lock_hash = final.sha256_file(
        artifacts["lock_path"]
    )

    # Prepare synthetic historical OOS artifacts.
    historical_started = {
        "task": "AI-09",
        "status": "started",
        "started_at": final.utc_now(),
        "candidate_sha256": lock["candidate_sha256"],
        "configuration_lock_sha256": lock_hash,
    }

    write_json(
        final.STARTED_PATH,
        historical_started,
    )

    historical_result = {
        "task": "AI-09",
        "configuration": "C2-R4B",
        "completed_at": final.utc_now(),
        "confidence_threshold": 0.39,
        "model_sha256": final.EXPECTED_MODEL_SHA256,
        "configuration_lock_sha256": lock_hash,
        "dataset": "oos_test.csv",
        "dataset_sha256": lock["oos_test_sha256"],
        "total": 1,
        "accepted": 0,
        "rejected": 1,
        "unavailable": 0,
        "oos_rejection_rate": 1.0,
        "predictions": [{
            "id": "HO001",
            "predicted_intent": "keluhan",
            "confidence": 0.9,
            "accepted": False,
        }],
    }

    write_json(
        final.RESULT_PATH,
        historical_result,
    )

    blind_started = (
        result_dir / "blind_started.json"
    )

    blind_result = (
        result_dir / "blind_results.json"
    )

    monkeypatch.setattr(
        blind,
        "BLIND_STARTED_PATH",
        blind_started,
    )

    monkeypatch.setattr(
        blind,
        "BLIND_RESULT_PATH",
        blind_result,
    )

    classifier = Mock()

    classifier.predict.side_effect = (
        lambda text: (
            predictions.get(text, "keluhan"),
            0.9,
        )
    )

    guardrail = Mock()

    guardrail.evaluate.side_effect = (
        lambda **kwargs: SimpleNamespace(
            accepted=(
                "unrelated" not in kwargs["text"]
            ),
            reason="synthetic_decision",
        )
    )

    classifier_factory = Mock(
        return_value=classifier
    )

    guardrail_factory = Mock(
        return_value=guardrail
    )

    original_loader = blind.load_committed_blind_rows

    def load_after_registration(path, locked):
        assert blind_started.is_file()

        return original_loader(path, locked)

    blind_loader = Mock(
        side_effect=load_after_registration
    )

    monkeypatch.setattr(
        blind,
        "load_committed_blind_rows",
        blind_loader,
    )

    return {
        **artifacts,
        "blind": blind,
        "dataset_path": dataset_path,
        "protocol_path": protocol_path,
        "payload": payload,
        "blind_started": blind_started,
        "blind_result": blind_result,
        "blind_loader": blind_loader,
        "blind_classifier": classifier,
        "blind_guardrail": guardrail,
        "blind_classifier_factory": classifier_factory,
        "blind_guardrail_factory": guardrail_factory,
    }


def execute_synthetic_blind(artifacts):
    return artifacts["blind"].run_blind_synthetic(
        artifacts["manifest"],
        artifacts["lock"],
        artifacts["dataset_path"],
        artifacts["protocol_path"],
        synthetic_root=final.ROOT_DIR,
        classifier_factory=artifacts[
            "blind_classifier_factory"
        ],
        guardrail_factory=artifacts[
            "blind_guardrail_factory"
        ],
    )


def test_successful_simulated_blind_execution(
    blind_execution_artifacts,
):
    artifacts = blind_execution_artifacts

    result = execute_synthetic_blind(
        artifacts
    )

    assert artifacts["blind_started"].is_file()
    assert artifacts["blind_result"].is_file()

    assert result["status"] == "completed"

    assert (
        result["execution_mode"]
        == "synthetic_preparation"
    )

    assert (
        result["validation_prerequisite_verified"]
        is True
    )

    assert (
        result["historical_oos_prerequisite_verified"]
        is True
    )

    metrics = result["metrics"]

    assert metrics["valid_total"] == 4
    assert metrics["oos_total"] == 1

    assert metrics["false_rejection_rate"] == 0.0
    assert metrics["oos_rejection_rate"] == 1.0
    assert metrics["effective_complaint_recall"] == 1.0

    assert (
        artifacts["blind_classifier"]
        .predict.call_count == 5
    )

    assert (
        artifacts["blind_guardrail"]
        .evaluate.call_count == 5
    )

    serialized = artifacts[
        "blind_result"
    ].read_text(encoding="utf-8")

    for group in ("valid", "oos"):
        for row in artifacts["payload"][group]:
            assert row["text"] not in serialized

    original_result = artifacts[
        "blind_result"
    ].read_bytes()

    with pytest.raises(
        RuntimeError,
        match="Fresh blind results already exist",
    ):
        execute_synthetic_blind(artifacts)

    assert (
        artifacts["blind_result"].read_bytes()
        == original_result
    )

    assert artifacts["blind_loader"].call_count == 1


@pytest.mark.parametrize(
    "scenario,expected_error",
    [
        (
            "missing_validation_result",
            "Validation results missing",
        ),
        (
            "missing_historical_result",
            "Historical OOS results missing",
        ),
        (
            "invalid_stage_order",
            "Invalid evaluation stage order",
        ),
        (
            "modified_protocol",
            "blind protocol SHA-256 mismatch",
        ),
        (
            "invalid_extended_lock",
            "Missing or invalid lock fingerprint",
        ),
    ],
)
def test_blind_blocks_invalid_prerequisites(
    blind_execution_artifacts,
    scenario,
    expected_error,
):
    from datetime import datetime, timedelta

    artifacts = blind_execution_artifacts

    if scenario == "missing_validation_result":
        artifacts["validation_result"].unlink()

    elif scenario == "missing_historical_result":
        final.RESULT_PATH.unlink()

    elif scenario == "invalid_stage_order":
        validation_result = final.read_json(
            artifacts["validation_result"]
        )

        validation_end = datetime.fromisoformat(
            validation_result["completed_at"]
        )

        earlier = (
            validation_end - timedelta(seconds=1)
        ).isoformat()

        started = final.read_json(
            final.STARTED_PATH
        )

        started["started_at"] = earlier

        write_json(
            final.STARTED_PATH,
            started,
        )

    elif scenario == "modified_protocol":
        artifacts["protocol_path"].write_bytes(
            b"Modified synthetic protocol"
        )

    elif scenario == "invalid_extended_lock":
        artifacts["lock"].pop(
            "blind_dataset_sha256"
        )

        write_json(
            artifacts["lock_path"],
            artifacts["lock"],
        )

    with pytest.raises(
        RuntimeError,
        match=expected_error,
    ):
        execute_synthetic_blind(artifacts)

    assert not artifacts["blind_started"].exists()
    assert not artifacts["blind_result"].exists()

    artifacts["blind_loader"].assert_not_called()

    artifacts[
        "blind_classifier_factory"
    ].assert_not_called()

    artifacts[
        "blind_guardrail_factory"
    ].assert_not_called()


def test_blind_dataset_mismatch_retains_marker(
    blind_execution_artifacts,
):
    artifacts = blind_execution_artifacts

    artifacts["dataset_path"].write_bytes(
        b"Modified synthetic dataset"
    )

    with pytest.raises(
        RuntimeError,
        match="blind dataset SHA-256 mismatch",
    ):
        execute_synthetic_blind(artifacts)

    assert artifacts["blind_started"].is_file()
    assert not artifacts["blind_result"].exists()

    artifacts[
        "blind_classifier_factory"
    ].assert_not_called()

    artifacts[
        "blind_guardrail_factory"
    ].assert_not_called()

    with pytest.raises(
        RuntimeError,
        match="Fresh blind evaluation already started",
    ):
        execute_synthetic_blind(artifacts)

    assert artifacts["blind_loader"].call_count == 1


@pytest.mark.parametrize(
    "artifact_name,expected_error",
    [
        (
            "blind_started",
            "Fresh blind evaluation already started",
        ),
        (
            "blind_result",
            "Fresh blind results already exist",
        ),
    ],
)
def test_existing_blind_artifacts_block_execution(
    blind_execution_artifacts,
    artifact_name,
    expected_error,
):
    artifacts = blind_execution_artifacts

    path = artifacts[artifact_name]

    write_json(
        path,
        {"synthetic": True},
    )

    original = path.read_bytes()

    with pytest.raises(
        RuntimeError,
        match=expected_error,
    ):
        execute_synthetic_blind(artifacts)

    assert path.read_bytes() == original

    artifacts["blind_loader"].assert_not_called()

    artifacts[
        "blind_classifier_factory"
    ].assert_not_called()

    artifacts[
        "blind_guardrail_factory"
    ].assert_not_called()

def test_blind_lock_change_during_inference(
    blind_execution_artifacts,
):
    """Reject result publication when the lock changes."""

    artifacts = blind_execution_artifacts

    def mutate_lock_and_predict(text):
        changed_lock = {
            **artifacts["lock"],
            "unexpected_change": True,
        }

        write_json(
            artifacts["lock_path"],
            changed_lock,
        )

        return "keluhan", 0.9

    artifacts[
        "blind_classifier"
    ].predict.side_effect = mutate_lock_and_predict

    with pytest.raises(
        RuntimeError,
        match="Configuration lock changed during evaluation",
    ):
        execute_synthetic_blind(artifacts)

    assert artifacts["blind_started"].is_file()
    assert not artifacts["blind_result"].exists()

    assert artifacts["blind_loader"].call_count == 1


def test_blind_inference_failure_retains_marker(
    blind_execution_artifacts,
):
    """A failed inference must not allow automatic reruns."""

    artifacts = blind_execution_artifacts

    artifacts[
        "blind_classifier"
    ].predict.side_effect = RuntimeError(
        "Synthetic classifier failure"
    )

    with pytest.raises(
        RuntimeError,
        match="Synthetic classifier failure",
    ):
        execute_synthetic_blind(artifacts)

    assert artifacts["blind_started"].is_file()
    assert not artifacts["blind_result"].exists()

    artifacts[
        "blind_guardrail"
    ].evaluate.assert_not_called()

    with pytest.raises(
        RuntimeError,
        match="Fresh blind evaluation already started",
    ):
        execute_synthetic_blind(artifacts)

    assert artifacts["blind_loader"].call_count == 1

    assert (
        artifacts["blind_classifier"]
        .predict.call_count == 1
    )


def test_blind_rejects_naive_validation_timestamp(
    blind_execution_artifacts,
):
    """Reject timestamps without timezone information."""

    from datetime import datetime

    artifacts = blind_execution_artifacts

    result = final.read_json(
        artifacts["validation_result"]
    )

    timestamp = datetime.fromisoformat(
        result["completed_at"]
    )

    result["completed_at"] = (
        timestamp.replace(
            tzinfo=None
        ).isoformat()
    )

    write_json(
        artifacts["validation_result"],
        result,
    )

    with pytest.raises(
        RuntimeError,
        match="Evaluation timestamp must be timezone-aware",
    ):
        execute_synthetic_blind(artifacts)

    assert not artifacts["blind_started"].exists()
    assert not artifacts["blind_result"].exists()

    artifacts["blind_loader"].assert_not_called()

    artifacts[
        "blind_classifier_factory"
    ].assert_not_called()

    artifacts[
        "blind_guardrail_factory"
    ].assert_not_called()

def test_result_publication_writes_complete_json(
    tmp_path,
):
    path = tmp_path / "result.json"

    payload = {
        "task": "AI-09",
        "status": "completed",
        "metrics": {
            "oos_rejection_rate": 0.95,
        },
    }

    final.publish_result_exclusive(
        path,
        payload,
        existing_error="Result already exists",
    )

    assert path.is_file()

    assert final.read_json(path) == payload

    assert list(tmp_path.iterdir()) == [path]


def test_result_publication_preserves_existing_file(
    tmp_path,
):
    path = tmp_path / "result.json"

    write_json(
        path,
        {"original": True},
    )

    original = path.read_bytes()

    with pytest.raises(
        RuntimeError,
        match="Result already exists",
    ):
        final.publish_result_exclusive(
            path,
            {"modified": True},
            existing_error="Result already exists",
        )

    assert path.read_bytes() == original

    assert list(tmp_path.iterdir()) == [path]


def test_result_publication_rejects_nonfinite_values(
    tmp_path,
):
    path = tmp_path / "result.json"

    payload = {
        "status": "completed",
        "confidence": float("nan"),
    }

    with pytest.raises(ValueError):
        final.publish_result_exclusive(
            path,
            payload,
            existing_error="Result already exists",
        )

    assert not path.exists()

    assert list(tmp_path.iterdir()) == []


def test_result_publication_handles_concurrent_file(
    tmp_path,
    monkeypatch,
):
    path = tmp_path / "result.json"

    def simulate_concurrent_publication(
        source,
        destination,
    ):
        write_json(
            destination,
            {"concurrent_result": True},
        )

        raise FileExistsError(
            "Synthetic concurrent result"
        )

    monkeypatch.setattr(
        final.os,
        "link",
        simulate_concurrent_publication,
    )

    with pytest.raises(
        RuntimeError,
        match="Result already exists",
    ):
        final.publish_result_exclusive(
            path,
            {"new_result": True},
            existing_error="Result already exists",
        )

    assert final.read_json(path) == {
        "concurrent_result": True,
    }

    assert list(tmp_path.iterdir()) == [path]


def test_blind_publication_failure_retains_marker(
    blind_execution_artifacts,
    monkeypatch,
):
    artifacts = blind_execution_artifacts

    def fail_publication(*args, **kwargs):
        raise OSError(
            "Synthetic publication failure"
        )

    monkeypatch.setattr(
        final.os,
        "link",
        fail_publication,
    )

    with pytest.raises(
        RuntimeError,
        match="Unable to publish evaluation result",
    ):
        execute_synthetic_blind(artifacts)

    assert artifacts["blind_started"].is_file()

    assert not artifacts["blind_result"].exists()

    assert not list(
        artifacts["result_dir"].glob(
            ".blind_results.json.*.tmp"
        )
    )

    with pytest.raises(
        RuntimeError,
        match="Fresh blind evaluation already started",
    ):
        execute_synthetic_blind(artifacts)

    assert artifacts["blind_loader"].call_count == 1

def test_validation_publication_failure_retains_marker(
    validation_execution_artifacts,
    monkeypatch,
):
    """A failed validation publication must block reruns."""

    artifacts = validation_execution_artifacts
    validation = artifacts["validation"]

    def fail_publication(*args, **kwargs):
        raise OSError(
            "Synthetic validation publication failure"
        )

    monkeypatch.setattr(
        final.os,
        "link",
        fail_publication,
    )

    with pytest.raises(
        RuntimeError,
        match="Unable to publish evaluation result",
    ):
        validation.run_validation(
            artifacts["manifest"],
            artifacts["lock"],
        )

    assert artifacts["validation_started"].is_file()

    assert not artifacts["validation_result"].exists()

    assert not list(
        artifacts["result_dir"].glob(
            ".validation_results.json.*.tmp"
        )
    )

    assert (
        artifacts["classifier"].predict.call_count
        == 5
    )

    with pytest.raises(
        RuntimeError,
        match="Validation already started",
    ):
        validation.run_validation(
            artifacts["manifest"],
            artifacts["lock"],
        )

    assert len(artifacts["hash_calls"]) == 2

    assert (
        artifacts["classifier"].predict.call_count
        == 5
    )

@pytest.mark.parametrize(
    "metric,value",
    [
        ("false_rejection_rate", 0.5),
        ("oos_rejection_rate", 0.0),
        ("effective_complaint_recall", 0.5),
        ("valid_accepted", 2),
        ("oos_rejected", True),
    ],
)
def test_validation_modified_metrics_are_rejected(
    validation_artifacts,
    metric,
    value,
):
    artifacts = validation_artifacts

    artifacts["result"]["metrics"][metric] = value

    write_json(
        artifacts["result_path"],
        artifacts["result"],
    )

    with pytest.raises(
        RuntimeError,
        match="Validation metrics integrity mismatch",
    ):
        final.verify_validation_completed(
            artifacts["lock"]
        )


def test_validation_modified_per_intent_metrics_are_rejected(
    validation_artifacts,
):
    artifacts = validation_artifacts

    artifacts["result"]["metrics"]["per_intent"][
        "keluhan"
    ]["effective_recall"] = 0.0

    write_json(
        artifacts["result_path"],
        artifacts["result"],
    )

    with pytest.raises(
        RuntimeError,
        match="Validation metrics integrity mismatch",
    ):
        final.verify_validation_completed(
            artifacts["lock"]
        )


@pytest.mark.parametrize(
    "field,value,expected_error",
    [
        (
            "expected_intent",
            "invalid_intent",
            "Invalid validation ground-truth intent",
        ),
        (
            "predicted_intent",
            "invalid_intent",
            "Invalid validation predicted intent",
        ),
        (
            "confidence",
            True,
            "Invalid validation prediction confidence",
        ),
        (
            "confidence",
            float("nan"),
            "Invalid validation prediction confidence",
        ),
        (
            "confidence",
            1.5,
            "Invalid validation prediction confidence",
        ),
        (
            "accepted",
            None,
            "Invalid validation guardrail decision",
        ),
        (
            "accepted",
            1,
            "Invalid validation guardrail decision",
        ),
        (
            "id",
            "",
            "Invalid or duplicate validation sample ID",
        ),
    ],
)
def test_validation_invalid_prediction_records(
    validation_artifacts,
    field,
    value,
    expected_error,
):
    artifacts = validation_artifacts

    artifacts["result"]["valid_predictions"][0][
        field
    ] = value

    write_json(
        artifacts["result_path"],
        artifacts["result"],
    )

    with pytest.raises(
        RuntimeError,
        match=expected_error,
    ):
        final.verify_validation_completed(
            artifacts["lock"]
        )


def test_validation_duplicate_prediction_ids(
    validation_artifacts,
):
    artifacts = validation_artifacts

    predictions = artifacts["result"][
        "valid_predictions"
    ]

    predictions[1]["id"] = predictions[0]["id"]

    write_json(
        artifacts["result_path"],
        artifacts["result"],
    )

    with pytest.raises(
        RuntimeError,
        match="Invalid or duplicate validation sample ID",
    ):
        final.verify_validation_completed(
            artifacts["lock"]
        )


def test_validation_missing_intent_class(
    validation_artifacts,
):
    artifacts = validation_artifacts

    predictions = artifacts["result"][
        "valid_predictions"
    ]

    predictions[1]["expected_intent"] = (
        predictions[0]["expected_intent"]
    )

    write_json(
        artifacts["result_path"],
        artifacts["result"],
    )

    with pytest.raises(
        RuntimeError,
        match="Missing validation intent classes",
    ):
        final.verify_validation_completed(
            artifacts["lock"]
        )


def test_validation_invalid_oos_ground_truth(
    validation_artifacts,
):
    artifacts = validation_artifacts

    artifacts["result"]["oos_predictions"][0][
        "expected_intent"
    ] = "keluhan"

    write_json(
        artifacts["result_path"],
        artifacts["result"],
    )

    with pytest.raises(
        RuntimeError,
        match="Invalid validation ground-truth intent",
    ):
        final.verify_validation_completed(
            artifacts["lock"]
        )

def test_validation_lock_change_during_inference(
    validation_execution_artifacts,
):
    """Reject validation publication when the lock changes."""

    artifacts = validation_execution_artifacts

    original_predict = (
        artifacts["classifier"].predict.side_effect
    )

    def mutate_lock_and_predict(text):
        changed_lock = {
            **artifacts["lock"],
            "unexpected_change": True,
        }

        write_json(
            artifacts["lock_path"],
            changed_lock,
        )

        return original_predict(text)

    artifacts[
        "classifier"
    ].predict.side_effect = mutate_lock_and_predict

    with pytest.raises(
        RuntimeError,
        match="Configuration lock changed during evaluation",
    ):
        artifacts["validation"].run_validation(
            artifacts["manifest"],
            artifacts["lock"],
        )

    assert artifacts["validation_started"].is_file()

    assert not artifacts[
        "validation_result"
    ].exists()

    assert (
        artifacts["classifier"].predict.call_count
        == 5
    )

    assert not list(
        artifacts["result_dir"].glob(
            ".validation_results.json.*.tmp"
        )
    )

@pytest.mark.parametrize(
    "scenario",
    [
        "external_dataset",
        "external_protocol",
        "external_result",
        "external_lock",
    ],
)
def test_blind_synthetic_blocks_external_artifacts(
    blind_execution_artifacts,
    monkeypatch,
    scenario,
):
    """Synthetic execution must remain inside its workspace."""

    artifacts = blind_execution_artifacts

    external_path = (
        final.ROOT_DIR.parent
        / "outside-synthetic-workspace.json"
    )

    if scenario == "external_dataset":
        artifacts["dataset_path"] = external_path

    elif scenario == "external_protocol":
        artifacts["protocol_path"] = external_path

    elif scenario == "external_result":
        monkeypatch.setattr(
            artifacts["blind"],
            "BLIND_RESULT_PATH",
            external_path,
        )

    elif scenario == "external_lock":
        monkeypatch.setattr(
            final,
            "LOCK_PATH",
            external_path,
        )

    with pytest.raises(
        RuntimeError,
        match="Synthetic artifact outside isolated workspace",
    ):
        execute_synthetic_blind(artifacts)

    assert not artifacts["blind_started"].exists()
    assert not artifacts["blind_result"].exists()
    assert not external_path.exists()

    artifacts["blind_loader"].assert_not_called()

    artifacts[
        "blind_classifier_factory"
    ].assert_not_called()

    artifacts[
        "blind_guardrail_factory"
    ].assert_not_called()


def test_blind_synthetic_rejects_actual_repository(
    blind_execution_artifacts,
):
    """Prevent synthetic execution in the real repository."""

    from pathlib import Path

    artifacts = blind_execution_artifacts

    actual_repository = (
        Path(artifacts["blind"].__file__)
        .resolve()
        .parents[2]
    )

    with pytest.raises(
        RuntimeError,
        match="Synthetic workspace overlaps actual evaluation",
    ):
        artifacts["blind"].run_blind_synthetic(
            artifacts["manifest"],
            artifacts["lock"],
            artifacts["dataset_path"],
            artifacts["protocol_path"],
            synthetic_root=actual_repository,
            classifier_factory=artifacts[
                "blind_classifier_factory"
            ],
            guardrail_factory=artifacts[
                "blind_guardrail_factory"
            ],
        )

    assert not artifacts["blind_started"].exists()
    assert not artifacts["blind_result"].exists()

    artifacts["blind_loader"].assert_not_called()

    artifacts[
        "blind_classifier_factory"
    ].assert_not_called()