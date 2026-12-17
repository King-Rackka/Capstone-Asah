"""AI-07 multilingual retrieval development evaluation.

R2: multilingual E5 with R1 child records.
R3: BM25 lexical baseline.
R4C: multilingual semantic + BM25 + RRF.

Manual experiment using an isolated environment.
"""

import math

from time import perf_counter

import chromadb
import numpy as np
import torch

from huggingface_hub import HfApi
from sentence_transformers import SentenceTransformer
from tokenizers import Tokenizer

from chromadb.utils.embedding_functions import (
    ONNXMiniLM_L6_V2,
)

from app.services.sop_document_service import (
    load_sop_chunks,
)

from scripts.evaluate_sop_retrieval import (
    SCENARIOS,
    build_r1,
    unique_parent_ranking,
)

from scripts.evaluate_sop_hybrid import (
    BM25Retriever,
    reciprocal_rank_fusion,
    evaluate_candidate,
)


MODEL_ID = "intfloat/multilingual-e5-small"

DEVICE = "cpu"

BATCH_SIZE = 8


def build_reference_records(chunks):
    """Preserve the original R1 chunking configuration."""

    embedding = ONNXMiniLM_L6_V2()

    max_tokens = embedding.tokenizer.truncation[
        "max_length"
    ]

    tokenizer = Tokenizer.from_str(
        embedding.tokenizer.to_str()
    )

    tokenizer.no_truncation()
    tokenizer.no_padding()

    records = build_r1(
        chunks,
        tokenizer,
        max_tokens,
    )

    if len(records) != 31:
        raise RuntimeError(
            "R1 reference record count changed."
        )

    return records


def load_embedding_model():
    """Load a recorded model revision."""

    revision = HfApi().model_info(
        MODEL_ID
    ).sha

    if not revision:
        raise RuntimeError(
            "Unable to resolve embedding model revision."
        )

    print("Model:", MODEL_ID)
    print("Model revision:", revision)
    print("Device:", DEVICE)

    started = perf_counter()

    model = SentenceTransformer(
        MODEL_ID,
        revision=revision,
        device=DEVICE,
        trust_remote_code=False,
        model_kwargs={
            "use_safetensors": True,
        },
    )

    print(
        "Model load ms:",
        round(
            (perf_counter() - started) * 1000,
            2,
        ),
    )

    print(
        "Embedding dimension:",
        model.get_sentence_embedding_dimension(),
    )

    print(
        "Model maximum sequence length:",
        model.max_seq_length,
    )

    return model


def count_tokens(model, text):
    encoded = model.tokenizer(
        text,
        add_special_tokens=True,
        truncation=False,
        padding=False,
    )

    return len(encoded["input_ids"])


