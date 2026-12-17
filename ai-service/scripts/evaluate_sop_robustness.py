"""AI-07 additional paraphrase and informal retrieval evaluation."""

from statistics import mean
from time import perf_counter

import chromadb

from sentence_transformers import SentenceTransformer

from app.services.sop_document_service import (
    load_sop_chunks,
)

from scripts.evaluate_sop_hybrid import (
    BM25Retriever,
    reciprocal_rank_fusion,
)

from scripts.evaluate_sop_multilingual import (
    build_reference_records,
    build_multilingual_ranker,
)


MODEL_ID = "intfloat/multilingual-e5-small"

MODEL_REVISION = (
    "614241f622f53c4eeff9890bdc4f31cfecc418b3"
)


ROBUSTNESS_SCENARIOS = [
    (
        "P01",
        "Yang punya wewenang buat benerin stok itu siapa ya?",
        "SOP-001",
    ),
    (
        "P02",
        "Mau mulai jualan pagi ini, kasir mesti ngapain dulu?",
        "SOP-002",
    ),
    (
        "P03",
        "Barang baru dateng, masukinnya ke sistem gimana?",
        "SOP-003",
    ),
    (
        "P04",
        "Ayam dari penyimpanan sampai siap dijual alurnya gimana?",
        "SOP-004",
    ),
    (
        "P05",
        "Abis goreng ayam, cara masukin hasil goreng ke aplikasi gimana?",
        "SOP-005",
    ),
    (
        "P06",
        "Perkedelnya udah jadi, cara catet hasil produksinya gimana?",
        "SOP-006",
    ),
    (
        "P07",
        "Ada pembeli di kasir, gimana masukin pembeliannya ke sistem?",
        "SOP-007",
    ),
    (
        "P08",
        "Kalau customer pesen lewat WA, harus dicatet gimana?",
        "SOP-008",
    ),
    (
        "P09",
        "Pembayaran pake QRIS kapan kehitung sebagai omzet?",
        "SOP-009",
    ),
    (
        "P10",
        "Salah masukin transaksi, gimana cara batalinnya?",
        "SOP-010",
    ),
    (
        "P11",
        "Order ojol dibatalin sama pihak ojol, mesti ngapain?",
        "SOP-011",
    ),
    (
        "P12",
        "Gimana nentuin batas stok minimal di tiap tempat penyimpanan?",
        "SOP-012",
    ),
    (
        "P13",
        "Udah selesai jualan hari ini, langkah buat tutup toko apa aja?",
        "SOP-013",
    ),
    (
        "P14",
        "Kasir udah ditutup tapi mau jualan lagi hari ini, gimana?",
        "SOP-014",
    ),
    (
        "P15",
        "Mau hitung persediaan fisik buat dicocokin sama sistem, caranya gimana?",
        "SOP-015",
    ),
    (
        "P16",
        "Jumlah barang asli sama saldo di aplikasi beda, cara benerinnya gimana?",
        "SOP-016",
    ),
    (
        "P17",
        "Aku lupa password aplikasi, harus gimana?",
        "SOP-017",
    ),
    (
        "U01",
        "Freezer mesti disetel berapa derajat ya?",
        None,
    ),
    (
        "U02",
        "Bumbu rendaman buat satu kilo ayam takarannya berapa?",
        None,
    ),
    (
        "U03",
        "Ayam mentah tahan berapa hari di penyimpanan?",
        None,
    ),
    (
        "U04",
        "Aturan nyuci alat masak yang bener gimana?",
        None,
    ),
    (
        "U05",
        "Gimana cara kasir tahu uang pembeli itu palsu?",
        None,
    ),
    (
        "U06",
        "Kalau pegawai ganti shift, proses serah terimanya gimana?",
        None,
    ),
]


