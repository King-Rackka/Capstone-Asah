import asyncio
from unittest.mock import AsyncMock, patch

import pytest

import chromadb
from fastapi.testclient import TestClient

from app.main import app
from app.services import gemini_service, ollama_service


client = TestClient(app)


def test_root():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "MFC AI Service is running"
    }


def test_swagger():
    response = client.get("/docs")

    assert response.status_code == 200


def test_gemini_service(monkeypatch):
    monkeypatch.setattr(
        gemini_service, "GEMINI_API_KEY", "dummy-key"
    )
    monkeypatch.setattr(
        gemini_service, "GEMINI_MODEL", "dummy-model"
    )

    with patch.object(gemini_service.genai, "Client") as mock_client:
        instance = (
            mock_client.return_value.aio
            .__aenter__.return_value
        )

        instance.models.generate_content = AsyncMock()
        instance.models.generate_content.return_value.text = (
            "Jawaban Gemini berhasil"
        )

        result = gemini_service.generate_response(
            "Pertanyaan dummy"
        )

        assert result == "Jawaban Gemini berhasil"

        instance.models.generate_content.assert_awaited_once()


def test_gemini_timeout(monkeypatch):
    monkeypatch.setattr(
        gemini_service, "GEMINI_API_KEY", "dummy-key"
    )
    monkeypatch.setattr(
        gemini_service, "GEMINI_MODEL", "dummy-model"
    )
    monkeypatch.setattr(
        gemini_service, "GEMINI_TIMEOUT_SECONDS", 1
    )

    cancelled = False

    async def slow_response(*args, **kwargs):
        nonlocal cancelled

        try:
            await asyncio.sleep(5)
        except asyncio.CancelledError:
            cancelled = True
            raise

    with patch.object(gemini_service.genai, "Client") as mock_client:
        instance = (
            mock_client.return_value.aio
            .__aenter__.return_value
        )

        instance.models.generate_content = AsyncMock(
            side_effect=slow_response
        )

        with pytest.raises(TimeoutError):
            gemini_service.generate_response(
                "Simulasi respons lambat"
            )

        assert cancelled is True
        instance.models.generate_content.assert_awaited_once()


def test_ollama_service(monkeypatch):
    monkeypatch.setattr(
        ollama_service,
        "OLLAMA_URL",
        "http://localhost:11434",
    )
    monkeypatch.setattr(
        ollama_service,
        "OLLAMA_MODEL",
        "qwen3:4b-instruct",
    )
    monkeypatch.setattr(
        ollama_service,
        "SLM_TIMEOUT_SECONDS",
        8,
    )

    mock_response = ollama_service.httpx.Response(
        status_code=200,
        json={
            "response": "Jawaban Ollama berhasil"
        },
        request=ollama_service.httpx.Request(
            "POST",
            "http://localhost:11434/api/generate",
        ),
    )

    with patch.object(
        ollama_service.httpx,
        "AsyncClient",
    ) as mock_client:
        instance = (
            mock_client.return_value
            .__aenter__.return_value
        )

        instance.post = AsyncMock(
            return_value=mock_response
        )

        result = ollama_service.generate_response(
            "Pertanyaan dummy"
        )

        assert result == "Jawaban Ollama berhasil"

        instance.post.assert_awaited_once()


def test_chromadb(tmp_path):
    chroma_client = chromadb.PersistentClient(
        path=str(tmp_path / "chroma_test")
    )

    collection = chroma_client.get_or_create_collection(
        name="test_collection",
        embedding_function=None,
    )

    collection.add(
        ids=["doc_001", "doc_002"],
        documents=["Penyimpanan ayam", "Pencatatan stok"],
        embeddings=[[1.0, 0.0], [0.0, 1.0]],
    )

    assert collection.count() == 2

    results = collection.query(
        query_embeddings=[[1.0, 0.0]],
        n_results=1,
    )

    assert results["ids"][0][0] == "doc_001"