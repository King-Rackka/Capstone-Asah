
import hashlib
import importlib.util
import json
import sys

from pathlib import Path
from unittest.mock import Mock

import joblib
import numpy as np
import pytest


SCRIPT_PATH = (
    Path(__file__).resolve().parents[1]
    / "scripts"
    / "evaluate_guardrail_final.py"
)

SPEC = importlib.util.spec_from_file_location(
    "evaluate_guardrail_final",
    SCRIPT_PATH,
)

evaluation = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(evaluation)


def write_json(path, data):
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        json.dumps(data, indent=2),
        encoding="utf-8",
    )



def sha256(path):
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


@pytest.fixture
def setup_evaluation(tmp_path, monkeypatch):
    candidate_path = tmp_path / "candidate.json"
    lock_path = tmp_path / "guardrail_lock.json"
    model_path = tmp_path / "model.joblib"

    implementation_path = (
        tmp_path / "implementation.py"
    )

    result_dir = tmp_path / "results"
    started_path = result_dir / "started.json"
    result_path = result_dir / "final_oos_results.json"

    dataset_relative_path = "fixture_oos.csv"

    dataset_path = (
        tmp_path / dataset_relative_path
    )

    model_path.write_bytes(b"temporary model fixture")

    implementation_path.write_text(
        "fixture = True\n",
        encoding="utf-8",
    )

    dataset_path.write_text(
        "id,text\n"
        "1,Belajar astronomi\n"
        "2,Berapa stok planet Mars?\n",
        encoding="utf-8",
    )

    model_hash = sha256(model_path)

    catalog = [
        f"Produk Fixture {index}"
        for index in range(44)
    ]

    catalog_hash = hashlib.sha256(
        "\n".join(catalog).encode("utf-8")
    ).hexdigest()


    environment = {
        "Python": (
            f"{sys.version_info.major}."
            f"{sys.version_info.minor}"
        ),
        "scikit-learn": evaluation.version("scikit-learn"),
        "numpy": evaluation.version("numpy"),
        "pandas": evaluation.version("pandas"),
        "joblib": evaluation.version("joblib"),
    }


    manifest = {
        "task": "AI-09",
        "status": "pending_review",
        "configuration": {
            "candidate_id": "C2-R4B",
            "confidence_threshold": 0.39,
            "evidence_mode": "C2",
        },
        "protocol": {
            "model_retrained": False,
            "validation_tuning": False,
            "evaluation_protocol_agreed": True,
            "configuration_locked": False,
            "final_test_executed": False,
        },
        "model": {
            "sha256": model_hash,
        },
        "implementation_sha256": {
            "implementation.py": sha256(
                implementation_path
            ),
        },
        "evaluation_catalog": {
            "products": catalog,
            "sha256": catalog_hash,
        },
        "environment": environment,
    }

    write_json(candidate_path, manifest)

    monkeypatch.setattr(
        evaluation, "ROOT_DIR", tmp_path
    )

    monkeypatch.setattr(
        evaluation, "CANDIDATE_PATH", candidate_path
    )

    monkeypatch.setattr(
        evaluation, "LOCK_PATH", lock_path
    )

    monkeypatch.setattr(
        evaluation, "MODEL_PATH", model_path
    )

    monkeypatch.setattr(
        evaluation, "EXPECTED_MODEL_SHA256", model_hash
    )

    monkeypatch.setattr(
        evaluation, "RESULT_DIR", result_dir
    )

    monkeypatch.setattr(
        evaluation, "STARTED_PATH", started_path
    )

    monkeypatch.setattr(
        evaluation, "RESULT_PATH", result_path
    )

    monkeypatch.setattr(
        evaluation,
        "DATASET_RELATIVE_PATH",
        dataset_relative_path,
    )

    monkeypatch.setattr(
        evaluation,
        "git_output",
        Mock(return_value="fixture-dataset-blob"),
    )

    monkeypatch.setattr(
        sys,
        "path",
        sys.path.copy(),
    )

    lock = {
        "status": "locked",
        "approved_by": "fixture-reviewer",
        "approved_at": "fixture-timestamp",
        "candidate_sha256": sha256(candidate_path),
        "evaluation_script_sha256": sha256(SCRIPT_PATH),
        "dataset_commit": "fixture-commit",
        "oos_test_git_blob": "fixture-dataset-blob",
    }

    return manifest, lock

