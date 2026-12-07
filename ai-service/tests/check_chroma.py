import subprocess
import sys
from tempfile import TemporaryDirectory

import chromadb


def setup_collection(path):
    client = chromadb.PersistentClient(path=path)

    collection = client.get_or_create_collection(
        name="demo_sop"
    )

    collection.upsert(
        ids=["demo_001", "demo_002", "demo_003"],
        documents=[
            "Contoh SOP penyimpanan ayam: ayam mentah disimpan di freezer.",
            "Contoh SOP pencatatan stok: persediaan dicatat setiap hari.",
            "Contoh SOP kebersihan: area dapur dibersihkan setelah digunakan.",
        ],
        metadatas=[
            {"source": "dummy", "topic": "penyimpanan"},
            {"source": "dummy", "topic": "stok"},
            {"source": "dummy", "topic": "kebersihan"},
        ],
    )

    assert collection.count() == 3

    print("Jumlah dokumen:", collection.count())
    print("Penyimpanan dokumen: PASS")


def verify_collection(path):
    client = chromadb.PersistentClient(path=path)

    collection = client.get_collection(
        name="demo_sop"
    )

    assert collection.count() == 3

    print("Persistence: PASS")

    scenarios = [
        (
            "Di mana ayam mentah disimpan?",
            "demo_001",
        ),
        (
            "Kapan persediaan dicatat?",
            "demo_002",
        ),
        (
            "Kapan area dapur dibersihkan?",
            "demo_003",
        ),
    ]

    for question, expected_id in scenarios:
        results = collection.query(
            query_texts=[question],
            n_results=1,
        )

        print("\nPertanyaan:", question)
        print("Dokumen ditemukan:", results["documents"][0])
        print("Metadata:", results["metadatas"][0])

        assert results["ids"][0][0] == expected_id

        print("Status: PASS")

    print("\nRetrieval: 3/3 PASS")


def main():
    with TemporaryDirectory(
        prefix="mfc_chroma_test_"
    ) as test_path:

        print("Database pengujian:", test_path, flush=True)

        subprocess.run(
            [
                sys.executable,
                "-m",
                "tests.check_chroma",
                "--setup",
                test_path,
            ],
            check=True,
        )

        subprocess.run(
            [
                sys.executable,
                "-m",
                "tests.check_chroma",
                "--verify",
                test_path,
            ],
            check=True,
        )

    print("\nDatabase sementara telah dibersihkan.")
    print("Seluruh pengujian ChromaDB: PASS")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--setup":
        setup_collection(sys.argv[2])

    elif len(sys.argv) == 3 and sys.argv[1] == "--verify":
        verify_collection(sys.argv[2])

    else:
        main()