"""Persistent ChromaDB index for the AI-07 R4C candidate."""

import hashlib
import json

import numpy as np


CANDIDATE_ID = "R4C"

MODEL_ID = "intfloat/multilingual-e5-small"

MODEL_REVISION = (
    "614241f622f53c4eeff9890bdc4f31cfecc418b3"
)

EMBEDDING_DIMENSION = 384

INDEX_SCHEMA_VERSION = 1

CHUNKING_VERSION = "r1-word-window-80-overlap-15"

DISTANCE_METRIC = "l2-default"


def index_metadata(records):
    """Identify the exact corpus and embedding configuration."""

    if not records:
        raise ValueError("SOP index corpus is empty.")

    ids = [record["id"] for record in records]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate SOP record ID.")

    config = {
        "candidate_id": CANDIDATE_ID,
        "model_id": MODEL_ID,
        "model_revision": MODEL_REVISION,
        "embedding_dimension": EMBEDDING_DIMENSION,
        "schema_version": INDEX_SCHEMA_VERSION,
        "chunking_version": CHUNKING_VERSION,
        "distance_metric": DISTANCE_METRIC,
        "passage_prefix": "passage: ",
        "query_prefix": "query: ",
        "normalized_embeddings": True,
    }

    payload = {
        "configuration": config,
        "records": records,
    }

    canonical = json.dumps(
        payload,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")

    fingerprint = hashlib.sha256(
        canonical
    ).hexdigest()

    return {
        **config,
        "index_fingerprint": fingerprint,
        "record_count": len(records),
        "parent_count": len({
            record["metadata"]["parent_id"]
            for record in records
        }),
    }


def collection_name(records):
    metadata = index_metadata(records)

    fingerprint = metadata["index_fingerprint"]

    return f"ai07_r4c_{fingerprint[:32]}"


def validate_embeddings(vectors, expected_count):
    """Validate vectors before writing or using an index."""

    vectors = np.asarray(
        vectors,
        dtype=np.float32,
    )

    expected_shape = (
        expected_count,
        EMBEDDING_DIMENSION,
    )

    if vectors.shape != expected_shape:
        raise ValueError(
            "Invalid SOP embedding shape."
        )

    if not np.isfinite(vectors).all():
        raise ValueError(
            "Non-finite SOP embedding."
        )

    norms = np.linalg.norm(
        vectors,
        axis=1,
    )

    if not np.allclose(
        norms,
        1.0,
        atol=1e-4,
    ):
        raise ValueError(
            "SOP embeddings must be normalized."
        )

    return vectors


def verify_collection(collection, records):
    """Reject missing, stale, or inconsistent indexes."""

    expected_metadata = index_metadata(records)

    actual_metadata = collection.metadata or {}

    for key, expected_value in (
        expected_metadata.items()
    ):
        if actual_metadata.get(key) != expected_value:
            raise RuntimeError(
                f"SOP index metadata mismatch: {key}"
            )

    if collection.count() != len(records):
        raise RuntimeError(
            "SOP index record count mismatch."
        )

    expected = {
        record["id"]: record
        for record in records
    }

    stored = collection.get(
        include=[
            "documents",
            "metadatas",
            "embeddings",
        ],
    )

    ids = stored["ids"]
    documents = stored["documents"]
    metadatas = stored["metadatas"]

    if not (
        len(ids)
        == len(documents)
        == len(metadatas)
        == len(records)
    ):
        raise RuntimeError(
            "Incomplete stored SOP records."
        )

    if (
        len(set(ids)) != len(ids)
        or set(ids) != set(expected)
    ):
        raise RuntimeError(
            "Stored SOP record IDs mismatch."
        )

    for record_id, document, metadata in zip(
        ids,
        documents,
        metadatas,
        strict=True,
    ):
        reference = expected[record_id]

        if document != reference["text"]:
            raise RuntimeError(
                f"SOP document mismatch: {record_id}"
            )

        if metadata != reference["metadata"]:
            raise RuntimeError(
                f"SOP metadata mismatch: {record_id}"
            )

    validate_embeddings(
        stored["embeddings"],
        len(records),
    )

    return expected_metadata


def build_sop_index(
    client,
    records,
    vectors,
):
    """Create a new versioned collection.

    Existing collections are not overwritten.
    """

    metadata = index_metadata(records)

    vectors = validate_embeddings(
        vectors,
        len(records),
    )

    collection = client.create_collection(
        name=collection_name(records),
        metadata=metadata,
        embedding_function=None,
    )

    collection.add(
        ids=[
            record["id"]
            for record in records
        ],
        documents=[
            record["text"]
            for record in records
        ],
        metadatas=[
            record["metadata"]
            for record in records
        ],
        embeddings=vectors.tolist(),
    )

    verify_collection(
        collection,
        records,
    )

    return collection


def open_sop_index(client, records):
    """Open an existing index without rebuilding it."""

    collection = client.get_collection(
        name=collection_name(records),
        embedding_function=None,
    )

    verify_collection(
        collection,
        records,
    )

    return collection