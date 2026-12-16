"""Reusable R4C hybrid retrieval service for AI-07."""

import math

from pathlib import Path
from threading import Lock

from app.services.sop_document_service import (
    load_sop_chunks,
)

from app.services.sop_grounding_service import (
    validate_question,
)

from app.services.sop_index_service import (
    MODEL_ID,
    MODEL_REVISION,
    open_sop_index,
    validate_embeddings,
)

from app.services.sop_retrieval_core import (
    BM25Retriever,
    build_r1,
    encode_texts,
    reciprocal_rank_fusion,
    unique_parent_ranking,
)


DEFAULT_TOP_K = 3


class SopRetrievalService:
    """Retrieve complete parent SOP sections using R4C."""

    def __init__(
        self,
        collection,
        chunks,
        records,
        encode_query,
    ):
        if not chunks or not records:
            raise ValueError(
                "SOP retrieval corpus is empty."
            )

        self._collection = collection

        self._parents = {
            chunk.chunk_id: chunk
            for chunk in chunks
        }

        if len(self._parents) != len(chunks):
            raise ValueError(
                "Duplicate SOP parent ID."
            )

        self._record_mapping = {
            record["id"]: record["metadata"]["parent_id"]
            for record in records
        }

        if len(self._record_mapping) != len(records):
            raise ValueError(
                "Duplicate SOP record ID."
            )

        if set(self._record_mapping.values()) != set(
            self._parents
        ):
            raise ValueError(
                "SOP parent coverage mismatch."
            )

        self._bm25 = BM25Retriever(chunks)

        self._encode_query = encode_query

        self._lock = Lock()

    @classmethod
    def from_existing_index(
        cls,
        database_path,
    ):
        """Load the pinned model and existing persistent index."""

        import chromadb

        from tokenizers import Tokenizer

        from sentence_transformers import (
            SentenceTransformer,
        )

        from chromadb.utils.embedding_functions import (
            ONNXMiniLM_L6_V2,
        )

        database_path = Path(
            database_path
        ).resolve()

        if not database_path.is_dir():
            raise FileNotFoundError(
                "SOP index directory not found."
            )

        chunks = load_sop_chunks()

        reference_embedding = (
            ONNXMiniLM_L6_V2()
        )

        max_tokens = (
            reference_embedding.tokenizer
            .truncation["max_length"]
        )

        tokenizer = Tokenizer.from_str(
            reference_embedding.tokenizer.to_str()
        )

        tokenizer.no_padding()
        tokenizer.no_truncation()

        records = build_r1(
            chunks,
            tokenizer,
            max_tokens,
        )

        client = chromadb.PersistentClient(
            path=str(database_path),
        )

        collection = open_sop_index(
            client,
            records,
        )

        model = SentenceTransformer(
            MODEL_ID,
            revision=MODEL_REVISION,
            device="cpu",
            trust_remote_code=False,
            local_files_only=True,
            model_kwargs={
                "use_safetensors": True,
            },
        )

        def encode_query(text):
            return encode_texts(
                model,
                [text],
            )

        service = cls(
            collection=collection,
            chunks=chunks,
            records=records,
            encode_query=encode_query,
        )

        return service

    def _semantic_rank(
        self,
        question,
    ):
        vectors = self._encode_query(
            "query: " + question
        )

        vectors = validate_embeddings(
            vectors,
            expected_count=1,
        )

        expected_count = len(
            self._record_mapping
        )

        result = self._collection.query(
            query_embeddings=vectors.tolist(),
            n_results=expected_count,
            include=[
                "metadatas",
                "distances",
            ],
        )

        for field in (
            "ids",
            "metadatas",
            "distances",
        ):
            if (
                not isinstance(result.get(field), list)
                or len(result[field]) != 1
            ):
                raise RuntimeError(
                    f"Invalid semantic query field: {field}"
                )

        ids = result["ids"][0]

        metadatas = result["metadatas"][0]

        distances = result["distances"][0]

        if not (
            len(ids)
            == len(metadatas)
            == len(distances)
            == expected_count
        ):
            raise RuntimeError(
                "Incomplete semantic retrieval."
            )

        if (
            len(set(ids)) != len(ids)
            or set(ids) != set(self._record_mapping)
        ):
            raise RuntimeError(
                "Semantic record IDs mismatch."
            )

        for record_id, metadata, distance in zip(
            ids,
            metadatas,
            distances,
            strict=True,
        ):
            if (
                metadata["parent_id"]
                != self._record_mapping[record_id]
            ):
                raise RuntimeError(
                    "Semantic parent mapping mismatch."
                )

            if not math.isfinite(float(distance)):
                raise RuntimeError(
                    "Non-finite semantic distance."
                )

        ranking = [
            parent_id
            for parent_id, _ in (
                unique_parent_ranking(result)
            )
        ]

        if (
            len(ranking) != len(self._parents)
            or set(ranking) != set(self._parents)
        ):
            raise RuntimeError(
                "Incomplete semantic parent coverage."
            )

        return ranking

    def rank(
        self,
        question,
    ):
        """Return fused parent IDs in relevance order."""

        question = validate_question(
            question
        )

        with self._lock:
            semantic = self._semantic_rank(
                question
            )

            lexical = [
                document_id
                for document_id, _ in (
                    self._bm25.rank(question)
                )
            ]

            ranking = reciprocal_rank_fusion(
                [semantic, lexical]
            )

        return ranking

    def retrieve(
        self,
        question,
        top_k=DEFAULT_TOP_K,
    ):
        """Return full SOP sections, not child fragments."""

        if type(top_k) is not int or top_k <= 0:
            raise ValueError(
                "top_k must be a positive integer."
            )

        ranking = self.rank(
            question
        )

        return [
            self._parents[parent_id]
            for parent_id in ranking[:top_k]
        ]