def prepare_extended_lock_fixture(lock, monkeypatch):
    """Complete the extended lock using temporary fixtures."""

    manifest = evaluation.read_json(
        evaluation.CANDIDATE_PATH
    )

    dataset_commit = "a" * 40

    manifest["protocol"]["configuration_locked"] = True

    manifest["references"] = {
        "ds05_dataset_commit": dataset_commit,
    }

    write_json(
        evaluation.CANDIDATE_PATH,
        manifest,
    )

    lock["candidate_sha256"] = evaluation.sha256_file(
        evaluation.CANDIDATE_PATH
    )

    scripts_dir = (
        evaluation.ROOT_DIR
        / "ai-service"
        / "scripts"
    )

    scripts_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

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

    evaluator_files[
        "evaluation_script_sha256"
    ].write_bytes(
        SCRIPT_PATH.read_bytes()
    )

    for field in (
        "validation_evaluator_sha256",
        "blind_evaluator_sha256",
    ):
        evaluator_files[field].write_text(
            f"# Synthetic fixture: {field}\n",
            encoding="utf-8",
        )

    for field, path in evaluator_files.items():
        lock[field] = evaluation.sha256_file(path)

    lock["dataset_commit"] = dataset_commit

    lock["oos_test_git_blob"] = "d" * 40

    dataset_path = (
        evaluation.ROOT_DIR
        / evaluation.DATASET_RELATIVE_PATH
    )

    lock["oos_test_sha256"] = evaluation.sha256_file(
        dataset_path
    )

    lock["blind_dataset_sha256"] = "e" * 64

    lock["blind_protocol_sha256"] = "f" * 64

    dataset_blobs = {
        "data-science/datasets/intent_val.csv": (
            "b" * 40
        ),
        "data-science/datasets/oos_val.csv": (
            "c" * 40
        ),
        evaluation.DATASET_RELATIVE_PATH: (
            "d" * 40
        ),
    }

    def fake_git_output(*args):
        command, reference = args

        if command == "rev-parse":
            if reference == f"{dataset_commit}^{{commit}}":
                return dataset_commit

            prefix = f"{dataset_commit}:"

            assert reference.startswith(prefix)

            relative_path = reference[len(prefix):]

            return dataset_blobs[relative_path]

        if command == "hash-object":
            return dataset_blobs[reference]

        raise AssertionError(
            "Unexpected synthetic Git command"
        )

    monkeypatch.setattr(
        evaluation,
        "git_output",
        fake_git_output,
    )

def prepare_completed_validation(lock, monkeypatch):
    """Prepare synthetic validation artifacts for final execution tests."""

    prepare_extended_lock_fixture(lock, monkeypatch)

    lock["validation_git_blobs"] = {
        "data-science/datasets/intent_val.csv": (
            "b" * 40
        ),
        "data-science/datasets/oos_val.csv": (
            "c" * 40
        ),
    }

    write_json(
        evaluation.LOCK_PATH,
        lock,
    )

    lock_hash = evaluation.sha256_file(
        evaluation.LOCK_PATH
    )

    started = {
        "task": "AI-09",
        "stage": "validation",
        "status": "started",
        "started_at": "2026-01-01T00:00:00+00:00",
        "candidate_sha256": lock["candidate_sha256"],
        "configuration_lock_sha256": lock_hash,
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
        "configuration_lock_sha256": lock_hash,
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
                sorted(evaluation.EXPECTED_CLASSES)
            )
        ],
        "oos_predictions": [
            {
                "id": f"synthetic-oos-{index}",
                "expected_intent": "out_of_scope",
                "predicted_intent": "keluhan",
                "confidence": 0.8,
                "accepted": False,
            }
            for index in range(2)
        ],
    }

    result["metrics"] = (
        evaluation.summarize_validation_records(
            result["valid_predictions"],
            result["oos_predictions"],
        )
    )

    started_path = (
        evaluation.RESULT_DIR
        / "validation_started.json"
    )

    result_path = (
        evaluation.RESULT_DIR
        / "validation_results.json"
    )

    write_json(started_path, started)
    write_json(result_path, result)

    return started_path, result_path


