"""Lightweight BM25 SOP retrieval (R3).

Reuse the existing BM25 implementation without opening
a persistent vector index or initializing an embedding model.
"""

from app.services.sop_document_service import load_sop_chunks
from app.services.sop_grounding_service import validate_question
from app.services.sop_retrieval_core import BM25Retriever


DEFAULT_TOP_K = 3


class SopBM25RetrievalService:
    """Retrieve complete parent SOP sections using BM25."""

    def __init__(self, chunks):
        chunks = tuple(chunks)

        self._bm25 = BM25Retriever(chunks)

        self._parents = {
            chunk.chunk_id: chunk
            for chunk in chunks
        }

    @classmethod
    def from_documents(cls):
        """Load the existing SOP corpus without dense retrieval."""

        return cls(load_sop_chunks())

    def rank(self, question):
        """Return parent IDs in existing BM25 ranking order."""

        question = validate_question(question)

        return [
            document_id
            for document_id, _ in self._bm25.rank(question)
        ]

    def retrieve(self, question, top_k=DEFAULT_TOP_K):
        """Return complete SOP sections using the existing contract."""

        if type(top_k) is not int or top_k <= 0:
            raise ValueError("top_k must be a positive integer.")

        ranking = self.rank(question)

        return [
            self._parents[parent_id]
            for parent_id in ranking[:top_k]
        ]
