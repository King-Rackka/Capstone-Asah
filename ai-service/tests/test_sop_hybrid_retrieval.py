from types import SimpleNamespace

import pytest

from scripts.evaluate_sop_hybrid import (
    BM25Retriever,
    reciprocal_rank_fusion,
    tokenize,
)


@pytest.fixture
def chunks():
    return [
        SimpleNamespace(
            chunk_id="SOP-001",
            text="Prosedur mencatat transaksi penjualan",
        ),
        SimpleNamespace(
            chunk_id="SOP-002",
            text="Prosedur membuka toko",
        ),
        SimpleNamespace(
            chunk_id="SOP-003",
            text="Prosedur mencatat penggorengan ayam",
        ),
    ]


def test_tokenization():
    assert tokenize(
        "  Transaksi PENJUALAN, toko! "
    ) == [
        "transaksi",
        "penjualan",
        "toko",
    ]


def test_bm25_relevant_document_first(chunks):
    retriever = BM25Retriever(chunks)

    ranking = retriever.rank(
        "Bagaimana mencatat transaksi penjualan?"
    )

    assert ranking[0][0] == "SOP-001"


def test_bm25_no_matching_terms(chunks):
    retriever = BM25Retriever(chunks)

    assert retriever.rank(
        "astronomi planet galaksi"
    ) == []


def test_bm25_empty_question(chunks):
    retriever = BM25Retriever(chunks)

    assert retriever.rank("   ") == []


def test_bm25_empty_corpus():
    with pytest.raises(
        ValueError,
        match="Empty BM25 corpus",
    ):
        BM25Retriever([])


def test_bm25_duplicate_document(chunks):
    with pytest.raises(
        ValueError,
        match="Duplicate document ID",
    ):
        BM25Retriever(
            chunks + [chunks[0]]
        )


def test_bm25_scores_sorted(chunks):
    retriever = BM25Retriever(chunks)

    ranking = retriever.rank(
        "prosedur mencatat transaksi"
    )

    scores = [
        score for _, score in ranking
    ]

    assert scores == sorted(
        scores,
        reverse=True,
    )

    assert all(
        score > 0
        for score in scores
    )


def test_rrf_combines_rankings():
    ranking = reciprocal_rank_fusion(
        [
            ["A", "B", "C"],
            ["D", "B", "E"],
        ]
    )

    assert ranking[0] == "B"

    assert set(ranking) == {
        "A", "B", "C", "D", "E"
    }


def test_rrf_single_ranking():
    ranking = reciprocal_rank_fusion(
        [
            ["C", "A", "B"],
            [],
        ]
    )

    assert ranking == [
        "C", "A", "B"
    ]


def test_rrf_empty_rankings():
    assert reciprocal_rank_fusion(
        [[], []]
    ) == []


def test_rrf_deterministic_tie_break():
    ranking = reciprocal_rank_fusion(
        [
            ["B", "A"],
            ["A", "B"],
        ]
    )

    assert ranking == ["A", "B"]


def test_rrf_invalid_k():
    with pytest.raises(ValueError):
        reciprocal_rank_fusion(
            [["A"]],
            k=0,
        )


def test_rrf_duplicate_id():
    with pytest.raises(
        ValueError,
        match="Duplicate ID",
    ):
        reciprocal_rank_fusion(
            [["A", "A"]]
        )

from unittest.mock import Mock

from scripts.evaluate_sop_hybrid import (
    build_semantic_ranker,
)


@pytest.fixture
def semantic_fixture():
    records = [
        {
            "id": "A-P01",
            "text": "Prosedur transaksi",
            "metadata": {
                "parent_id": "A",
            },
        },
        {
            "id": "A-P02",
            "text": "Pembayaran transaksi",
            "metadata": {
                "parent_id": "A",
            },
        },
        {
            "id": "B",
            "text": "Prosedur stok",
            "metadata": {
                "parent_id": "B",
            },
        },
    ]

    client = Mock()
    collection = Mock()

    client.create_collection.return_value = (
        collection
    )

    collection.count.return_value = 3

    collection.get.return_value = {
        "ids": ["A-P01", "A-P02", "B"],
        "metadatas": [
            {"parent_id": "A"},
            {"parent_id": "A"},
            {"parent_id": "B"},
        ],
    }

    collection.query.return_value = {
        "ids": [
            ["A-P01", "A-P02", "B"],
        ],
        "metadatas": [
            [
                {"parent_id": "A"},
                {"parent_id": "A"},
                {"parent_id": "B"},
            ],
        ],
        "distances": [
            [0.1, 0.2, 0.3],
        ],
    }

    ranker = build_semantic_ranker(
        client,
        Mock(),
        "test_semantic",
        records,
    )

    return collection, ranker


def test_semantic_ranker_parent_deduplication(
    semantic_fixture,
):
    collection, ranker = semantic_fixture

    assert ranker(
        "Bagaimana prosedur transaksi?"
    ) == ["A", "B"]

    collection.query.assert_called_once_with(
        query_texts=[
            "Bagaimana prosedur transaksi?"
        ],
        n_results=3,
        include=[
            "metadatas",
            "distances",
        ],
    )


@pytest.mark.parametrize(
    "ids,parents,distances,error",
    [
        (
            [],
            [],
            [],
            "empty semantic ranking",
        ),
        (
            ["A-P01"],
            ["A"],
            [0.1],
            "incomplete semantic ranking",
        ),
        (
            ["A-P01", "A-P01", "B"],
            ["A", "A", "B"],
            [0.1, 0.2, 0.3],
            "semantic record IDs mismatch",
        ),
        (
            ["A-P01", "A-P02", "UNKNOWN"],
            ["A", "A", "B"],
            [0.1, 0.2, 0.3],
            "semantic record IDs mismatch",
        ),
        (
            ["A-P01", "A-P02", "B"],
            ["B", "A", "B"],
            [0.1, 0.2, 0.3],
            "query parent mapping mismatch",
        ),
        (
            ["A-P01", "A-P02", "B"],
            ["A", "A", "B"],
            [0.1, float("nan"), 0.3],
            "non-finite semantic distance",
        ),
    ],
)
def test_invalid_semantic_ranking_rejected(
    semantic_fixture,
    ids,
    parents,
    distances,
    error,
):
    collection, ranker = semantic_fixture

    collection.query.return_value = {
        "ids": [ids],
        "metadatas": [
            [
                {"parent_id": parent}
                for parent in parents
            ]
        ],
        "distances": [distances],
    }

    with pytest.raises(
        RuntimeError,
        match=error,
    ):
        ranker("Pertanyaan pengujian")