def test_preflight_only(
    setup_evaluation,
    monkeypatch,
    capsys,
):
    verify_lock = Mock()
    register_execution = Mock()
    evaluate_final = Mock()

    monkeypatch.setattr(
        evaluation, "verify_lock", verify_lock
    )

    monkeypatch.setattr(
        evaluation,
        "register_execution",
        register_execution,
    )

    monkeypatch.setattr(
        evaluation,
        "evaluate_final_oos",
        evaluate_final,
    )

    monkeypatch.setattr(
        sys, "argv", ["evaluate_guardrail_final.py"]
    )

    evaluation.main()

    output = capsys.readouterr().out

    assert "CANDIDATE PREFLIGHT: PASSED" in output
    assert "PREFLIGHT ONLY: COMPLETED" in output
    assert "Final test accessed: NO" in output

    verify_lock.assert_not_called()
    register_execution.assert_not_called()
    evaluate_final.assert_not_called()

    assert not evaluation.STARTED_PATH.exists()
    assert not evaluation.RESULT_PATH.exists()


def test_missing_configuration_lock(
    setup_evaluation,
    monkeypatch,
):
    evaluate_final = Mock()

    monkeypatch.setattr(
        evaluation,
        "evaluate_final_oos",
        evaluate_final,
    )

    monkeypatch.setattr(
        sys,
        "argv",
        ["evaluate_guardrail_final.py", "--run-final"],
    )

    with pytest.raises(
        RuntimeError,
        match="Configuration lock not found",
    ):
        evaluation.main()

    evaluate_final.assert_not_called()

    assert not evaluation.STARTED_PATH.exists()


def test_model_fingerprint_mismatch(
    setup_evaluation,
):
    evaluation.MODEL_PATH.write_bytes(
        b"modified fixture model"
    )

    with pytest.raises(
        RuntimeError,
        match="Model fingerprint mismatch",
    ):
        evaluation.verify_candidate()


def test_implementation_fingerprint_mismatch(
    setup_evaluation,
):
    path = (
        evaluation.ROOT_DIR / "implementation.py"
    )

    path.write_text(
        "fixture = False\n",
        encoding="utf-8",
    )

    with pytest.raises(
        RuntimeError,
        match="Implementation mismatch",
    ):
        evaluation.verify_candidate()


def test_catalog_fingerprint_mismatch(
    setup_evaluation,
):
    manifest, _ = setup_evaluation

    manifest["evaluation_catalog"]["products"][0] = (
        "Modified Fixture"
    )

    write_json(
        evaluation.CANDIDATE_PATH,
        manifest,
    )

    with pytest.raises(
        RuntimeError,
        match="Catalog fingerprint mismatch",
    ):
        evaluation.verify_candidate()


def test_environment_mismatch(
    setup_evaluation,
):
    manifest, _ = setup_evaluation

    manifest["environment"]["Python"] = "0.0.0"

    write_json(
        evaluation.CANDIDATE_PATH,
        manifest,
    )

    with pytest.raises(
        RuntimeError,
        match="Environment mismatch",
    ):
        evaluation.verify_candidate()


@pytest.mark.parametrize(
    "field, invalid_value, expected_error",
    [
        (
            "status",
            "pending_review",
            "Configuration has not been locked",
        ),
        (
            "approved_by",
            "",
            "Configuration approval is missing",
        ),
        (
            "approved_at",
            "",
            "Approval timestamp is missing",
        ),
        (
            "candidate_sha256",
            "invalid",
            "Candidate manifest fingerprint mismatch",
        ),
        (
            "evaluation_script_sha256",
            "invalid",
            "Evaluation script fingerprint mismatch",
        ),
        (
            "oos_test_git_blob",
            "invalid",
            "Final dataset reference mismatch",
        ),
    ],
)
def test_invalid_configuration_lock(
    setup_evaluation,
    field,
    invalid_value,
    expected_error,
):
    _, lock = setup_evaluation

    lock[field] = invalid_value

    write_json(
        evaluation.LOCK_PATH,
        lock,
    )

    with pytest.raises(
        RuntimeError,
        match=expected_error,
    ):
        evaluation.verify_lock()

    assert not evaluation.STARTED_PATH.exists()
    assert not evaluation.RESULT_PATH.exists()


