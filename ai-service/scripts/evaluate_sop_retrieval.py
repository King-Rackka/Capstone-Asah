"""AI-07 development retrieval comparison.

R0: complete SOP sections.
R1: token-aware parent-child retrieval.

Manual evaluation using actual embeddings.
No Gemini/Ollama calls or persistent database writes.
"""

from statistics import mean
from time import perf_counter
import re

import chromadb
from tokenizers import Tokenizer

from chromadb.utils.embedding_functions import (
    ONNXMiniLM_L6_V2,
)

from app.services.sop_document_service import (
    load_sop_chunks,
)


SCENARIOS = [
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
        "Q03",
        "Bagaimana prosedur membuka kembali toko di hari yang sama?",
        "SOP-014",
    ),
    (
        "Q04",
        "Bagaimana cara mencatat penggorengan ayam?",
        "SOP-005",
    ),
    (
        "Q05",
        "Berapa suhu freezer yang dianjurkan?",
        None,
    ),
    (
        "Q06",
        "Berapa takaran bumbu marinasi ayam?",
        None,
    ),
    (
        "Q07",
        "Siapa yang boleh melakukan koreksi stok di aplikasi?",
        "SOP-001",
    ),
    (
        "Q08",
        "Apa yang harus dilakukan sebelum kasir mulai berjualan?",
        "SOP-002",
    ),
    (
        "Q09",
        "Bagaimana mencatat barang yang baru datang?",
        "SOP-003",
    ),
    (
        "Q10",
        "Bagaimana alur ayam mentah sampai menjadi stok siap jual?",
        "SOP-004",
    ),
    (
        "Q11",
        "Bagaimana mencatat hasil produksi perkedel?",
        "SOP-006",
    ),
    (
        "Q12",
        "Bagaimana mencatat pesanan yang masuk lewat WhatsApp?",
        "SOP-008",
    ),
    (
        "Q13",
        "Kapan transaksi pembayaran QRIS masuk omzet?",
        "SOP-009",
    ),
    (
        "Q14",
        "Bagaimana cara void transaksi karena salah input?",
        "SOP-010",
    ),
    (
        "Q15",
        "Apa prosedur jika pesanan dibatalkan pihak ojol?",
        "SOP-011",
    ),
    (
        "Q16",
        "Bagaimana mengatur batas minimum stok per lokasi?",
        "SOP-012",
    ),
    (
        "Q17",
        "Apa saja langkah menutup toko?",
        "SOP-013",
    ),
    (
        "Q18",
        "Bagaimana memperbaiki saldo stok yang berbeda dari jumlah fisik?",
        "SOP-016",
    ),
    (
        "Q19",
        "Apa yang harus dilakukan jika lupa kata sandi aplikasi?",
        "SOP-017",
    ),
    (
        "Q20",
        "Berapa lama ayam mentah boleh disimpan di freezer?",
        None,
    ),
    (
        "Q21",
        "Bagaimana standar membersihkan peralatan dapur?",
        None,
    ),
    (
        "Q22",
        "Bagaimana cara memeriksa uang palsu?",
        None,
    ),
    (
        "Q23",
        "Apa prosedur serah terima shift karyawan?",
        None,
    ),
]


def token_count(tokenizer, text):
    return len(
        tokenizer.encode(
            text,
            add_special_tokens=True,
        ).ids
    )


def make_record(chunk, record_id, text):
    metadata = chunk.to_metadata()

    metadata["parent_id"] = chunk.chunk_id

    return {
        "id": record_id,
        "text": text,
        "metadata": metadata,
    }


def build_r0(chunks):
    return [
        make_record(
            chunk,
            chunk.chunk_id,
            chunk.text,
        )
        for chunk in chunks
    ]


def build_r1(
    chunks,
    tokenizer,
    max_tokens,
    window_words=80,
    overlap_words=15,
):
    records = []

    for chunk in chunks:
        if token_count(
            tokenizer,
            chunk.text,
        ) <= max_tokens:

            records.append(
                make_record(
                    chunk,
                    chunk.chunk_id,
                    chunk.text,
                )
            )

            continue

        title, _, body = chunk.text.partition("\n")

        spans = list(
            re.finditer(r"\S+", body)
        )

        start = 0
        part = 1

        while start < len(spans):
            end = min(
                start + window_words,
                len(spans),
            )

            while end > start:
                fragment = body[
                    spans[start].start():
                    spans[end - 1].end()
                ]

                text = (
                    f"{title}\n\n{fragment}"
                )

                if token_count(
                    tokenizer,
                    text,
                ) <= max_tokens:
                    break

                end -= 1

            if end <= start:
                raise ValueError(
                    "Unable to create token-safe chunk: "
                    f"{chunk.chunk_id}"
                )

            records.append(
                make_record(
                    chunk,
                    f"{chunk.chunk_id}-P{part:02d}",
                    text,
                )
            )

            part += 1

            if end == len(spans):
                break

            start = max(
                start + 1,
                end - overlap_words,
            )

    return records


