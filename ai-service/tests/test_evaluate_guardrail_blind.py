"""Synthetic tests for the fresh blind evaluation core."""

import hashlib
import json
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from scripts import evaluate_guardrail_blind as blind


@pytest.fixture
def valid_rows():
    return [
        {
            "id": "synthetic-valid-01",
            "text": "synthetic stock message",
            "intent": "cek_stok_potongan",
        },
        {
            "id": "synthetic-valid-02",
            "text": "synthetic sales message",
            "intent": "cek_omzet",
        },
        {
            "id": "synthetic-valid-03",
            "text": "synthetic sop message",
            "intent": "tanya_sop",
        },
        {
            "id": "synthetic-valid-04",
            "text": "synthetic complaint message",
            "intent": "keluhan",
        },
    ]


@pytest.fixture
def oos_rows():
    return [
        {
            "id": "synthetic-oos-01",
            "text": "synthetic unrelated message one",
            "intent": "out_of_scope",
        },
        {
            "id": "synthetic-oos-02",
            "text": "synthetic unrelated message two",
            "intent": "out_of_scope",
        },
    ]


@pytest.fixture
def classifier(valid_rows):
    service = Mock()

    expected = {
        row["text"]: row["intent"]
        for row in valid_rows
    }

    def predict(text):
        return expected.get(text, "keluhan"), 0.812345

    service.predict.side_effect = predict

    return service


@pytest.fixture
def guardrail():
    service = Mock()

    def evaluate(**kwargs):
        return SimpleNamespace(
            accepted=(
                "unrelated" not in kwargs["text"]
            ),
            reason="synthetic_decision",
        )

    service.evaluate.side_effect = evaluate

    return service


def test_valid_blind_structure(valid_rows, oos_rows):
    blind.validate_blind_rows(valid_rows, oos_rows)


def test_missing_valid_samples(oos_rows):
    with pytest.raises(RuntimeError, match="Both valid"):
        blind.validate_blind_rows([], oos_rows)


def test_missing_oos_samples(valid_rows):
    with pytest.raises(RuntimeError, match="Both valid"):
        blind.validate_blind_rows(valid_rows, [])


def test_missing_business_class(valid_rows, oos_rows):
    with pytest.raises(
        RuntimeError,
        match="Missing valid intent classes",
    ):
        blind.validate_blind_rows(
            valid_rows[:-1],
            oos_rows,
        )


def test_duplicate_id_across_groups(valid_rows, oos_rows):
    oos_rows[0]["id"] = valid_rows[0]["id"]

    with pytest.raises(
        RuntimeError,
        match="Duplicate blind sample ID",
    ):
        blind.validate_blind_rows(
            valid_rows,
            oos_rows,
        )


def test_duplicate_text_across_groups(valid_rows, oos_rows):
    oos_rows[0]["text"] = (
        "  " + valid_rows[0]["text"].upper() + "  "
    )

    with pytest.raises(
        RuntimeError,
        match="Duplicate blind sample text",
    ):
        blind.validate_blind_rows(
            valid_rows,
            oos_rows,
        )


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        None,
        123,
        "a" * 2001,
    ],
)
def test_invalid_text(valid_rows, oos_rows, text):
    valid_rows[0]["text"] = text

    with pytest.raises(
        RuntimeError,
        match="Invalid blind sample text",
    ):
        blind.validate_blind_rows(
            valid_rows,
            oos_rows,
        )


def test_invalid_valid_label(valid_rows, oos_rows):
    valid_rows[0]["intent"] = "unknown"

    with pytest.raises(
        RuntimeError,
        match="Unsupported valid",
    ):
        blind.validate_blind_rows(
            valid_rows,
            oos_rows,
        )


def test_invalid_oos_label(valid_rows, oos_rows):
    oos_rows[0]["intent"] = "keluhan"

    with pytest.raises(
        RuntimeError,
        match="Invalid OOS",
    ):
        blind.validate_blind_rows(
            valid_rows,
            oos_rows,
        )


