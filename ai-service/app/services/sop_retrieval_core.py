"""Reusable AI-07 retrieval primitives."""

import math
import re
from collections import Counter
from statistics import mean

import numpy as np

BM25_K1 = 1.5
BM25_B = 0.75
RRF_K = 60
BATCH_SIZE = 8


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
