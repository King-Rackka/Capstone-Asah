"""Environment-based R3/R4C startup selection tests."""

import asyncio
import json

from types import SimpleNamespace

import pytest

from app.services import sop_runtime
from app.services.sop_bm25_service import SopBM25RetrievalService


ENV = "SOP_RETRIEVER_MODE"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, "R3"),
        ("", "R3"),
        ("   ", "R3"),
        ("R3", "R3"),
        ("r3", "R3"),
        (" R3 ", "R3"),
        ("R4C", "R4C"),
        ("r4c", "R4C"),
    ],
)
def test_mode_resolution(monkeypatch, value, expected):
    if value is None:
        monkeypatch.delenv(ENV, raising=False)
    else:
        monkeypatch.setenv(ENV, value)

    assert sop_runtime.resolve_retriever_mode() == expected


@pytest.mark.parametrize("value", ["R2", "AUTO", "invalid"])
def test_invalid_mode(monkeypatch, value):
    monkeypatch.setenv(ENV, value)

    with pytest.raises(ValueError, match="SOP_RETRIEVER_MODE"):
        sop_runtime.resolve_retriever_mode()


def result_factory(**kwargs):
    return SimpleNamespace(**kwargs)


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


@pytest.mark.parametrize("mode", [None, "", "   ", "R3"])
def test_r3_skips_dense_initialization(monkeypatch, mode):
    if mode is None:
        monkeypatch.delenv(ENV, raising=False)
    else:
        monkeypatch.setenv(ENV, mode)

    def forbidden_index(*args, **kwargs):
        pytest.fail("R3 must not initialize R4C.")

    monkeypatch.setattr(
        sop_runtime.SopRetrievalService,
        "from_existing_index",
        staticmethod(forbidden_index),
    )

    generation_calls = []

    async def generation(prompt, *, validator):
        generation_calls.append(prompt)

        return await unavailable_generation(
            prompt,
            validator=validator,
        )

    async def run():
        provider = await sop_runtime.build_sop_rag_provider(
            None,
            failover=generation,
            result_factory=result_factory,
        )

        assert generation_calls == []

        assert await provider.answer(
            "Bagaimana prosedur menutup toko?"
        ) is None

        assert len(generation_calls) == 1

    asyncio.run(run())


def test_r4c_preserves_existing_index_route(monkeypatch):
    monkeypatch.setenv(ENV, "R4C")

    # Substitute the expensive retriever in this unit test.
    fake_retrieval = SopBM25RetrievalService.from_documents()

    calls = []

    def factory(path):
        calls.append(path)
        return fake_retrieval

    def forbidden_bm25(*args, **kwargs):
        pytest.fail("R4C must not select the R3 factory.")

    monkeypatch.setattr(
        sop_runtime.SopRetrievalService,
        "from_existing_index",
        staticmethod(factory),
    )

    monkeypatch.setattr(
        sop_runtime.SopBM25RetrievalService,
        "from_documents",
        staticmethod(forbidden_bm25),
    )

    async def run():
        await sop_runtime.build_sop_rag_provider(
            "test-index",
            failover=unavailable_generation,
            result_factory=result_factory,
        )

    asyncio.run(run())

    assert calls == ["test-index"]


def test_r4c_requires_index_path(monkeypatch):
    monkeypatch.setenv(ENV, "R4C")

    with pytest.raises(ValueError, match="index path"):
        asyncio.run(
            sop_runtime.build_sop_rag_provider(
                None,
                failover=unavailable_generation,
                result_factory=result_factory,
            )
        )


def test_invalid_mode_stops_before_initialization(monkeypatch):
    monkeypatch.setenv(ENV, "INVALID")

    def forbidden(*args, **kwargs):
        pytest.fail("Invalid mode must not initialize retrieval.")

    monkeypatch.setattr(
        sop_runtime.SopBM25RetrievalService,
        "from_documents",
        staticmethod(forbidden),
    )

    monkeypatch.setattr(
        sop_runtime.SopRetrievalService,
        "from_existing_index",
        staticmethod(forbidden),
    )

    with pytest.raises(ValueError, match="SOP_RETRIEVER_MODE"):
        asyncio.run(
            sop_runtime.build_sop_rag_provider(
                "test-index",
                failover=unavailable_generation,
                result_factory=result_factory,
            )
        )