def test_execution_marker_blocks_rerun(
    setup_evaluation,
):
    _, lock = setup_evaluation

    write_json(
        evaluation.LOCK_PATH,
        lock,
    )

    evaluation.register_execution(lock)

    original_marker = (
        evaluation.STARTED_PATH.read_bytes()
    )

    with pytest.raises(
        RuntimeError,
        match="Final evaluation was already started",
    ):
        evaluation.register_execution(lock)

    assert (
        evaluation.STARTED_PATH.read_bytes()
        == original_marker
    )


def test_existing_results_block_rerun(
    setup_evaluation,
):
    _, lock = setup_evaluation

    write_json(
        evaluation.RESULT_PATH,
        {"status": "completed"},
    )

    original_result = (
        evaluation.RESULT_PATH.read_bytes()
    )

    with pytest.raises(
        RuntimeError,
        match="Final evaluation results already exist",
    ):
        evaluation.register_execution(lock)

    assert (
        evaluation.RESULT_PATH.read_bytes()
        == original_result
    )


def test_dataset_fingerprint_mismatch(
    setup_evaluation,
    monkeypatch,
):
    manifest, lock = setup_evaluation

    monkeypatch.setattr(
        evaluation,
        "git_output",
        Mock(return_value="incorrect-blob"),
    )

    with pytest.raises(
        RuntimeError,
        match="Final dataset content mismatch",
    ):
        evaluation.evaluate_final_oos(
            manifest,
            lock,
        )

    assert not evaluation.RESULT_PATH.exists()


@pytest.mark.parametrize(
    "scenario",
    [
        "success",
        "publication_failure",
        "lock_change",
    ],
)
def test_successful_simulated_final_evaluation(
    setup_evaluation,
    monkeypatch,
    scenario,
):
    _, lock = setup_evaluation

    prepare_completed_validation(lock, monkeypatch)

    from app.services.guardrail_service import GuardrailService

    original_evaluate = GuardrailService.evaluate

    received_texts = []

    def capture_evaluate(self, *args, **kwargs):
        received_texts.append(kwargs["text"])

        return original_evaluate(
            self,
            *args,
            **kwargs,
        )

    monkeypatch.setattr(
        GuardrailService,
        "evaluate",
        capture_evaluate,
    )

    model = Mock()

    model.classes_ = [
        "cek_stok_potongan",
        "cek_omzet",
        "keluhan",
        "tanya_sop",
    ]

    model.predict.return_value = np.array([
        "tanya_sop",
        "cek_stok_potongan",
    ])

    model.predict_proba.return_value = np.array([
        [0.05, 0.05, 0.05, 0.85],
        [0.80, 0.10, 0.05, 0.05],
    ])

    monkeypatch.setattr(
        joblib,
        "load",
        Mock(return_value=model),
    )

    monkeypatch.setattr(
        sys,
        "argv",
        ["evaluate_guardrail_final.py", "--run-final"],
    )

    if scenario == "lock_change":
        def mutate_lock_and_predict(texts):
            changed_lock = {
                **lock,
                "unexpected_change": True,
            }

            write_json(
                evaluation.LOCK_PATH,
                changed_lock,
            )

            return model.predict.return_value

        model.predict.side_effect = (
            mutate_lock_and_predict
        )

        with pytest.raises(
            RuntimeError,
            match="Configuration lock changed during evaluation",
        ):
            evaluation.main()

        assert evaluation.STARTED_PATH.is_file()

        assert not evaluation.RESULT_PATH.exists()

        assert model.predict.call_count == 1
        assert model.fit.call_count == 0

        assert not list(
            evaluation.RESULT_DIR.glob(
                ".final_oos_results.json.*.tmp"
            )
        )

        return

    if scenario == "publication_failure":
        def fail_publication(*args, **kwargs):
            raise OSError(
                "Synthetic final publication failure"
            )

        monkeypatch.setattr(
            evaluation.os,
            "link",
            fail_publication,
        )

        with pytest.raises(
            RuntimeError,
            match="Unable to publish evaluation result",
        ):
            evaluation.main()

        assert evaluation.STARTED_PATH.is_file()
        assert not evaluation.RESULT_PATH.exists()

        assert not list(
            evaluation.RESULT_DIR.glob(
                ".final_oos_results.json.*.tmp"
            )
        )

        assert model.predict.call_count == 1
        assert model.fit.call_count == 0

        with pytest.raises(
            RuntimeError,
            match="Final evaluation was already started",
        ):
            evaluation.main()

        assert model.predict.call_count == 1

        return

    evaluation.main()

    assert evaluation.STARTED_PATH.is_file()
    assert evaluation.RESULT_PATH.is_file()

    result = evaluation.read_json(
        evaluation.RESULT_PATH
    )

    assert result["total"] == 2
    assert result["rejected"] == 1
    assert result["accepted"] == 1
    assert result["unavailable"] == 0
    assert result["oos_rejection_rate"] == 0.5
    assert result["confidence_threshold"] == 0.39
    assert result["configuration"] == "C2-R4B"

    assert received_texts == [
        "Belajar astronomi",
        "Berapa stok planet Mars?",
    ]

    model.predict.assert_called_once_with([
        "belajar astronomi",
        "berapa stok planet mars?",
    ])

    model.predict_proba.assert_called_once_with([
        "belajar astronomi",
        "berapa stok planet mars?",
    ])

    assert model.fit.call_count == 0

    with pytest.raises(
        RuntimeError,
        match="Final evaluation results already exist",
    ):
        evaluation.main()

    assert model.predict.call_count == 1



