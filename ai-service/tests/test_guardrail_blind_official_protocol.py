"""Official protocol tests using synthetic records only."""

from collections import Counter
from types import SimpleNamespace

import pytest

from scripts import evaluate_guardrail_blind as blind


def make_rows():

    labels = (
        ["cek_stok_potongan"] * 8
        + ["cek_omzet"] * 8
        + ["tanya_sop"] * 7
        + ["keluhan"] * 7
    )

    valid = [
        {
            "id": f"BLD_V{index:02d}",
            "text": f"SYNTHETIC_VALID_{index:02d}",
            "intent": label,
        }
        for index, label in enumerate(labels, start=1)
    ]

    oos = [
        {
            "id": f"BLD_O{index:02d}",
            "text": f"SYNTHETIC_OOS_{index:02d}",
            "intent": "out_of_scope",
        }
        for index in range(1, 31)
    ]

    return valid, oos


def make_result(
    *,
    valid_rejected=(),
    oos_accepted=(),
    misclassified=(),
):

    valid_rows, oos_rows = make_rows()

    valid_predictions = [
        {
            "id": row["id"],
            "expected_intent": row["intent"],
            "predicted_intent": (
                "cek_omzet"
                if row["id"] in misclassified
                else row["intent"]
            ),
            "confidence": 0.95,
            "accepted": row["id"] not in valid_rejected,
        }
        for row in valid_rows
    ]

    oos_predictions = [
        {
            "id": row["id"],
            "expected_intent": "out_of_scope",
            "predicted_intent": "tanya_sop",
            "confidence": 0.70,
            "accepted": row["id"] in oos_accepted,
        }
        for row in oos_rows
    ]

    metrics = blind.validation.summarize(
        valid_predictions,
        oos_predictions,
    )

    return {
        "metrics": metrics,
        "valid_predictions": valid_predictions,
        "oos_predictions": oos_predictions,
    }


def test_official_exact_composition():

    valid, oos = make_rows()

    blind.validate_official_blind_rows(valid, oos)

    assert Counter(
        row["intent"] for row in valid
    ) == blind.OFFICIAL_VALID_COUNTS


def test_official_wrong_valid_count():

    valid, oos = make_rows()

    with pytest.raises(
        RuntimeError,
        match="exactly 30 valid",
    ):
        blind.validate_official_blind_rows(
            valid[:-1],
            oos,
        )


def test_official_wrong_oos_count():

    valid, oos = make_rows()

    with pytest.raises(
        RuntimeError,
        match="exactly 30 OOS",
    ):
        blind.validate_official_blind_rows(
            valid,
            oos[:-1],
        )


def test_official_wrong_valid_id():

    valid, oos = make_rows()

    valid[0]["id"] = "OTHER_VALID"

    with pytest.raises(
        RuntimeError,
        match="valid ID mismatch",
    ):
        blind.validate_official_blind_rows(valid, oos)


def test_official_wrong_oos_id():

    valid, oos = make_rows()

    oos[0]["id"] = "OTHER_OOS"

    with pytest.raises(
        RuntimeError,
        match="OOS ID mismatch",
    ):
        blind.validate_official_blind_rows(valid, oos)


def test_official_wrong_intent_distribution():

    valid, oos = make_rows()

    valid[0]["intent"] = "cek_omzet"

    with pytest.raises(
        RuntimeError,
        match="distribution mismatch",
    ):
        blind.validate_official_blind_rows(valid, oos)


def test_acceptance_boundary_pass():

    result = make_result(
        valid_rejected={"BLD_V01"},
        oos_accepted={
            "BLD_O11",
            "BLD_O12",
            "BLD_O13",
        },
    )

    acceptance = blind.build_official_acceptance(result)

    assert acceptance["oos_rejection"]["rejected"] == 27
    assert acceptance["false_rejection"]["rejected"] == 1
    assert acceptance["prd_ai09"]["rejected"] == 10
    assert acceptance["all_acceptance_criteria_met"] is True


def test_oos_rejection_below_threshold():

    result = make_result(
        oos_accepted={
            "BLD_O11",
            "BLD_O12",
            "BLD_O13",
            "BLD_O14",
        },
    )

    acceptance = blind.build_official_acceptance(result)

    assert acceptance["oos_rejection"]["rejected"] == 26
    assert acceptance["oos_rejection"]["passed"] is False
    assert acceptance["prd_ai09"]["passed"] is True
    assert acceptance["all_acceptance_criteria_met"] is False


