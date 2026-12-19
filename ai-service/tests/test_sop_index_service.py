import copy

import numpy as np
import pytest

from unittest.mock import Mock

from app.services.sop_index_service import (
    EMBEDDING_DIMENSION,
    index_metadata,
    collection_name,
    validate_embeddings,
    verify_collection,
    build_sop_index,
    open_sop_index,
)


@pytest.fixture
def records():
    return [
        {
            "id": "SOP-001",
            "text": "Prosedur transaksi.",
            "metadata": {
                "parent_id": "SOP-001",
                "document_status": "draft",
            },
        },
        {
            "id": "SOP-002",
            "text": "Prosedur stok.",
            "metadata": {
                "parent_id": "SOP-002",
                "document_status": "draft",
            },
        },
    ]


@pytest.fixture
def vectors():
    values = np.zeros(
        (2, EMBEDDING_DIMENSION),
        dtype=np.float32,
    )

    values[0, 0] = 1.0
    values[1, 1] = 1.0

    return values


@pytest.fixture
def collection(records, vectors):
    collection = Mock()

    collection.metadata = index_metadata(
        records
    )

    collection.count.return_value = 2

    collection.get.return_value = {
        "ids": [
            record["id"]
            for record in records
        ],
        "documents": [
            record["text"]
            for record in records
        ],
        "metadatas": [
            copy.deepcopy(record["metadata"])
            for record in records
        ],
        "embeddings": vectors.copy(),
    }

    return collection


def test_fingerprint_deterministic(records):
    assert index_metadata(records) == (
        index_metadata(copy.deepcopy(records))
    )


def test_changed_document_changes_fingerprint(
    records,
):
    changed = copy.deepcopy(records)

    changed[0]["text"] = "Revised procedure."

    assert collection_name(records) != (
        collection_name(changed)
    )


def test_changed_metadata_changes_fingerprint(
    records,
):
    changed = copy.deepcopy(records)

    changed[0]["metadata"][
        "document_status"
    ] = "revised"

    assert collection_name(records) != (
        collection_name(changed)
    )


def test_empty_corpus():
    with pytest.raises(
        ValueError,
        match="corpus is empty",
    ):
        index_metadata([])


def test_duplicate_record_id(records):
    with pytest.raises(
        ValueError,
        match="Duplicate SOP record ID",
    ):
        index_metadata(
            records + [records[0]]
        )


def test_valid_embeddings(vectors):
    result = validate_embeddings(
        vectors,
        expected_count=2,
    )

    assert result.shape == (
        2,
        EMBEDDING_DIMENSION,
    )


def test_wrong_embedding_dimension():
    with pytest.raises(
        ValueError,
        match="Invalid SOP embedding shape",
    ):
        validate_embeddings(
            np.zeros((2, 10)),
            expected_count=2,
        )


def test_non_finite_embeddings(vectors):
    vectors[0, 0] = float("nan")

    with pytest.raises(
        ValueError,
        match="Non-finite SOP embedding",
    ):
        validate_embeddings(vectors, 2)


def test_unnormalized_embeddings(vectors):
    vectors[0, 0] = 5.0

    with pytest.raises(
        ValueError,
        match="must be normalized",
    ):
        validate_embeddings(vectors, 2)


def test_valid_collection(
    collection,
    records,
):
    result = verify_collection(
        collection,
        records,
    )

    assert result["record_count"] == 2
    assert result["parent_count"] == 2


def test_wrong_model_revision(
    collection,
    records,
):
    collection.metadata[
        "model_revision"
    ] = "wrong-revision"

    with pytest.raises(
        RuntimeError,
        match="metadata mismatch: model_revision",
    ):
        verify_collection(
            collection,
            records,
        )


def test_wrong_record_count(
    collection,
    records,
):
    collection.count.return_value = 1

    with pytest.raises(
        RuntimeError,
        match="record count mismatch",
    ):
        verify_collection(
            collection,
            records,
        )


def test_wrong_document(
    collection,
    records,
):
    collection.get.return_value[
        "documents"
    ][0] = "Wrong document"

    with pytest.raises(
        RuntimeError,
        match="SOP document mismatch",
    ):
        verify_collection(
            collection,
            records,
        )


def test_wrong_parent_metadata(
    collection,
    records,
):
    collection.get.return_value[
        "metadatas"
    ][0]["parent_id"] = "UNKNOWN"

    with pytest.raises(
        RuntimeError,
        match="SOP metadata mismatch",
    ):
        verify_collection(
            collection,
            records,
        )


def test_build_creates_collection(
    collection,
    records,
    vectors,
):
    client = Mock()

    client.create_collection.return_value = (
        collection
    )

    result = build_sop_index(
        client,
        records,
        vectors,
    )

    assert result is collection

    client.create_collection.assert_called_once()

    collection.add.assert_called_once()

    client.delete_collection.assert_not_called()


def test_open_does_not_rebuild(
    collection,
    records,
):
    client = Mock()

    client.get_collection.return_value = (
        collection
    )

    result = open_sop_index(
        client,
        records,
    )

    assert result is collection

    client.get_collection.assert_called_once()

    client.create_collection.assert_not_called()

    collection.add.assert_not_called()