@pytest.mark.parametrize(
    "extension",
    [
        ".py",
        ".csv",
        ".json",
    ],
)
def test_text_fingerprint_is_line_ending_independent(
    tmp_path, extension
):
    lf_path = tmp_path / f"unix{extension}"
    crlf_path = tmp_path / f"windows{extension}"

    lf_content = b"first line\nsecond line\n"

    crlf_content = (
        b"first line\r\nsecond line\r\n"
    )

    lf_path.write_bytes(lf_content)
    crlf_path.write_bytes(crlf_content)

    expected_hash = hashlib.sha256(
        lf_content
    ).hexdigest()

    assert (
        evaluation.sha256_file(lf_path)
        == expected_hash
    )

    assert (
        evaluation.sha256_file(crlf_path)
        == expected_hash
    )


@pytest.mark.parametrize(
    "extension",
    [
        ".py",
        ".csv",
        ".json",
    ],
)
def test_text_fingerprint_detects_content_change(
    tmp_path, extension
):
    first_path = tmp_path / f"first{extension}"
    second_path = tmp_path / f"second{extension}"

    first_path.write_bytes(
        b"original content\n"
    )

    second_path.write_bytes(
        b"modified content\r\n"
    )

    assert (
        evaluation.sha256_file(first_path)
        != evaluation.sha256_file(second_path)
    )


def test_binary_model_fingerprint_is_not_normalized(
    tmp_path,
):
    first_path = tmp_path / "first.joblib"
    second_path = tmp_path / "second.joblib"

    first_content = b"binary\ncontent"

    second_content = b"binary\r\ncontent"

    first_path.write_bytes(
        first_content
    )

    second_path.write_bytes(
        second_content
    )

    assert evaluation.sha256_file(
        first_path
    ) == hashlib.sha256(
        first_content
    ).hexdigest()

    assert evaluation.sha256_file(
        second_path
    ) == hashlib.sha256(
        second_content
    ).hexdigest()

    assert (
        evaluation.sha256_file(first_path)
        != evaluation.sha256_file(second_path)
    )