def test_perfect_synthetic_evaluation(
    valid_rows,
    oos_rows,
    classifier,
    guardrail,
):
    result = blind.evaluate_blind_rows(
        valid_rows,
        oos_rows,
        classifier,
        guardrail,
        ["Synthetic Product"],
    )

    metrics = result["metrics"]

    assert metrics["valid_total"] == 4
    assert metrics["valid_accepted"] == 4
    assert metrics["false_rejection_rate"] == 0.0

    assert metrics["oos_total"] == 2
    assert metrics["oos_rejected"] == 2
    assert metrics["oos_rejection_rate"] == 1.0

    assert metrics["effective_complaint_recall"] == 1.0

    assert classifier.predict.call_count == 6
    assert guardrail.evaluate.call_count == 6


def test_false_rejection_metrics(
    valid_rows,
    oos_rows,
    classifier,
    guardrail,
):
    guardrail.evaluate.side_effect = None

    guardrail.evaluate.return_value = SimpleNamespace(
        accepted=False,
        reason="synthetic_rejection",
    )

    result = blind.evaluate_blind_rows(
        valid_rows,
        oos_rows,
        classifier,
        guardrail,
        [],
    )

    metrics = result["metrics"]

    assert metrics["false_rejection_rate"] == 1.0
    assert metrics["oos_rejection_rate"] == 1.0
    assert metrics["effective_complaint_recall"] == 0.0


def test_misclassification_affects_effective_recall(
    valid_rows,
    oos_rows,
    classifier,
    guardrail,
):
    classifier.predict.side_effect = None

    classifier.predict.return_value = (
        "cek_omzet",
        0.9,
    )

    result = blind.evaluate_blind_rows(
        valid_rows,
        oos_rows,
        classifier,
        guardrail,
        [],
    )

    metrics = result["metrics"]

    assert metrics["false_rejection_rate"] == 0.0

    assert (
        metrics["per_intent"]["cek_stok_potongan"]
        ["effective_recall"]
        == 0.0
    )

    assert metrics["effective_complaint_recall"] == 0.0


def test_unavailable_guardrail_is_rejected(
    valid_rows,
    oos_rows,
    classifier,
    guardrail,
):
    guardrail.evaluate.side_effect = None

    guardrail.evaluate.return_value = SimpleNamespace(
        accepted=None,
        reason="unavailable",
    )

    with pytest.raises(
        RuntimeError,
        match="Unavailable",
    ):
        blind.evaluate_blind_rows(
            valid_rows,
            oos_rows,
            classifier,
            guardrail,
            [],
        )


@pytest.mark.parametrize(
    "confidence",
    [
        float("nan"),
        float("inf"),
        -0.1,
        1.1,
    ],
)
def test_invalid_confidence(
    valid_rows,
    oos_rows,
    classifier,
    guardrail,
    confidence,
):
    classifier.predict.side_effect = None

    classifier.predict.return_value = (
        "cek_omzet",
        confidence,
    )

    with pytest.raises(
        RuntimeError,
        match="Invalid prediction confidence",
    ):
        blind.evaluate_blind_rows(
            valid_rows,
            oos_rows,
            classifier,
            guardrail,
            [],
        )


def test_input_is_not_mutated(
    valid_rows,
    oos_rows,
    classifier,
    guardrail,
):
    original_valid = deepcopy(valid_rows)
    original_oos = deepcopy(oos_rows)

    blind.evaluate_blind_rows(
        valid_rows,
        oos_rows,
        classifier,
        guardrail,
        [],
    )

    assert valid_rows == original_valid
    assert oos_rows == original_oos


def test_raw_text_not_saved_in_result(
    valid_rows,
    oos_rows,
    classifier,
    guardrail,
):
    result = blind.evaluate_blind_rows(
        valid_rows,
        oos_rows,
        classifier,
        guardrail,
        [],
    )

    serialized = json.dumps(
        result,
        allow_nan=False,
    )

    for row in valid_rows + oos_rows:
        assert row["text"] not in serialized

    for record in (
        result["valid_predictions"]
        + result["oos_predictions"]
    ):
        assert "text" not in record


def test_real_execution_is_disabled():
    with pytest.raises(
        SystemExit,
        match="execution is disabled",
    ):
        blind.main()

@pytest.mark.parametrize(
    "confidence",
    [
        True,
        False,
        "0.9",
        None,
        1j,
    ],
)
def test_invalid_confidence_type_stops_before_guardrail(
    valid_rows,
    oos_rows,
    classifier,
    guardrail,
    confidence,
):
    classifier.predict.side_effect = None

    classifier.predict.return_value = (
        "cek_omzet",
        confidence,
    )

    with pytest.raises(
        RuntimeError,
        match="Invalid prediction confidence",
    ):
        blind.evaluate_blind_rows(
            valid_rows,
            oos_rows,
            classifier,
            guardrail,
            [],
        )

    classifier.predict.assert_called_once()
    guardrail.evaluate.assert_not_called()


