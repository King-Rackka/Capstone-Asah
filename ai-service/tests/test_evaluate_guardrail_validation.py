import json
from unittest.mock import Mock

import pytest

from scripts import evaluate_guardrail_validation as validation


def record(expected, predicted, accepted):
    return {
        "expected_intent": expected,
        "predicted_intent": predicted,
        "accepted": accepted,
    }


def test_validation_metrics():
    valid = [
        record("cek_omzet", "cek_omzet", True),
        record("cek_stok_potongan", "cek_stok_potongan", True),
        record("tanya_sop", "tanya_sop", False),
        record("keluhan", "keluhan", True),
        record("keluhan", "cek_omzet", True),
    ]

    oos = [
        record("out_of_scope", "keluhan", False),
        record("out_of_scope", "cek_omzet", False),
        record("out_of_scope", "tanya_sop", True),
    ]

    metrics = validation.summarize(valid, oos)

    assert metrics["valid_total"] == 5
    assert metrics["valid_accepted"] == 4
    assert metrics["valid_rejected"] == 1
    assert metrics["false_rejection_rate"] == pytest.approx(0.2)
    assert metrics["valid_acceptance_rate"] == pytest.approx(0.8)

    assert metrics["oos_total"] == 3
    assert metrics["oos_rejected"] == 2
    assert metrics["oos_accepted"] == 1
    assert metrics["oos_rejection_rate"] == pytest.approx(2 / 3)

    assert metrics["effective_complaint_recall"] == 0.5


def test_empty_evaluation_rejected():
    with pytest.raises(RuntimeError):
        validation.summarize([], [])


def test_unavailable_decision_rejected():
    valid = [
        record("keluhan", "keluhan", None)
    ]

    oos = [
        record("out_of_scope", "keluhan", False)
    ]

    with pytest.raises(
        RuntimeError,
        match="Unavailable",
    ):
        validation.summarize(valid, oos)


def test_duplicate_dataset_ids(tmp_path):
    path = tmp_path / "synthetic.csv"

    path.write_text(
        "id,text,intent\n"
        "S001,Example one,keluhan\n"
        "S001,Example two,keluhan\n",
        encoding="utf-8",
    )

    with pytest.raises(
        RuntimeError,
        match="Duplicate",
    ):
        validation.load_rows(
            path,
            is_oos=False,
        )


def test_invalid_dataset_label(tmp_path):
    path = tmp_path / "synthetic.csv"

    path.write_text(
        "id,text,intent\n"
        "S001,Example,invalid_label\n",
        encoding="utf-8",
    )

    with pytest.raises(
        RuntimeError,
        match="Unsupported",
    ):
        validation.load_rows(
            path,
            is_oos=False,
        )


def test_original_text_preserved():
    classifier = Mock()

    classifier.predict.return_value = (
        "cek_omzet",
        0.91,
    )

    guardrail = Mock()

    guardrail.evaluate.return_value.accepted = True
    guardrail.evaluate.return_value.reason = "accepted"

    rows = [{
        "id": "S001",
        "text": "Berapa Omzet Toko?",
        "intent": "cek_omzet",
    }]

    records = validation.evaluate_rows(
        rows,
        classifier,
        guardrail,
        [],
        is_oos=False,
    )

    classifier.predict.assert_called_once_with(
        "Berapa Omzet Toko?"
    )

    guardrail.evaluate.assert_called_once_with(
        text="Berapa Omzet Toko?",
        predicted_intent="cek_omzet",
        confidence=0.91,
        product_names=[],
    )

    assert records[0]["accepted"] is True

    assert "text" not in records[0]


def test_unlocked_configuration_blocks_validation():
    manifest = {
        "protocol": {
            "evaluation_protocol_agreed": True,
            "configuration_locked": False,
        }
    }

    with pytest.raises(
        RuntimeError,
        match="not locked",
    ):
        validation.verify_validation_lock(
            manifest,
            {},
        )


def test_missing_protocol_blocks_validation():
    manifest = {
        "protocol": {
            "evaluation_protocol_agreed": False,
            "configuration_locked": True,
        }
    }

    with pytest.raises(
        RuntimeError,
        match="protocol agreement missing",
    ):
        validation.verify_validation_lock(
            manifest,
            {},
        )


def test_validation_execution_once(
    tmp_path,
    monkeypatch,
):
    started = tmp_path / "validation_started.json"
    result = tmp_path / "validation_results.json"
    lock_path = tmp_path / "lock.json"

    lock_path.write_text(
        json.dumps({"status": "locked"}),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        validation.final,
        "RESULT_DIR",
        tmp_path,
    )

    monkeypatch.setattr(
        validation.final,
        "LOCK_PATH",
        lock_path,
    )

    monkeypatch.setattr(
        validation,
        "VALIDATION_STARTED_PATH",
        started,
    )

    monkeypatch.setattr(
        validation,
        "VALIDATION_RESULT_PATH",
        result,
    )

    lock = {
        "candidate_sha256": "synthetic-hash",
    }

    validation.register_validation(lock)

    assert started.exists()

    with pytest.raises(
        RuntimeError,
        match="already started",
    ):
        validation.register_validation(lock)


def test_existing_result_blocks_validation(
    tmp_path,
    monkeypatch,
):
    result = tmp_path / "validation_results.json"

    result.write_text(
        "{}",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        validation.final,
        "RESULT_DIR",
        tmp_path,
    )

    monkeypatch.setattr(
        validation,
        "VALIDATION_RESULT_PATH",
        result,
    )

    with pytest.raises(
        RuntimeError,
        match="results already exist",
    ):
        validation.register_validation({})