def test_candidate_accepts_equivalent_crlf_source(
    setup_evaluation,
):
    manifest, _ = setup_evaluation

    implementation_path = (
        evaluation.ROOT_DIR
        / "implementation.py"
    )

    implementation_path.write_bytes(
        b"fixture = True\r\n"
    )

    result = evaluation.verify_candidate()

    assert (
        result["implementation_sha256"]
        == manifest["implementation_sha256"]
    )


def test_python_minor_version_accepted(
    setup_evaluation,
):
    manifest, _ = setup_evaluation

    expected_version = (
        f"{sys.version_info.major}."
        f"{sys.version_info.minor}"
    )

    assert (
        manifest["environment"]["Python"]
        == expected_version
    )

    result = evaluation.verify_candidate()

    assert (
        result["environment"]["Python"]
        == expected_version
    )


def test_python_different_minor_version_rejected(
    setup_evaluation,
):
    manifest, _ = setup_evaluation

    manifest["environment"]["Python"] = (
        f"{sys.version_info.major}."
        f"{sys.version_info.minor + 1}"
    )

    write_json(
        evaluation.CANDIDATE_PATH,
        manifest,
    )

    with pytest.raises(
        RuntimeError,
        match="Environment mismatch: Python",
    ):
        evaluation.verify_candidate()


@pytest.mark.parametrize(
    "library",
    [
        "scikit-learn",
        "numpy",
        "pandas",
        "joblib",
    ],
)
def test_dependency_version_mismatch_rejected(
    setup_evaluation, library
):
    manifest, _ = setup_evaluation

    manifest["environment"][library] = (
        "0.0.0-invalid"
    )

    write_json(
        evaluation.CANDIDATE_PATH,
        manifest,
    )

    with pytest.raises(
        RuntimeError,
        match=f"Environment mismatch: {library}",
    ):
        evaluation.verify_candidate()


def test_configuration_lock_accepts_equivalent_newlines(
    setup_evaluation,
):
    _, lock = setup_evaluation

    write_json(
        evaluation.LOCK_PATH,
        lock,
    )

    candidate_data = (
        evaluation.CANDIDATE_PATH.read_bytes()
    )

    normalized_data = candidate_data.replace(
        b"\r\n",
        b"\n",
    )

    evaluation.CANDIDATE_PATH.write_bytes(
        normalized_data.replace(
            b"\n",
            b"\r\n",
        )
    )

    result = evaluation.verify_lock()

    assert (
        result["candidate_sha256"]
        == lock["candidate_sha256"]
    )

    assert not evaluation.STARTED_PATH.exists()

    assert not evaluation.RESULT_PATH.exists()



def test_candidate_id_mismatch(
    setup_evaluation,
):
    manifest, _ = setup_evaluation

    manifest["configuration"][
        "candidate_id"
    ] = "C2"

    write_json(
        evaluation.CANDIDATE_PATH,
        manifest,
    )

    with pytest.raises(
        RuntimeError,
        match="Candidate ID mismatch",
    ):
        evaluation.verify_candidate()

    assert not evaluation.STARTED_PATH.exists()

    assert not evaluation.RESULT_PATH.exists()


def test_pending_protocol_blocks_final_execution(
    setup_evaluation,
    monkeypatch,
):
    manifest, lock = setup_evaluation

    manifest["protocol"][
        "evaluation_protocol_agreed"
    ] = False

    write_json(
        evaluation.CANDIDATE_PATH,
        manifest,
    )

    lock["candidate_sha256"] = sha256(
        evaluation.CANDIDATE_PATH
    )

    write_json(
        evaluation.LOCK_PATH,
        lock,
    )

    evaluate_final = Mock()

    monkeypatch.setattr(
        evaluation,
        "evaluate_final_oos",
        evaluate_final,
    )

    monkeypatch.setattr(
        sys,
        "argv",
        ["evaluate_guardrail_final.py", "--run-final"],
    )

    with pytest.raises(
        RuntimeError,
        match="Evaluation protocol agreement is missing",
    ):
        evaluation.main()

    evaluate_final.assert_not_called()

    assert not evaluation.STARTED_PATH.exists()
    assert not evaluation.RESULT_PATH.exists()