@pytest.mark.parametrize(
    "prediction",
    [
        "out_of_scope",
        None,
        [],
    ],
)
def test_invalid_intent_stops_before_guardrail(
    valid_rows,
    oos_rows,
    classifier,
    guardrail,
    prediction,
):
    classifier.predict.side_effect = None

    classifier.predict.return_value = (
        prediction,
        0.9,
    )

    with pytest.raises(
        RuntimeError,
        match="Unsupported predicted intent",
    ):
        blind.evaluate_blind_rows(
            valid_rows,
            oos_rows,
            classifier,
            guardrail,
            [],
        )

    classifier.predict.assert_called_once()
    guardrail.evaluate.assert_not_called()


def test_raw_input_and_confidence_preserved(
    valid_rows,
    oos_rows,
    classifier,
    guardrail,
):
    raw_text = "  Synthetic STOCK message  "
    raw_confidence = 0.8123456789

    valid_rows[0]["text"] = raw_text

    classifier.predict.side_effect = None

    classifier.predict.return_value = (
        "cek_stok_potongan",
        raw_confidence,
    )

    blind.evaluate_blind_rows(
        valid_rows,
        oos_rows,
        classifier,
        guardrail,
        ["Synthetic Product"],
    )

    first_prediction_call = (
        classifier.predict.call_args_list[0]
    )

    first_guardrail_call = (
        guardrail.evaluate.call_args_list[0]
    )

    assert first_prediction_call.args[0] == raw_text

    assert first_guardrail_call.kwargs["text"] == raw_text

    assert (
        first_guardrail_call.kwargs["confidence"]
        == raw_confidence
    )

    assert (
        first_guardrail_call.kwargs["predicted_intent"]
        == "cek_stok_potongan"
    )

    assert (
        first_guardrail_call.kwargs["product_names"]
        == ["Synthetic Product"]
    )

@pytest.fixture
def committed_blind_files(
    tmp_path,
    valid_rows,
    oos_rows,
):
    """Create synthetic committed dataset and protocol files."""

    dataset_path = tmp_path / "synthetic_blind.json"
    protocol_path = tmp_path / "synthetic_protocol.json"

    payload = {
        "valid": valid_rows,
        "oos": oos_rows,
    }

    dataset_bytes = json.dumps(
        payload,
        indent=2,
    ).encode("utf-8")

    protocol_bytes = json.dumps({
        "synthetic": True,
        "candidate_id": "C2-R4B",
    }).encode("utf-8")

    dataset_path.write_bytes(dataset_bytes)
    protocol_path.write_bytes(protocol_bytes)

    lock = {
        "blind_dataset_sha256": (
            hashlib.sha256(
                dataset_bytes
            ).hexdigest()
        ),
        "blind_protocol_sha256": (
            hashlib.sha256(
                protocol_bytes
            ).hexdigest()
        ),
    }

    return {
        "dataset_path": dataset_path,
        "protocol_path": protocol_path,
        "payload": payload,
        "lock": lock,
    }


def update_synthetic_dataset(artifacts, content):
    """Update synthetic bytes and their commitment."""

    artifacts["dataset_path"].write_bytes(
        content
    )

    artifacts["lock"]["blind_dataset_sha256"] = (
        hashlib.sha256(content).hexdigest()
    )


def test_valid_blind_commitments(
    committed_blind_files,
):
    artifacts = committed_blind_files

    protocol_hash = (
        blind.verify_blind_protocol_commitment(
            artifacts["protocol_path"],
            artifacts["lock"],
        )
    )

    valid, oos, dataset_hash = (
        blind.load_committed_blind_rows(
            artifacts["dataset_path"],
            artifacts["lock"],
        )
    )

    assert protocol_hash == artifacts["lock"][
        "blind_protocol_sha256"
    ]

    assert dataset_hash == artifacts["lock"][
        "blind_dataset_sha256"
    ]

    assert valid == artifacts["payload"]["valid"]
    assert oos == artifacts["payload"]["oos"]