def encode_texts(model, texts):
    """Encode without silently truncating any input."""

    for text in texts:
        count = count_tokens(
            model,
            text,
        )

        if count > model.max_seq_length:
            raise RuntimeError(
                f"Embedding input exceeds token limit: "
                f"{count}/{model.max_seq_length}"
            )

    vectors = model.encode(
        texts,
        batch_size=BATCH_SIZE,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )

    vectors = np.asarray(vectors)

    if vectors.ndim != 2:
        raise RuntimeError(
            "Invalid embedding shape."
        )

    if vectors.shape[0] != len(texts):
        raise RuntimeError(
            "Embedding count mismatch."
        )

    dimension = (
        model.get_sentence_embedding_dimension()
    )

    if vectors.shape[1] != dimension:
        raise RuntimeError(
            "Embedding dimension mismatch."
        )

    if not np.isfinite(vectors).all():
        raise RuntimeError(
            "Non-finite embedding detected."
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
        raise RuntimeError(
            "Embeddings are not normalized."
        )

    return vectors


def build_multilingual_ranker(
    client,
    model,
    records,
):
    if not records:
        raise ValueError(
            "Empty multilingual corpus."
        )

    expected_mapping = {
        record["id"]: record["metadata"]["parent_id"]
        for record in records
    }

    if len(expected_mapping) != len(records):
        raise RuntimeError(
            "Duplicate record ID."
        )

    expected_parents = set(
        expected_mapping.values()
    )

    passages = [
        "passage: " + record["text"]
        for record in records
    ]

    token_lengths = [
        count_tokens(model, passage)
        for passage in passages
    ]

    overflow = sum(
        count > model.max_seq_length
        for count in token_lengths
    )

    print("\n=== R2 TOKEN AUDIT ===")

    print("Records:", len(records))
    print("Maximum tokens:", max(token_lengths))
    print("Overflow records:", overflow)

    if overflow:
        raise RuntimeError(
            "R2 token audit failed."
        )

    collection = client.create_collection(
        name="ai07_multilingual_r2",
        embedding_function=None,
    )

    started = perf_counter()

    vectors = encode_texts(
        model,
        passages,
    )

    embedding_ms = (
        perf_counter() - started
    ) * 1000

    started = perf_counter()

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

    database_ms = (
        perf_counter() - started
    ) * 1000

    if collection.count() != len(records):
        raise RuntimeError(
            "R2 collection count mismatch."
        )

    stored = collection.get(
        include=["metadatas"],
    )

    if (
        len(stored["ids"]) != len(records)
        or set(stored["ids"]) != set(expected_mapping)
        or len(stored["metadatas"]) != len(records)
    ):
        raise RuntimeError(
            "R2 stored record mismatch."
        )

    for record_id, metadata in zip(
        stored["ids"],
        stored["metadatas"],
        strict=True,
    ):
        if (
            metadata["parent_id"]
            != expected_mapping[record_id]
        ):
            raise RuntimeError(
                "R2 stored parent mapping mismatch."
            )

    print("Embedding ms:", round(embedding_ms, 2))

    print("Database indexing ms:", round(database_ms, 2))

    print("Indexed records:", collection.count())

    print("Stored parent metadata: PASS")

    def rank(question):
        query_vector = encode_texts(
            model,
            ["query: " + question],
        )

        result = collection.query(
            query_embeddings=query_vector.tolist(),
            n_results=len(records),
            include=[
                "metadatas",
                "distances",
            ],
        )

        ids = result["ids"][0]

        metadata_rows = result["metadatas"][0]

        distances = result["distances"][0]

        if not ids:
            raise RuntimeError(
                "Empty R2 semantic ranking."
            )

        if not (
            len(ids)
            == len(metadata_rows)
            == len(distances)
            == len(records)
        ):
            raise RuntimeError(
                "Incomplete R2 semantic ranking."
            )

        if (
            len(set(ids)) != len(ids)
            or set(ids) != set(expected_mapping)
        ):
            raise RuntimeError(
                "R2 query IDs mismatch."
            )

        for record_id, metadata, distance in zip(
            ids,
            metadata_rows,
            distances,
            strict=True,
        ):
            if (
                metadata["parent_id"]
                != expected_mapping[record_id]
            ):
                raise RuntimeError(
                    "R2 parent mapping mismatch."
                )

            if not math.isfinite(float(distance)):
                raise RuntimeError(
                    "Non-finite R2 distance."
                )

        ranking = [
            parent_id
            for parent_id, _ in (
                unique_parent_ranking(result)
            )
        ]

        if (
            len(ranking) != len(expected_parents)
            or set(ranking) != expected_parents
        ):
            raise RuntimeError(
                "Incomplete R2 parent coverage."
            )

        return ranking

    return rank


def print_result(result):
    total = result["answerable"]

    print(f"\n{result['candidate']}")

    print(
        "Hit@1:",
        f"{result['hit_at_1']}/{total}",
        f"({result['hit_at_1'] / total:.2%})",
    )

    print(
        "Hit@3:",
        f"{result['hit_at_3']}/{total}",
        f"({result['hit_at_3'] / total:.2%})",
    )

    print(
        "MRR@3:",
        round(result["mrr_at_3"], 4),
    )

    print(
        "Mean query ms:",
        round(result["mean_query_ms"], 2),
    )

    print(
        "Max query ms:",
        round(result["max_query_ms"], 2),
    )


def main():
    print("=== R2 EXPERIMENT ===")

    print("PyTorch threads:", torch.get_num_threads())

    chunks = load_sop_chunks()

    assert len(chunks) == 17

    assert len(SCENARIOS) == 23

    records = build_reference_records(chunks)

    assert {
        record["metadata"]["parent_id"]
        for record in records
    } == {
        chunk.chunk_id
        for chunk in chunks
    }

    model = load_embedding_model()

    client = chromadb.EphemeralClient()

    r2_rank = build_multilingual_ranker(
        client,
        model,
        records,
    )

    preflight = r2_rank(
        "Bagaimana cara melakukan stock opname?"
    )

    assert len(preflight) == 17

    print("\nR2 preflight:", preflight[:3])

    print("R2 parent coverage: PASS")

    bm25 = BM25Retriever(chunks)

    def r3_rank(question):
        return [
            document_id
            for document_id, _ in (
                bm25.rank(question)
            )
        ]

    def r4c_rank(question):
        return reciprocal_rank_fusion(
            [
                r2_rank(question),
                r3_rank(question),
            ]
        )

    results = []

    for candidate, ranker in [
        ("R2", r2_rank),
        ("R3", r3_rank),
        ("R4C", r4c_rank),
    ]:
        results.append(
            evaluate_candidate(
                candidate,
                ranker,
            )
        )

    print("\n=== MULTILINGUAL COMPARISON ===")

    for result in results:
        print_result(result)

    print("\nEvaluation type: DEVELOPMENT")
    print("Answerable queries: 17")
    print("Unanswerable queries: 6")
    print("Reference records: R1")
    print("Persistent database used: NO")
    print("Generation API called: NO")

    print("MULTILINGUAL COMPARISON: COMPLETED")


if __name__ == "__main__":
    main()