def test_false_rejection_above_threshold():

    result = make_result(
        valid_rejected={
            "BLD_V01",
            "BLD_V02",
        },
    )

    acceptance = blind.build_official_acceptance(result)

    assert acceptance["false_rejection"]["rejected"] == 2
    assert acceptance["false_rejection"]["passed"] is False
    assert acceptance["all_acceptance_criteria_met"] is False


def test_prd_subset_failure_despite_oos_pass():

    result = make_result(
        oos_accepted={"BLD_O01"},
    )

    acceptance = blind.build_official_acceptance(result)

    assert acceptance["oos_rejection"]["passed"] is True
    assert acceptance["prd_ai09"]["rejected"] == 9
    assert acceptance["prd_ai09"]["passed"] is False
    assert acceptance["prd_ai09"]["not_rejected_ids"] == [
        "BLD_O01"
    ]
    assert acceptance["all_acceptance_criteria_met"] is False


def test_misclassification_is_not_false_rejection():

    result = make_result(
        misclassified={"BLD_V01"},
    )

    acceptance = blind.build_official_acceptance(result)

    assert acceptance["false_rejection"]["rejected"] == 0

    stock = acceptance["per_intent"]["cek_stok_potongan"]

    assert stock["total"] == 8
    assert stock["correct_and_accepted"] == 7
    assert stock["effective_recall"] == pytest.approx(7 / 8)


def test_complaint_recall_is_reporting_only():

    result = make_result(
        misclassified={"BLD_V30"},
    )

    acceptance = blind.build_official_acceptance(result)

    assert acceptance[
        "effective_complaint_recall"
    ] == pytest.approx(6 / 7)

    assert acceptance["per_intent_pass_threshold"] is None
    assert acceptance["all_acceptance_criteria_met"] is True


def test_duplicate_prediction_ids_are_rejected():

    result = make_result()

    result["oos_predictions"][0]["id"] = "BLD_O02"

    with pytest.raises(
        RuntimeError,
        match="OOS prediction ID mismatch",
    ):
        blind.build_official_acceptance(result)


def test_official_wrapper_single_evaluation(monkeypatch):

    valid, oos = make_rows()

    labels = {
        row["text"]: row["intent"]
        for row in valid
    }

    predictions = Counter()
    decisions = Counter()

    class FakeClassifier:

        def predict(self, text):

            predictions[text] += 1

            return labels.get(text, "tanya_sop"), 0.95

    class FakeGuardrail:

        def evaluate(self, **kwargs):

            text = kwargs["text"]

            decisions[text] += 1

            return SimpleNamespace(
                accepted=text in labels,
                reason="synthetic",
            )

    original_summarize = blind.validation.summarize
    summary_calls = []

    def counted_summarize(*args, **kwargs):

        summary_calls.append(True)

        return original_summarize(*args, **kwargs)

    monkeypatch.setattr(
        blind.validation,
        "summarize",
        counted_summarize,
    )

    result = blind.evaluate_official_blind_rows(
        valid,
        oos,
        FakeClassifier(),
        FakeGuardrail(),
        [],
    )

    assert sum(predictions.values()) == 60
    assert sum(decisions.values()) == 60

    assert len(predictions) == 60
    assert len(decisions) == 60

    assert all(
        count == 1 for count in predictions.values()
    )

    assert all(
        count == 1 for count in decisions.values()
    )

    assert len(summary_calls) == 1

    assert result[
        "official_acceptance"
    ]["all_acceptance_criteria_met"] is True

    assert all(
        "text" not in row
        for row in (
            result["valid_predictions"]
            + result["oos_predictions"]
        )
    )


def test_real_entry_point_remains_disabled():

    with pytest.raises(
        SystemExit,
        match="execution is disabled",
    ):
        blind.main()


def test_official_commitment_matches():

    blind.verify_official_commitments(
        dict(blind.OFFICIAL_COMMITMENTS)
    )


@pytest.mark.parametrize(
    "field",
    [
        "oos_test_sha256",
        "blind_dataset_sha256",
        "blind_protocol_sha256",
    ],
)
def test_official_commitment_mismatch(field):

    lock = dict(blind.OFFICIAL_COMMITMENTS)
    lock[field] = "0" * 64

    with pytest.raises(
        RuntimeError,
        match="Official commitment mismatch",
    ):
        blind.verify_official_commitments(lock)