@pytest.mark.parametrize(
    "scenario,expected_error",
    [
        (
            "missing_validation_marker",
            "Validation execution marker missing",
        ),
        (
            "validation_lock_mismatch",
            "Validation result lock mismatch",
        ),
    ],
)
def test_final_execution_blocks_invalid_validation(
    setup_evaluation,
    monkeypatch,
    scenario,
    expected_error,
):
    _, lock = setup_evaluation

    started_path, result_path = (
        prepare_completed_validation(lock, monkeypatch)
    )

    if scenario == "missing_validation_marker":
        started_path.unlink()

    elif scenario == "validation_lock_mismatch":
        result = evaluation.read_json(
            result_path
        )

        result["configuration_lock_sha256"] = (
            "incorrect-lock-hash"
        )

        write_json(result_path, result)

    evaluate_final = Mock()
    register_execution = Mock()

    monkeypatch.setattr(
        evaluation,
        "evaluate_final_oos",
        evaluate_final,
    )

    monkeypatch.setattr(
        evaluation,
        "register_execution",
        register_execution,
    )

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "evaluate_guardrail_final.py",
            "--run-final",
        ],
    )

    with pytest.raises(
        RuntimeError,
        match=expected_error,
    ):
        evaluation.main()

    register_execution.assert_not_called()
    evaluate_final.assert_not_called()

    assert not evaluation.STARTED_PATH.exists()
    assert not evaluation.RESULT_PATH.exists()

@pytest.mark.parametrize(
    "scenario,expected_error",
    [
        (
            "missing_blind_commitment",
            "Missing or invalid lock fingerprint: blind_dataset_sha256",
        ),
        (
            "modified_validation_evaluator",
            "Locked evaluator fingerprint mismatch: validation_evaluator_sha256",
        ),
    ],
)
def test_final_execution_blocks_invalid_extended_lock(
    setup_evaluation,
    monkeypatch,
    scenario,
    expected_error,
):
    _, lock = setup_evaluation

    prepare_completed_validation(
        lock,
        monkeypatch,
    )

    if scenario == "missing_blind_commitment":
        lock.pop("blind_dataset_sha256")

        write_json(
            evaluation.LOCK_PATH,
            lock,
        )

    elif scenario == "modified_validation_evaluator":
        path = (
            evaluation.ROOT_DIR
            / "ai-service/scripts/"
            / "evaluate_guardrail_validation.py"
        )

        path.write_text(
            "# Modified synthetic evaluator\n",
            encoding="utf-8",
        )

    verify_validation = Mock()
    register_execution = Mock()
    evaluate_final = Mock()

    monkeypatch.setattr(
        evaluation,
        "verify_validation_completed",
        verify_validation,
    )

    monkeypatch.setattr(
        evaluation,
        "register_execution",
        register_execution,
    )

    monkeypatch.setattr(
        evaluation,
        "evaluate_final_oos",
        evaluate_final,
    )

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "evaluate_guardrail_final.py",
            "--run-final",
        ],
    )

    with pytest.raises(
        RuntimeError,
        match=expected_error,
    ):
        evaluation.main()

    verify_validation.assert_not_called()
    register_execution.assert_not_called()
    evaluate_final.assert_not_called()

    assert not evaluation.STARTED_PATH.exists()
    assert not evaluation.RESULT_PATH.exists()


def test_dataset_sha256_mismatch_blocks_inference(
    setup_evaluation,
    monkeypatch,
):
    import pandas as pd

    manifest, lock = setup_evaluation

    lock["oos_test_sha256"] = "0" * 64

    read_csv = Mock()
    load_model = Mock()

    monkeypatch.setattr(
        pd,
        "read_csv",
        read_csv,
    )

    monkeypatch.setattr(
        joblib,
        "load",
        load_model,
    )

    with pytest.raises(
        RuntimeError,
        match="Final dataset SHA-256 mismatch",
    ):
        evaluation.evaluate_final_oos(
            manifest,
            lock,
        )

    read_csv.assert_not_called()
    load_model.assert_not_called()

    assert not evaluation.RESULT_PATH.exists()