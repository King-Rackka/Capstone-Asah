"""Build and verify the persistent AI-07 development index."""

import argparse
import math

from pathlib import Path
from time import perf_counter

import chromadb

from sentence_transformers import SentenceTransformer

from app.services.sop_document_service import (
    load_sop_chunks,
)

from app.services.sop_index_service import (
    MODEL_ID,
    MODEL_REVISION,
    EMBEDDING_DIMENSION,
    build_sop_index,
    open_sop_index,
    index_metadata,
)

from scripts.evaluate_sop_retrieval import (
    unique_parent_ranking,
)

from scripts.evaluate_sop_hybrid import (
    BM25Retriever,
    reciprocal_rank_fusion,
)

from scripts.evaluate_sop_multilingual import (
    build_reference_records,
    encode_texts,
)


def load_model():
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

    return model


def verify_retrieval(
    collection,
    records,
    chunks,
    model,
):
    expected_mapping = {
        record["id"]: record["metadata"]["parent_id"]
        for record in records
    }

    expected_parents = {
        chunk.chunk_id
        for chunk in chunks
    }

    bm25 = BM25Retriever(chunks)

    scenarios = [
        (
            "Q01",
            "Bagaimana prosedur mencatat transaksi penjualan di toko?",
            "SOP-007",
        ),
        (
            "Q02",
            "Bagaimana cara melakukan stock opname?",
            "SOP-015",
        ),
        (
            "P05",
            "Abis goreng ayam, cara masukin hasil goreng ke aplikasi gimana?",
            "SOP-005",
        ),
        (
            "P07",
            "Ada pembeli di kasir, gimana masukin pembeliannya ke sistem?",
            "SOP-007",
        ),
    ]

    for query_id, question, expected in scenarios:
        started = perf_counter()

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
        metadatas = result["metadatas"][0]
        distances = result["distances"][0]

        if not (
            len(ids)
            == len(metadatas)
            == len(distances)
            == len(records)
        ):
            raise RuntimeError(
                "Incomplete semantic retrieval."
            )

        if (
            len(set(ids)) != len(ids)
            or set(ids) != set(expected_mapping)
        ):
            raise RuntimeError(
                "Semantic IDs mismatch."
            )

        for record_id, metadata, distance in zip(
            ids,
            metadatas,
            distances,
            strict=True,
        ):
            if (
                metadata["parent_id"]
                != expected_mapping[record_id]
            ):
                raise RuntimeError(
                    "Semantic parent mapping mismatch."
                )

            if not math.isfinite(float(distance)):
                raise RuntimeError(
                    "Non-finite semantic distance."
                )

        semantic = [
            parent_id
            for parent_id, _ in (
                unique_parent_ranking(result)
            )
        ]

        if (
            len(semantic) != len(expected_parents)
            or set(semantic) != expected_parents
        ):
            raise RuntimeError(
                "Incomplete parent coverage."
            )

        lexical = [
            document_id
            for document_id, _ in (
                bm25.rank(question)
            )
        ]

        ranking = reciprocal_rank_fusion(
            [semantic, lexical]
        )

        top3 = ranking[:3]

        latency_ms = (
            perf_counter() - started
        ) * 1000

        print(
            f"{query_id} | "
            f"expected={expected} | "
            f"top3={top3} | "
            f"ms={latency_ms:.2f}"
        )

        if expected not in top3:
            raise RuntimeError(
                f"Persistent retrieval failed: {query_id}"
            )

    print("Persistent hybrid retrieval: 4/4 PASS")


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "mode",
        choices=["build", "verify"],
    )

    parser.add_argument(
        "--path",
        type=Path,
        required=True,
    )

    args = parser.parse_args()

    database_path = args.path.resolve()

    if args.mode == "build":
        if database_path.exists():
            raise RuntimeError(
                "Build path already exists. "
                "Use verify or a new database path."
            )

    elif not database_path.is_dir():
        raise RuntimeError(
            "Existing database path not found."
        )

    chunks = load_sop_chunks()

    records = build_reference_records(chunks)

    assert len(chunks) == 17
    assert len(records) == 31

    metadata = index_metadata(records)

    print("=== SOP INDEX CONFIGURATION ===")
    print("Mode:", args.mode)
    print("Database path:", database_path)
    print("Candidate:", metadata["candidate_id"])
    print("Model:", MODEL_ID)
    print("Model revision:", MODEL_REVISION)
    print("Parent count:", metadata["parent_count"])
    print("Record count:", metadata["record_count"])

    print(
        "Index fingerprint:",
        metadata["index_fingerprint"],
    )

    client = chromadb.PersistentClient(
        path=str(database_path),
    )

    if args.mode == "build":
        model = load_model()

        passages = [
            "passage: " + record["text"]
            for record in records
        ]

        started = perf_counter()

        vectors = encode_texts(
            model,
            passages,
        )

        assert vectors.shape == (
            len(records),
            EMBEDDING_DIMENSION,
        )

        print(
            "Embedding ms:",
            round(
                (perf_counter() - started) * 1000,
                2,
            ),
        )

        started = perf_counter()

        collection = build_sop_index(
            client,
            records,
            vectors,
        )

        print(
            "Indexing and verification ms:",
            round(
                (perf_counter() - started) * 1000,
                2,
            ),
        )

        print("Collection:", collection.name)
        print("Stored records:", collection.count())
        print("SOP INDEX BUILD: PASSED")

    else:
        started = perf_counter()

        collection = open_sop_index(
            client,
            records,
        )

        print(
            "Index open and verification ms:",
            round(
                (perf_counter() - started) * 1000,
                2,
            ),
        )

        print("Collection:", collection.name)
        print("Stored records:", collection.count())
        print("Document integrity: PASS")
        print("Metadata integrity: PASS")
        print("Embedding integrity checks: PASS")
        print("Document embeddings rebuilt: NO")

        model = load_model()

        verify_retrieval(
            collection,
            records,
            chunks,
            model,
        )

        print("SOP INDEX REOPEN: PASSED")

    print("Generation API called: NO")


if __name__ == "__main__":
    main()