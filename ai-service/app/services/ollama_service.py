import httpx

from app.config import (
    OLLAMA_URL,
    OLLAMA_MODEL,
    SLM_TIMEOUT_SECONDS,
)


def generate_response(prompt: str) -> str:
    if not OLLAMA_URL:
        raise ValueError("Ollama URL belum tersedia")

    if not OLLAMA_MODEL:
        raise ValueError("Model Ollama belum ditentukan")

    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "keep_alive": "5m",
        "options": {
            "num_ctx": 4096,
            "num_predict": 128,
            "temperature": 0.3,
        },
    }

    with httpx.Client(
        timeout=SLM_TIMEOUT_SECONDS
    ) as client:
        response = client.post(
            f"{OLLAMA_URL.rstrip('/')}/api/generate",
            json=payload,
        )

        response.raise_for_status()

        result = response.json()
        answer = result.get("response", "").strip()

        if not answer:
            raise RuntimeError("Respons Ollama kosong")

        return answer