def test_official_requires_explicit_cli(monkeypatch):

    def forbidden(*args, **kwargs):
        pytest.fail("Official execution must not start")

    monkeypatch.setattr(
        blind,
        "run_blind_official",
        forbidden,
    )

    with pytest.raises(
        SystemExit,
        match="execution is disabled",
    ):
        blind.main()

    with pytest.raises(
        SystemExit,
        match="execution is disabled",
    ):
        blind.main([
            "--dataset",
            "synthetic.json",
        ])


def test_official_missing_lock_blocks_execution(
    monkeypatch,
):

    monkeypatch.setattr(
        blind.final,
        "verify_candidate",
        lambda: {},
    )

    def missing_lock():
        raise RuntimeError(
            "Configuration lock not found"
        )

    monkeypatch.setattr(
        blind.final,
        "verify_lock",
        missing_lock,
    )

    def forbidden(*args, **kwargs):
        pytest.fail("Official execution must not start")

    monkeypatch.setattr(
        blind,
        "load_committed_blind_rows",
        forbidden,
    )

    monkeypatch.setattr(
        blind,
        "load_official_dependencies",
        forbidden,
    )

    with pytest.raises(
        RuntimeError,
        match="Configuration lock not found",
    ):
        blind.run_blind_official(
            "synthetic.json"
        )


@pytest.fixture
def official_workspace(tmp_path, monkeypatch):

    import hashlib
    import json

    repo = tmp_path / "repo"
    results = tmp_path / "results"
    external = tmp_path / "external"

    repo.mkdir()
    external.mkdir()

    protocol = (
        repo
        / "docs/testing/AI-09/blind_protocol.md"
    )

    protocol.parent.mkdir(parents=True)

    protocol.write_bytes(
        b"Synthetic protocol fixture"
    )

    lock_path = repo / "synthetic_lock.json"

    valid, oos = make_rows()

    dataset = external / "synthetic.json"

    dataset.write_text(
        json.dumps({
            "valid": valid,
            "oos": oos,
        }),
        encoding="utf-8",
    )

    def sha(path):
        return hashlib.sha256(
            path.read_bytes()
        ).hexdigest()

    commitments = {
        "oos_test_sha256": "a" * 64,
        "blind_dataset_sha256": sha(dataset),
        "blind_protocol_sha256": sha(protocol),
    }

    lock = {
        **commitments,
        "candidate_sha256": "b" * 64,
    }

    lock_path.write_text(
        json.dumps(lock),
        encoding="utf-8",
    )

    manifest = {
        "protocol": {
            "evaluation_protocol_agreed": True,
            "configuration_locked": True,
        },
        "evaluation_catalog": {
            "products": [],
        },
    }

    monkeypatch.setattr(
        blind,
        "OFFICIAL_COMMITMENTS",
        commitments,
    )

    monkeypatch.setattr(
        blind.final,
        "ROOT_DIR",
        repo,
    )

    monkeypatch.setattr(
        blind.final,
        "LOCK_PATH",
        lock_path,
    )

    monkeypatch.setattr(
        blind.final,
        "RESULT_DIR",
        results,
    )

    monkeypatch.setattr(
        blind,
        "BLIND_STARTED_PATH",
        results / "blind_started.json",
    )

    monkeypatch.setattr(
        blind,
        "BLIND_RESULT_PATH",
        results / "blind_results.json",
    )

    monkeypatch.setattr(
        blind.final,
        "verify_candidate",
        lambda: manifest,
    )

    monkeypatch.setattr(
        blind.final,
        "verify_lock",
        lambda: lock,
    )

    monkeypatch.setattr(
        blind.final,
        "verify_extended_lock",
        lambda manifest, lock: None,
    )

    monkeypatch.setattr(
        blind.final,
        "verify_validation_completed",
        lambda lock: {},
    )

    monkeypatch.setattr(
        blind.final,
        "verify_historical_oos_completed",
        lambda lock: {},
    )

    monkeypatch.setattr(
        blind,
        "verify_stage_order",
        lambda *args: None,
    )

    labels = {
        row["text"]: row["intent"]
        for row in valid
    }

    calls = Counter()

    class FakeClassifier:

        def predict(self, text):

            calls[text] += 1

            return labels.get(
                text,
                "tanya_sop",
            ), 0.95

    class FakeGuardrail:

        def evaluate(self, **kwargs):

            return SimpleNamespace(
                accepted=kwargs["text"] in labels,
                reason="synthetic",
            )

    monkeypatch.setattr(
        blind,
        "load_official_dependencies",
        lambda: (
            FakeClassifier(),
            FakeGuardrail(),
        ),
    )

    return SimpleNamespace(
        dataset=dataset,
        lock=lock,
        lock_path=lock_path,
        manifest=manifest,
        results=results,
        calls=calls,
        protocol=protocol,
    )


