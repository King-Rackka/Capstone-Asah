import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

# Backend-to-AI service authentication
AI_SERVICE_TOKEN = (
    os.getenv("AI_SERVICE_TOKEN") or ""
).strip()

# Gemini configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")
GEMINI_TIMEOUT_SECONDS = int(
    (os.getenv("GEMINI_TIMEOUT_SECONDS") or "").strip() or "8"
)

# Ollama configuration
OLLAMA_URL = os.getenv("OLLAMA_URL")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL")
OLLAMA_AUTH_USERNAME = os.getenv("OLLAMA_AUTH_USERNAME")
OLLAMA_AUTH_PASSWORD = os.getenv("OLLAMA_AUTH_PASSWORD")
SLM_TIMEOUT_SECONDS = int(
    (os.getenv("SLM_TIMEOUT_SECONDS") or "").strip() or "8"
)

# ChromaDB configuration
CHROMA_PATH = BASE_DIR / (
    (os.getenv("CHROMA_PATH") or "").strip() or "./chroma_db"
)
