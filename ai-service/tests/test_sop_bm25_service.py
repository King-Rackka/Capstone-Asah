"""Tests for the lightweight R3 runtime adapter."""

import pytest

from app.services.sop_bm25_service import SopBM25RetrievalService
from app.services.sop_document_service import load_sop_chunks
from app.services.sop_retrieval_core import BM25Retriever


@pytest.fixture
def chunks():
    return load_sop_chunks()


@pytest.fixture
def retrieval(chunks):
    return SopBM25RetrievalService(chunks)


@pytest.mark.parametrize(
    "question",
    [
        "Bagaimana prosedur mencatat transaksi penjualan?",
        "Bagaimana cara melakukan stock opname?",
        "Apa saja langkah menutup toko?",
        "Bagaimana cara void transaksi karena salah input?",
        "zzzxxyy",
    ],
)
def test_r3_ranking_parity(chunks, retrieval, question):
    baseline = BM25Retriever(chunks)

    expected = [
        document_id
        for document_id, _ in baseline.rank(question)
    ]

    assert retrieval.rank(question) == expected

    assert [
        chunk.chunk_id
        for chunk in retrieval.retrieve(question)
    ] == expected[:3]


def test_from_documents():
    service = SopBM25RetrievalService.from_documents()

    result = service.retrieve("Prosedur operasional toko")

    assert len(result) == 3
    assert len({chunk.chunk_id for chunk in result}) == 3


@pytest.mark.parametrize("top_k", [1, 2, 3, 17, 100])
def test_top_k(retrieval, chunks, top_k):
    result = retrieval.retrieve(
        "Prosedur pencatatan stok",
        top_k=top_k,
    )

    assert len(result) == min(top_k, len(chunks))


@pytest.mark.parametrize("top_k", [0, -1, True, 1.5, "3", None])
def test_invalid_top_k(retrieval, top_k):
    with pytest.raises(ValueError):
        retrieval.retrieve(
            "Prosedur operasional toko",
            top_k=top_k,
        )


def test_empty_corpus():
    with pytest.raises(ValueError):
        SopBM25RetrievalService([])


def test_empty_question(retrieval):
    with pytest.raises(ValueError):
        retrieval.retrieve("   ")


def test_returns_original_complete_parent_sections(
    chunks,
    retrieval,
):
    originals = {
        chunk.chunk_id: chunk
        for chunk in chunks
    }

    for chunk in retrieval.retrieve("Cara mencatat stok"):
        assert chunk is originals[chunk.chunk_id]


def test_repeated_retrieval_consistency(retrieval):
    question = "Bagaimana prosedur menutup toko?"

    first = retrieval.rank(question)

    assert retrieval.rank(question) == first
    assert retrieval.rank(question) == first