def validate_scenarios(chunks):
    expected_parents = {
        chunk.chunk_id
        for chunk in chunks
    }

    scenario_parents = {
        expected
        for _, _, expected in ROBUSTNESS_SCENARIOS
        if expected is not None
    }

    assert len(ROBUSTNESS_SCENARIOS) == 23

    assert scenario_parents == expected_parents

    assert len({
        query_id
        for query_id, _, _ in ROBUSTNESS_SCENARIOS
    }) == 23

    assert len({
        " ".join(question.casefold().split())
        for _, question, _ in ROBUSTNESS_SCENARIOS
    }) == 23

    assert sum(
        expected is None
        for _, _, expected in ROBUSTNESS_SCENARIOS
    ) == 6


def evaluate(candidate, ranker):
    ranker("Prosedur operasional toko")

    hit1 = 0
    hit3 = 0

    reciprocal_ranks = []
    latencies = []
    answerable_count = 0

    failures = []

    print(f"\n=== {candidate} ROBUSTNESS ===")

    for query_id, question, expected in (
        ROBUSTNESS_SCENARIOS
    ):
        started = perf_counter()

        ranking = ranker(question)

        latency_ms = (
            perf_counter() - started
        ) * 1000

        latencies.append(latency_ms)

        if len(ranking) != len(set(ranking)):
            raise RuntimeError(
                "Duplicate parent ranking."
            )

        top3 = ranking[:3]

        print(
            f"{query_id} | "
            f"expected={expected} | "
            f"top3={top3} | "
            f"ms={latency_ms:.2f}"
        )

        if expected is None:
            continue

        answerable_count += 1

        rank = (
            top3.index(expected) + 1
            if expected in top3
            else None
        )

        hit1 += int(rank == 1)
        hit3 += int(rank is not None)

        reciprocal_ranks.append(
            1.0 / rank
            if rank is not None
            else 0.0
        )

        if rank != 1:
            failures.append({
                "query_id": query_id,
                "expected": expected,
                "rank": rank,
                "top3": top3,
            })

    assert answerable_count == 17

    return {
        "candidate": candidate,
        "answerable": answerable_count,
        "hit_at_1": hit1,
        "hit_at_3": hit3,
        "mrr_at_3": mean(reciprocal_ranks),
        "mean_query_ms": mean(latencies),
        "max_query_ms": max(latencies),
        "non_top1_cases": failures,
    }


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

    print("Non-top1 cases:")

    for case in result["non_top1_cases"]:
        print(case)


def main():
    chunks = load_sop_chunks()

    validate_scenarios(chunks)

    records = build_reference_records(chunks)

    assert len(chunks) == 17
    assert len(records) == 31

    print("=== ROBUSTNESS CONFIGURATION ===")
    print("Model:", MODEL_ID)
    print("Model revision:", MODEL_REVISION)
    print("Device: cpu")
    print("Parent sections:", len(chunks))
    print("Child records:", len(records))
    print("Answerable scenarios: 17")
    print("Unanswerable scenarios: 6")

    started = perf_counter()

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

    print(
        "Cached model load ms:",
        round(
            (perf_counter() - started) * 1000,
            2,
        ),
    )

    client = chromadb.EphemeralClient()

    r2_rank = build_multilingual_ranker(
        client,
        model,
        records,
    )

    preflight = r2_rank(
        "Bagaimana cara melakukan stock opname?"
    )

    if len(preflight) != 17:
        raise RuntimeError(
            "Incomplete semantic parent coverage."
        )

    print("Semantic preflight: PASS")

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
            evaluate(candidate, ranker)
        )

    print("\n=== ROBUSTNESS COMPARISON ===")

    for result in results:
        print_result(result)

    print("\nEvaluation type: ADDITIONAL DEVELOPMENT")
    print("Answerable queries: 17")
    print("Unanswerable queries: 6")
    print("Rejection evaluation: NOT EXECUTED")
    print("Model revision pinned: YES")
    print("Persistent database used: NO")
    print("Generation API called: NO")
    print("ROBUSTNESS EVALUATION: COMPLETED")


if __name__ == "__main__":
    main()