def test_official_wrapper_success(
    official_workspace,
):

    import json

    workspace = official_workspace

    result = blind.run_blind_official(
        workspace.dataset
    )

    assert result["status"] == "completed"
    assert result["execution_mode"] == "official_locked"

    assert result[
        "official_acceptance"
    ]["all_acceptance_criteria_met"] is True

    assert len(workspace.calls) == 60

    assert all(
        count == 1
        for count in workspace.calls.values()
    )

    marker = json.loads(
        blind.BLIND_STARTED_PATH.read_text(
            encoding="utf-8"
        )
    )

    assert marker[
        "execution_mode"
    ] == "official_locked"

    saved = json.loads(
        blind.BLIND_RESULT_PATH.read_text(
            encoding="utf-8"
        )
    )

    assert saved == result

    assert "SYNTHETIC_VALID_" not in json.dumps(saved)

    assert "SYNTHETIC_OOS_" not in json.dumps(saved)

    with pytest.raises(
        RuntimeError,
        match="already",
    ):
        blind.run_blind_official(
            workspace.dataset
        )

    assert sum(workspace.calls.values()) == 60


def test_official_prerequisite_failure(
    official_workspace,
    monkeypatch,
):

    def missing_history(lock):
        raise RuntimeError(
            "Historical OOS incomplete"
        )

    monkeypatch.setattr(
        blind.final,
        "verify_historical_oos_completed",
        missing_history,
    )

    with pytest.raises(
        RuntimeError,
        match="Historical OOS incomplete",
    ):
        blind.run_blind_official(
            official_workspace.dataset
        )

    assert not blind.BLIND_STARTED_PATH.exists()
    assert not official_workspace.calls


def test_official_protocol_mismatch(
    official_workspace,
):

    official_workspace.protocol.write_bytes(
        b"Modified synthetic protocol"
    )

    with pytest.raises(
        RuntimeError,
        match="protocol SHA-256 mismatch",
    ):
        blind.run_blind_official(
            official_workspace.dataset
        )

    assert not blind.BLIND_STARTED_PATH.exists()
    assert not official_workspace.calls


def test_official_dataset_mismatch_retains_marker(
    official_workspace,
):

    official_workspace.dataset.write_bytes(
        b"Modified synthetic dataset"
    )

    with pytest.raises(
        RuntimeError,
        match="dataset SHA-256 mismatch",
    ):
        blind.run_blind_official(
            official_workspace.dataset
        )

    assert blind.BLIND_STARTED_PATH.exists()
    assert not blind.BLIND_RESULT_PATH.exists()
    assert not official_workspace.calls


def test_official_blocks_unlocked_manifest(
    official_workspace,
):

    official_workspace.manifest[
        "protocol"
    ]["configuration_locked"] = False

    with pytest.raises(
        RuntimeError,
        match="Candidate configuration not locked",
    ):
        blind.run_blind_official(
            official_workspace.dataset
        )

    assert not blind.BLIND_STARTED_PATH.exists()
    assert not official_workspace.calls


def test_official_inference_failure_retains_marker(
    official_workspace,
    monkeypatch,
):

    def failed_dependency():
        raise RuntimeError(
            "Synthetic model load failure"
        )

    monkeypatch.setattr(
        blind,
        "load_official_dependencies",
        failed_dependency,
    )

    with pytest.raises(
        RuntimeError,
        match="Synthetic model load failure",
    ):
        blind.run_blind_official(
            official_workspace.dataset
        )

    assert blind.BLIND_STARTED_PATH.exists()
    assert not blind.BLIND_RESULT_PATH.exists()
    assert not official_workspace.calls


def test_official_lock_change_blocks_publication(
    official_workspace,
    monkeypatch,
):

    original = blind.evaluate_official_blind_rows

    def changed_lock(*args, **kwargs):

        result = original(*args, **kwargs)

        official_workspace.lock_path.write_bytes(
            b"Modified synthetic lock"
        )

        return result

    monkeypatch.setattr(
        blind,
        "evaluate_official_blind_rows",
        changed_lock,
    )

    with pytest.raises(
        RuntimeError,
        match="lock changed during",
    ):
        blind.run_blind_official(
            official_workspace.dataset
        )

    assert blind.BLIND_STARTED_PATH.exists()
    assert not blind.BLIND_RESULT_PATH.exists()
