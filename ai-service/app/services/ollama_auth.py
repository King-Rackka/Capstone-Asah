"""Authentication policy for local and remote Ollama."""

from urllib.parse import urlsplit

import httpx


_LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}


def _invalid_url_character(value: str) -> bool:
    return any(
        char.isspace()
        or ord(char) < 32
        or ord(char) == 127
        for char in value
    )


def _credential_present(value: str | None) -> bool:
    if value is None or value == "":
        return False

    if not isinstance(value, str):
        raise ValueError("Invalid Ollama authentication configuration.")

    if (
        not value.strip()
        or value != value.strip()
        or any(ord(char) < 32 or ord(char) > 126 for char in value)
    ):
        raise ValueError("Invalid Ollama authentication configuration.")

    return True


def build_ollama_connection(
    url: str,
    username: str | None,
    password: str | None,
) -> tuple[str, httpx.BasicAuth | None]:
    """Return a validated origin and its authentication policy."""

    if (
        not isinstance(url, str)
        or not url
        or not url.isascii()
        or _invalid_url_character(url)
        or any(char in url for char in ("?", "#", "\\"))
    ):
        raise ValueError("Invalid Ollama endpoint.")

    try:
        parsed = urlsplit(url)
        host = parsed.hostname
        port = parsed.port

        endpoint = httpx.URL(url)

    except (TypeError, ValueError, httpx.InvalidURL):
        raise ValueError("Invalid Ollama endpoint.") from None

    if (
        parsed.scheme not in {"http", "https"}
        or not host
        or parsed.username is not None
        or parsed.password is not None
        or "@" in parsed.netloc
        or "%" in parsed.netloc
        or parsed.netloc.endswith(":")
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
        or port == 0
        or endpoint.scheme != parsed.scheme
        or endpoint.host.lower() != host.lower()
        or endpoint.path != "/"
        or endpoint.query
        or endpoint.fragment
    ):
        raise ValueError("Invalid Ollama endpoint.")

    origin = str(endpoint).rstrip("/")

    local = host.lower() in _LOOPBACK_HOSTS

    user_present = _credential_present(username)
    password_present = _credential_present(password)

    if user_present != password_present:
        raise ValueError(
            "Incomplete Ollama authentication configuration."
        )

    if not user_present:
        if local:
            return origin, None

        raise ValueError(
            "Remote Ollama requires authentication."
        )

    if endpoint.scheme != "https":
        raise ValueError(
            "Ollama credentials require HTTPS."
        )

    if ":" in username:
        raise ValueError(
            "Invalid Ollama authentication username."
        )

    return origin, httpx.BasicAuth(username, password)


def build_ollama_auth(
    url: str,
    username: str | None,
    password: str | None,
) -> httpx.BasicAuth | None:
    """Compatibility helper for authentication-only callers."""

    _, auth = build_ollama_connection(url, username, password)
    return auth
