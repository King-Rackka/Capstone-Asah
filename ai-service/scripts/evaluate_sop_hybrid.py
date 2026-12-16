"""AI-07 lexical and hybrid retrieval development evaluation."""

import math
import re

from collections import Counter
from statistics import mean
from time import perf_counter

import chromadb

from tokenizers import Tokenizer

from chromadb.utils.embedding_functions import (
    ONNXMiniLM_L6_V2,
)

from app.services.sop_document_service import (
    load_sop_chunks,
)

from scripts.evaluate_sop_retrieval import (
    SCENARIOS,
    build_r0,
    build_r1,
    unique_parent_ranking,
)


BM25_K1 = 1.5
BM25_B = 0.75
RRF_K = 60


def tokenize(text):
    return re.findall(
        r"[^\W_]+",
        text.casefold(),
        flags=re.UNICODE,
    )


class BM25Retriever:
    """BM25 ranking over complete parent SOP sections."""

    def __init__(
        self,
        chunks,
        k1=BM25_K1,
        b=BM25_B,
    ):
        if not chunks:
            raise ValueError("Empty BM25 corpus.")

        self.k1 = k1
        self.b = b

        self.documents = {}
        self.lengths = {}
        self.document_frequency = Counter()

        for chunk in chunks:
            if chunk.chunk_id in self.documents:
                raise ValueError(
                    "Duplicate document ID."
                )

            tokens = tokenize(chunk.text)

            if not tokens:
                raise ValueError(
                    "Document has no tokens."
                )

            frequencies = Counter(tokens)

            self.documents[chunk.chunk_id] = frequencies

            self.lengths[chunk.chunk_id] = len(tokens)

            self.document_frequency.update(
                frequencies.keys()
            )

        self.document_count = len(self.documents)

        self.average_length = mean(
            self.lengths.values()
        )

    def inverse_document_frequency(self, term):
        frequency = self.document_frequency[term]

        return math.log1p(
            (
                self.document_count
                - frequency
                + 0.5
            )
            / (frequency + 0.5)
        )

    def rank(self, question):
        terms = set(tokenize(question))

        scores = []

        for document_id, frequencies in (
            self.documents.items()
        ):
            score = 0.0

            document_length = (
                self.lengths[document_id]
            )

            length_normalization = (
                1 - self.b
                + self.b
                * document_length
                / self.average_length
            )

            for term in sorted(terms):
                frequency = frequencies[term]

                if frequency == 0:
                    continue

                idf = (
                    self.inverse_document_frequency(
                        term
                    )
                )

                numerator = (
                    frequency * (self.k1 + 1)
                )

                denominator = (
                    frequency
                    + self.k1
                    * length_normalization
                )

                score += (
                    idf
                    * numerator
                    / denominator
                )

            if score > 0:
                scores.append(
                    (document_id, score)
                )

        return sorted(
            scores,
            key=lambda row: (
                -row[1],
                row[0],
            ),
        )


def reciprocal_rank_fusion(
    rankings,
    k=RRF_K,
):
    """Fuse parent-document rankings."""

    if k <= 0:
        raise ValueError(
            "RRF k must be positive."
        )

    scores = {}

    for ranking in rankings:
        seen = set()

        for rank, document_id in enumerate(
            ranking,
            start=1,
        ):
            if document_id in seen:
                raise ValueError(
                    "Duplicate ID in ranking."
                )

            seen.add(document_id)

            scores[document_id] = (
                scores.get(document_id, 0.0)
                + 1.0 / (k + rank)
            )

    return sorted(
        scores,
        key=lambda document_id: (
            -scores[document_id],
            document_id,
        ),
    )


