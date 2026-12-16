from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from app.services.sop_retrieval_service import (
    SopRetrievalService,
)

from app.services.sop_index_service import (
    EMBEDDING_DIMENSION,
)


@pytest.fixture
def retrieval_fixture():
    chunks = [
        SimpleNamespace(
            chunk_id="SOP-001",
            text="Prosedur transaksi penjualan.",
        ),
        SimpleNamespace(
            chunk_id="SOP-002",
            text="Prosedur stok barang.",
        ),
        SimpleNamespace(
            chunk_id="SOP-003",
            text="Prosedur menutup toko.",
        ),
    ]

    records = [
        {
            "id": chunk.chunk_id,
            "text": chunk.text,
            "metadata": {
                "parent_id": chunk.chunk_id,
            },
        }
        for chunk in chunks
    ]

    collection = Mock()

    collection.query.return_value = {
        "ids": [[
            "SOP-001",
            "SOP-002",
            "SOP-003",
        ]],
        "metadatas": [[
            {"parent_id": "SOP-001"},
            {"parent_id": "SOP-002"},
            {"parent_id": "SOP-003"},
        ]],
        "distances": [[
            0.1,
            0.2,
            0.3,
        ]],
    }

    vector = np.zeros(
        (1, EMBEDDING_DIMENSION),
        dtype=np.float32,
    )

    vector[0, 0] = 1.0

    encoder = Mock(
        return_value=vector
    )

    service = SopRetrievalService(
        collection=collection,
        chunks=chunks,
        records=records,
        encode_query=encoder,
    )

    return service, collection, encoder


def test_hybrid_retrieval(
    retrieval_fixture,
):
    service, _, _ = retrieval_fixture

    result = service.retrieve(
        "transaksi penjualan",
    )

    assert len(result) == 3

    assert result[0].chunk_id == (
        "SOP-001"
    )

    assert result[0].text == (
        "Prosedur transaksi penjualan."
    )


def test_top_k_selection(
    retrieval_fixture,
):
    service, _, _ = retrieval_fixture

    result = service.retrieve(
        "transaksi penjualan",
        top_k=1,
    )

    assert len(result) == 1


def test_query_prefix(
    retrieval_fixture,
):
    service, _, encoder = retrieval_fixture

    service.retrieve(
        "   transaksi   "
    )

    encoder.assert_called_once_with(
        "query: transaksi"
    )


def test_empty_question(
    retrieval_fixture,
):
    service, collection, encoder = (
        retrieval_fixture
    )

    with pytest.raises(ValueError):
        service.retrieve("   ")

    collection.query.assert_not_called()

    encoder.assert_not_called()


@pytest.mark.parametrize(
    "top_k",
    [0, -1, True],
)
def test_invalid_top_k(
    retrieval_fixture,
    top_k,
):
    service, collection, _ = (
        retrieval_fixture
    )

    with pytest.raises(ValueError):
        service.retrieve(
            "transaksi",
            top_k=top_k,
        )

    collection.query.assert_not_called()


def test_empty_semantic_result(
    retrieval_fixture,
):
    service, collection, _ = (
        retrieval_fixture
    )

    collection.query.return_value = {
        "ids": [[]],
        "metadatas": [[]],
        "distances": [[]],
    }

    with pytest.raises(
        RuntimeError,
        match="Incomplete semantic retrieval",
    ):
        service.retrieve(
            "transaksi"
        )


def test_invalid_parent_mapping(
    retrieval_fixture,
):
    service, collection, _ = (
        retrieval_fixture
    )

    collection.query.return_value[
        "metadatas"
    ][0][0]["parent_id"] = "UNKNOWN"

    with pytest.raises(
        RuntimeError,
        match="Semantic parent mapping mismatch",
    ):
        service.retrieve(
            "transaksi"
        )