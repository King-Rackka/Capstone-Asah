
from urllib.parse import urlsplit

import httpx


def normalize_backend_url(backend_url: str) -> str:

    url = backend_url.strip().rstrip("/")

    if not url:
        raise ValueError("BACKEND_URL belum tersedia")

    parsed = urlsplit(url)

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("BACKEND_URL tidak valid")

    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Format BACKEND_URL tidak valid")

    if parsed.path not in ("", "/api/v1"):
        raise ValueError("Path BACKEND_URL tidak valid")

    if not url.endswith("/api/v1"):
        url = f"{url}/api/v1"

    return f"{url}/"


def create_backend_client(
    backend_url: str,
    internal_service_token: str,
    timeout_ms: int = 2000,
    *,
    transport: httpx.AsyncBaseTransport | None = None
) -> httpx.AsyncClient:

    base_url = normalize_backend_url(backend_url)

    token = internal_service_token.strip()

    if not token:
        raise ValueError("INTERNAL_SERVICE_TOKEN belum tersedia")

    if timeout_ms <= 0:
        raise ValueError("Timeout backend harus lebih dari 0")

    return httpx.AsyncClient(
        base_url=base_url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json"
        },
        timeout=httpx.Timeout(timeout_ms / 1000),
        follow_redirects=False,
        transport=transport
    )