def build_semantic_ranker(
    client,
    embedding,
    name,
    records,
):
    """Build and validate a full-corpus semantic ranker."""

    if not records:
        raise ValueError(
            "Semantic corpus must not be empty."
        )

    expected_ids = {
        record["id"]
        for record in records
    }

    if len(expected_ids) != len(records):
        raise ValueError(
            "Duplicate semantic record ID."
        )

    expected_mapping = {
        record["id"]: record["metadata"]["parent_id"]
        for record in records
    }

    expected_parents = set(
        expected_mapping.values()
    )

    collection = client.create_collection(
        name=name,
        embedding_function=embedding,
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
    )

    if collection.count() != len(records):
        raise RuntimeError(
            f"{name}: indexed record count mismatch."
        )

    # Verify stored IDs and parent metadata.
    stored = collection.get(
        include=["metadatas"],
    )

    if (
        len(stored["ids"]) != len(records)
        or set(stored["ids"]) != expected_ids
    ):
        raise RuntimeError(
            f"{name}: stored record IDs mismatch."
        )

    if len(stored["metadatas"]) != len(records):
        raise RuntimeError(
            f"{name}: stored metadata count mismatch."
        )

    for record_id, metadata in zip(
        stored["ids"],
        stored["metadatas"],
        strict=True,
    ):
        if metadata["parent_id"] != expected_mapping[
            record_id
        ]:
            raise RuntimeError(
                f"{name}: stored parent mapping mismatch."
            )

    print(
        f"Index verified: {name} | "
        f"records={len(records)} | "
        f"parents={len(expected_parents)}"
    )

    def rank(question):
        result = collection.query(
            query_texts=[question],
            n_results=len(records),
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
                    f"{name}: invalid query field: {field}"
                )

        returned_ids = result["ids"][0]
        metadata_rows = result["metadatas"][0]
        distances = result["distances"][0]

        if not returned_ids:
            raise RuntimeError(
                f"{name}: empty semantic ranking. "
                f"Collection count={collection.count()}"
            )

        if not (
            len(returned_ids)
            == len(metadata_rows)
            == len(distances)
            == len(records)
        ):
            raise RuntimeError(
                f"{name}: incomplete semantic ranking."
            )

        if (
            len(set(returned_ids)) != len(returned_ids)
            or set(returned_ids) != expected_ids
        ):
            raise RuntimeError(
                f"{name}: semantic record IDs mismatch."
            )

        for record_id, metadata, distance in zip(
            returned_ids,
            metadata_rows,
            distances,
            strict=True,
        ):
            if (
                metadata["parent_id"]
                != expected_mapping[record_id]
            ):
                raise RuntimeError(
                    f"{name}: query parent mapping mismatch."
                )

            if not math.isfinite(float(distance)):
                raise RuntimeError(
                    f"{name}: non-finite semantic distance."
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
                f"{name}: incomplete parent coverage."
            )

        return ranking

    return rank


def evaluate_candidate(
    candidate,
    ranker,
):
    """Evaluate one retrieval candidate."""

    # Untimed warm-up.
    ranker("Prosedur operasional toko")

    hit1 = 0
    hit3 = 0

    reciprocal_ranks = []

    answerable_count = 0
    unanswerable_count = 0

    latencies = []

    print(f"\n=== {candidate} ===")

    for query_id, question, expected in SCENARIOS:
        started = perf_counter()

        ranking = ranker(question)

        latency_ms = (
            perf_counter() - started
        ) * 1000

        latencies.append(latency_ms)

        assert len(ranking) == len(set(ranking))

        top3 = ranking[:3]

        print(
            f"{query_id} | "
            f"expected={expected} | "
            f"top3={top3} | "
            f"ms={latency_ms:.2f}"
        )

        if expected is None:
            unanswerable_count += 1
            continue

        answerable_count += 1

        hit1 += int(
            bool(top3)
            and top3[0] == expected
        )

        hit3 += int(
            expected in top3
        )

        reciprocal_ranks.append(
            1 / (top3.index(expected) + 1)
            if expected in top3
            else 0.0
        )

    assert answerable_count == 17
    assert unanswerable_count == 6

    return {
        "candidate": candidate,
        "answerable": answerable_count,
        "hit_at_1": hit1,
        "hit_at_3": hit3,
        "mrr_at_3": mean(
            reciprocal_ranks
        ),
        "mean_query_ms": mean(latencies),
        "max_query_ms": max(latencies),
    }