@pytest.mark.parametrize(
    "invalid_hash",
    [
        None,
        "0" * 63,
        "G" * 64,
    ],
)
def test_invalid_blind_dataset_commitment(
    committed_blind_files,
    invalid_hash,
):
    artifacts = committed_blind_files

    artifacts["lock"][
        "blind_dataset_sha256"
    ] = invalid_hash

    with pytest.raises(
        RuntimeError,
        match="Missing or invalid blind dataset commitment",
    ):
        blind.load_committed_blind_rows(
            artifacts["dataset_path"],
            artifacts["lock"],
        )


def test_blind_dataset_mismatch_before_parsing(
    committed_blind_files,
):
    artifacts = committed_blind_files

    artifacts["dataset_path"].write_bytes(
        b"invalid and modified JSON"
    )

    with pytest.raises(
        RuntimeError,
        match="blind dataset SHA-256 mismatch",
    ):
        blind.load_committed_blind_rows(
            artifacts["dataset_path"],
            artifacts["lock"],
        )


def test_blind_protocol_mismatch(
    committed_blind_files,
):
    artifacts = committed_blind_files

    artifacts["protocol_path"].write_bytes(
        b"Modified synthetic protocol"
    )

    with pytest.raises(
        RuntimeError,
        match="blind protocol SHA-256 mismatch",
    ):
        blind.verify_blind_protocol_commitment(
            artifacts["protocol_path"],
            artifacts["lock"],
        )


@pytest.mark.parametrize(
    "artifact_type",
    [
        "dataset",
        "protocol",
    ],
)
def test_missing_committed_blind_file(
    committed_blind_files,
    artifact_type,
):
    artifacts = committed_blind_files

    path = artifacts[f"{artifact_type}_path"]

    path.unlink()

    if artifact_type == "dataset":
        loader = blind.load_committed_blind_rows
    else:
        loader = blind.verify_blind_protocol_commitment

    with pytest.raises(
        RuntimeError,
        match=f"Unable to read committed blind {artifact_type}",
    ):
        loader(path, artifacts["lock"])


def test_committed_malformed_json(
    committed_blind_files,
):
    artifacts = committed_blind_files

    update_synthetic_dataset(
        artifacts,
        b"{invalid-json",
    )

    with pytest.raises(
        RuntimeError,
        match="Invalid blind dataset JSON",
    ):
        blind.load_committed_blind_rows(
            artifacts["dataset_path"],
            artifacts["lock"],
        )


def test_committed_duplicate_json_keys(
    committed_blind_files,
):
    artifacts = committed_blind_files

    update_synthetic_dataset(
        artifacts,
        b'{"valid": [], "valid": [], "oos": []}',
    )

    with pytest.raises(
        RuntimeError,
        match="Invalid blind dataset JSON",
    ):
        blind.load_committed_blind_rows(
            artifacts["dataset_path"],
            artifacts["lock"],
        )


def test_invalid_committed_dataset_structure(
    committed_blind_files,
):
    artifacts = committed_blind_files

    update_synthetic_dataset(
        artifacts,
        b'{"unexpected": []}',
    )

    with pytest.raises(
        RuntimeError,
        match="Invalid blind dataset structure",
    ):
        blind.load_committed_blind_rows(
            artifacts["dataset_path"],
            artifacts["lock"],
        )


def test_committed_invalid_ground_truth(
    committed_blind_files,
):
    artifacts = committed_blind_files

    artifacts["payload"]["valid"][0][
        "intent"
    ] = "invalid_label"

    update_synthetic_dataset(
        artifacts,
        json.dumps(
            artifacts["payload"]
        ).encode("utf-8"),
    )

    with pytest.raises(
        RuntimeError,
        match="Unsupported valid ground-truth intent",
    ):
        blind.load_committed_blind_rows(
            artifacts["dataset_path"],
            artifacts["lock"],
        )


def test_blind_commitment_detects_line_ending_change(
    committed_blind_files,
):
    artifacts = committed_blind_files

    path = artifacts["dataset_path"]

    original = path.read_bytes()

    modified = original.replace(
        b"\n",
        b"\r\n",
    )

    assert modified != original

    path.write_bytes(modified)

    with pytest.raises(
        RuntimeError,
        match="blind dataset SHA-256 mismatch",
    ):
        blind.load_committed_blind_rows(
            path,
            artifacts["lock"],
        )