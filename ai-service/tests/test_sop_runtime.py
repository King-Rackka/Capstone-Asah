"""Tests for SOP RAG startup initialization and reuse."""

import asyncio
import json
import threading

from types import SimpleNamespace

import pytest

from app.services import sop_runtime

from app.services.sop_document_service import (
    load_sop_chunks,
)


class FakeRetrieval:

    def __init__(self, chunks):
        self.chunks = chunks
        self.calls = []

    def retrieve(self, question, top_k=3):
        self.calls.append(question)
        return self.chunks[:top_k]


async def unavailable_generation(prompt, *, validator):

    raw = json.dumps({
        "status": "unavailable",
        "answer": "",
        "evidence": [],
    })

    assert validator(raw) is None

    return SimpleNamespace(
        answer=raw,
        source="rag",
        fallback=False,
        engine="gemini",
    )


def result_factory(**kwargs):
    return SimpleNamespace(**kwargs)


def test_startup_loads_and_warms_once(monkeypatch):

    retrieval = FakeRetrieval(load_sop_chunks())
    initializations = []
    generation_calls = []

    def factory(path):
        initializations.append(path)
        return retrieval

    async def generate(prompt, *, validator):
        generation_calls.append(prompt)
        return await unavailable_generation(
            prompt,
            validator=validator,
        )

    monkeypatch.setattr(
        sop_runtime.SopRetrievalService,
        "from_existing_index",
        staticmethod(factory),
    )

    async def run():
        provider = await sop_runtime.build_sop_rag_provider(
            "test-index",
            failover=generate,
            result_factory=result_factory,
        )

        assert initializations == ["test-index"]

        assert retrieval.calls == [
            sop_runtime.WARMUP_QUERY
        ]

        assert generation_calls == []

        for question in (
            "Pertanyaan SOP pertama",
            "Pertanyaan SOP kedua",
            "Pertanyaan SOP ketiga",
        ):
            assert await provider.answer(question) is None

        assert len(initializations) == 1
        assert len(retrieval.calls) == 4
        assert len(generation_calls) == 3

    asyncio.run(run())


def test_initialization_runs_outside_event_loop(
    monkeypatch,
):

    retrieval = FakeRetrieval(load_sop_chunks())
    startup_threads = []

    def factory(path):
        startup_threads.append(threading.get_ident())
        return retrieval

    monkeypatch.setattr(
        sop_runtime.SopRetrievalService,
        "from_existing_index",
        staticmethod(factory),
    )

    async def run():

        loop_thread = threading.get_ident()

        await sop_runtime.build_sop_rag_provider(
            "test-index",
            failover=unavailable_generation,
            result_factory=result_factory,
        )

        assert len(startup_threads) == 1
        assert startup_threads[0] != loop_thread

    asyncio.run(run())


def test_startup_propagates_index_failure(monkeypatch):

    def factory(path):
        raise FileNotFoundError("Missing test index.")

    monkeypatch.setattr(
        sop_runtime.SopRetrievalService,
        "from_existing_index",
        staticmethod(factory),
    )

    with pytest.raises(FileNotFoundError):
        asyncio.run(
            sop_runtime.build_sop_rag_provider(
                "missing-index",
                failover=unavailable_generation,
                result_factory=result_factory,
            )
        )


def test_startup_rejects_empty_warmup(monkeypatch):

    retrieval = FakeRetrieval([])

    monkeypatch.setattr(
        sop_runtime.SopRetrievalService,
        "from_existing_index",
        staticmethod(lambda path: retrieval),
    )

    with pytest.raises(
        RuntimeError,
        match="warmup returned no context",
    ):
        asyncio.run(
            sop_runtime.build_sop_rag_provider(
                "test-index",
                failover=unavailable_generation,
                result_factory=result_factory,
            )
        )


def test_invalid_failover_rejected_before_model_load(
    monkeypatch,
):

    def factory(path):
        pytest.fail("Model must not load.")

    monkeypatch.setattr(
        sop_runtime.SopRetrievalService,
        "from_existing_index",
        staticmethod(factory),
    )

    with pytest.raises(TypeError):
        asyncio.run(
            sop_runtime.build_sop_rag_provider(
                "test-index",
                failover=None,
                result_factory=result_factory,
            )
        )


def test_invalid_result_factory_rejected_before_model_load(
    monkeypatch,
):

    def factory(path):
        pytest.fail("Model must not load.")

    monkeypatch.setattr(
        sop_runtime.SopRetrievalService,
        "from_existing_index",
        staticmethod(factory),
    )

    with pytest.raises(TypeError):
        asyncio.run(
            sop_runtime.build_sop_rag_provider(
                "test-index",
                failover=unavailable_generation,
                result_factory=None,
            )
        )


@pytest.fixture(autouse=True)
def _select_r4c_for_existing_runtime_tests(monkeypatch):
    """Keep existing persistent-index tests explicit."""
    monkeypatch.setenv("SOP_RETRIEVER_MODE", "R4C")