def main():
    chunks = load_sop_chunks()

    assert len(chunks) == 17
    assert len(SCENARIOS) == 23

    embedding = ONNXMiniLM_L6_V2()

    max_tokens = embedding.tokenizer.truncation[
        "max_length"
    ]

    tokenizer = Tokenizer.from_str(
        embedding.tokenizer.to_str()
    )

    tokenizer.no_padding()
    tokenizer.no_truncation()

    r0_records = build_r0(chunks)

    r1_records = build_r1(
        chunks,
        tokenizer,
        max_tokens,
    )

    assert len(r0_records) == 17

    assert all(
        len(
            tokenizer.encode(
                record["text"],
                add_special_tokens=True,
            ).ids
        ) <= max_tokens
        for record in r1_records
    )

    client = chromadb.EphemeralClient()

    # -------------------------------------------------
    # R0 initialization and immediate preflight
    # -------------------------------------------------

    r0_rank = build_semantic_ranker(
        client,
        embedding,
        "ai07_hybrid_r0",
        r0_records,
    )

    r0_preflight = r0_rank(
        "Bagaimana cara melakukan stock opname?"
    )

    print(
        "R0 preflight:",
        len(r0_preflight),
        "parents | top3:",
        r0_preflight[:3],
    )

    # -------------------------------------------------
    # R1 initialization and immediate preflight
    # -------------------------------------------------

    r1_rank = build_semantic_ranker(
        client,
        embedding,
        "ai07_hybrid_r1",
        r1_records,
    )

    r1_preflight = r1_rank(
        "Bagaimana cara melakukan stock opname?"
    )

    print(
        "R1 preflight:",
        len(r1_preflight),
        "parents | top3:",
        r1_preflight[:3],
    )

    # Verify that creating R1 did not change R0.
    r0_after = r0_rank(
        "Bagaimana cara melakukan stock opname?"
    )

    if r0_after != r0_preflight:
        raise RuntimeError(
            "R0 ranking changed after R1 initialization."
        )

    print("Semantic preflight: PASS")

    # -------------------------------------------------
    # BM25 and hybrid rankers
    # -------------------------------------------------

    bm25 = BM25Retriever(chunks)

    def r3_rank(question):
        return [
            document_id
            for document_id, _ in (
                bm25.rank(question)
            )
        ]

    def r4a_rank(question):
        return reciprocal_rank_fusion(
            [
                r0_rank(question),
                r3_rank(question),
            ]
        )

    def r4b_rank(question):
        return reciprocal_rank_fusion(
            [
                r1_rank(question),
                r3_rank(question),
            ]
        )

    print("\n=== EXPERIMENT CONFIGURATION ===")

    print("Corpus parent sections:", len(chunks))
    print("R0 records:", len(r0_records))
    print("R1 records:", len(r1_records))
    print("BM25 k1:", BM25_K1)
    print("BM25 b:", BM25_B)
    print("RRF k:", RRF_K)

    # -------------------------------------------------
    # Candidate evaluation
    # -------------------------------------------------

    results = []

    for candidate, ranker in [
        ("R0", r0_rank),
        ("R1", r1_rank),
        ("R3", r3_rank),
        ("R4A", r4a_rank),
        ("R4B", r4b_rank),
    ]:
        results.append(
            evaluate_candidate(
                candidate,
                ranker,
            )
        )

    # -------------------------------------------------
    # Evaluation summary
    # -------------------------------------------------

    print("\n=== CANDIDATE COMPARISON ===")

    for result in results:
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

    print("\nEvaluation type: DEVELOPMENT")
    print("Answerable queries: 17")
    print("Unanswerable queries: 6")
    print("Persistent database used: NO")
    print("Generation API called: NO")
    print("HYBRID COMPARISON: COMPLETED")


if __name__ == "__main__":
    main()