def unique_parent_ranking(result):
    ranked = []
    seen = set()

    for metadata, distance in zip(
        result["metadatas"][0],
        result["distances"][0],
        strict=True,
    ):
        parent_id = metadata["parent_id"]

        if parent_id in seen:
            continue

        seen.add(parent_id)

        ranked.append(
            (parent_id, float(distance))
        )

    return ranked


def evaluate(
    client,
    embedding,
    candidate,
    records,
):
    collection = client.create_collection(
        name=f"ai07_{candidate.lower()}",
        embedding_function=embedding,
    )

    started = perf_counter()

    collection.add(
        ids=[
            row["id"]
            for row in records
        ],
        documents=[
            row["text"]
            for row in records
        ],
        metadatas=[
            row["metadata"]
            for row in records
        ],
    )

    indexing_ms = (
        perf_counter() - started
    ) * 1000

    assert collection.count() == len(records)

    # Warm up before measuring retrieval latency.
    collection.query(
        query_texts=["Prosedur operasional toko"],
        n_results=collection.count(),
    )

    hit1 = 0
    hit3 = 0
    reciprocal_ranks = []

    answerable_count = 0
    latencies = []

    print(f"\n=== {candidate} ===")
    print("Indexed records:", len(records))
    print("Indexing ms:", round(indexing_ms, 2))

    for query_id, question, expected in SCENARIOS:
        started = perf_counter()

        result = collection.query(
            query_texts=[question],
            n_results=collection.count(),
            include=[
                "metadatas",
                "distances",
            ],
        )

        ranked = unique_parent_ranking(result)
        top3 = ranked[:3]

        latency_ms = (
            perf_counter() - started
        ) * 1000

        latencies.append(latency_ms)

        top_ids = [
            parent_id
            for parent_id, _ in top3
        ]

        print(
            f"{query_id} | "
            f"expected={expected} | "
            f"top3={top_ids} | "
            f"distance={top3[0][1]:.6f} | "
            f"ms={latency_ms:.2f}"
        )

        if expected is None:
            continue

        answerable_count += 1

        hit1 += int(
            top_ids[0] == expected
        )

        hit3 += int(
            expected in top_ids
        )

        reciprocal_ranks.append(
            1 / (
                top_ids.index(expected) + 1
            )
            if expected in top_ids
            else 0.0
        )

    return {
        "candidate": candidate,
        "records": len(records),
        "answerable": answerable_count,
        "hit_at_1": hit1,
        "hit_at_3": hit3,
        "mrr_at_3": mean(
            reciprocal_ranks
        ),
        "mean_query_ms": mean(latencies),
        "max_query_ms": max(latencies),
        "indexing_ms": indexing_ms,
    }


def main():
    chunks = load_sop_chunks()

    embedding = ONNXMiniLM_L6_V2()

    max_tokens = embedding.tokenizer.truncation[
        "max_length"
    ]

    tokenizer = Tokenizer.from_str(
        embedding.tokenizer.to_str()
    )

    tokenizer.no_padding()
    tokenizer.no_truncation()

    expected_parents = {
        chunk.chunk_id
        for chunk in chunks
    }

    answerable_parents = {
        expected
        for _, _, expected in SCENARIOS
        if expected is not None
    }

    assert answerable_parents == expected_parents

    assert len(SCENARIOS) == 23

    assert len({
        query_id
        for query_id, _, _ in SCENARIOS
    }) == 23

    r0 = build_r0(chunks)

    r1 = build_r1(
        chunks,
        tokenizer,
        max_tokens,
    )

    for candidate, records in [
        ("R0", r0),
        ("R1", r1),
    ]:
        counts = [
            token_count(
                tokenizer,
                row["text"],
            )
            for row in records
        ]

        print(f"\n=== {candidate} TOKEN AUDIT ===")

        print("Records:", len(records))
        print("Maximum tokens:", max(counts))

        print(
            "Overflow records:",
            sum(
                count > max_tokens
                for count in counts
            ),
        )

        assert len({
            row["id"]
            for row in records
        }) == len(records)

        assert {
            row["metadata"]["parent_id"]
            for row in records
        } == expected_parents

        if candidate == "R1":
            assert max(counts) <= max_tokens

    client = chromadb.EphemeralClient()

    results = [
        evaluate(
            client,
            embedding,
            "R0",
            r0,
        ),
        evaluate(
            client,
            embedding,
            "R1",
            r1,
        ),
    ]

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
    print("RETRIEVAL COMPARISON: COMPLETED")


if __name__ == "__main__":
    main()