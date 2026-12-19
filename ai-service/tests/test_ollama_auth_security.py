"""Regression coverage for Ollama endpoint security policy."""

import httpx
import pytest

from app.services.ollama_auth import (
    build_ollama_auth,
    build_ollama_connection,
)


USER = "synthetic-test-user"
PASSWORD = "synthetic-test-password"
REMOTE = "https://ollama.example.invalid"


AUDIT_CASES = [
    ("URL-01", "http://127.0.0.1:11434", None, None, True),
    ("URL-02", "http://localhost:11434", None, None, True),
    ("URL-03", "http://[::1]:11434", None, None, True),
    ("URL-04", REMOTE, USER, PASSWORD, True),
    ("URL-05", REMOTE + "/", USER, PASSWORD, True),
    ("URL-06", "http://ollama.example.invalid", USER, PASSWORD, False),
    ("URL-07", REMOTE, None, None, False),
    ("URL-08", REMOTE, USER, None, False),
    ("URL-09", "https://user:pass@ollama.example.invalid", USER, PASSWORD, False),
    ("URL-10", REMOTE + "?x=1", USER, PASSWORD, False),
    ("URL-11", REMOTE + "#fragment", USER, PASSWORD, False),
    ("URL-12", REMOTE + "?", USER, PASSWORD, False),
    ("URL-13", REMOTE + "#", USER, PASSWORD, False),
    ("URL-14", REMOTE + "/api", USER, PASSWORD, False),
    ("URL-15", " " + REMOTE + " ", USER, PASSWORD, False),
    ("URL-16", REMOTE + "\n", USER, PASSWORD, False),
    ("URL-17", REMOTE + "\t", USER, PASSWORD, False),
    ("URL-18", REMOTE + "\\path", USER, PASSWORD, False),
    ("URL-19", REMOTE + ":99999", USER, PASSWORD, False),
    ("URL-20", REMOTE + ":abc", USER, PASSWORD, False),
    ("URL-21", REMOTE, "test:user", PASSWORD, False),
    ("URL-22", REMOTE, USER + "\n", PASSWORD, False),
    ("URL-23", REMOTE, USER, PASSWORD + "\n", False),
    ("URL-24", "http://127.0.0.1:11434", USER, PASSWORD, False),
    ("URL-25", "https://127.0.0.1:11434", USER, PASSWORD, True),
    ("URL-26", "https://@ollama.example.invalid", USER, PASSWORD, False),
    ("URL-27", "http://127.0.0.1:11434", " ", " ", False),
    ("URL-28", REMOTE + ":0", USER, PASSWORD, False),
]


@pytest.mark.parametrize(
    "case_id,url,username,password,accepted",
    AUDIT_CASES,
    ids=[case[0] for case in AUDIT_CASES],
)
def test_original_url_security_audit(
    case_id,
    url,
    username,
    password,
    accepted,
):
    if not accepted:
        with pytest.raises(ValueError):
            build_ollama_connection(url, username, password)

        with pytest.raises(ValueError):
            build_ollama_auth(url, username, password)

        return

    origin, auth = build_ollama_connection(
        url,
        username,
        password,
    )

    parsed = httpx.URL(origin)

    assert parsed.scheme in {"http", "https"}
    assert parsed.path == "/"
    assert not parsed.query
    assert not parsed.fragment

    compatibility_auth = build_ollama_auth(
        url,
        username,
        password,
    )

    if username is None:
        assert auth is None
        assert compatibility_auth is None
    else:
        assert isinstance(auth, httpx.BasicAuth)
        assert isinstance(compatibility_auth, httpx.BasicAuth)


@pytest.mark.parametrize(
    "url,expected,authenticated",
    [
        (
            "http://127.0.0.1:11434/",
            "http://127.0.0.1:11434",
            False,
        ),
        (
            "http://localhost:11434/",
            "http://localhost:11434",
            False,
        ),
        (
            "http://[::1]:11434/",
            "http://[::1]:11434",
            False,
        ),
        (
            REMOTE,
            REMOTE,
            True,
        ),
        (
            REMOTE + "/",
            REMOTE,
            True,
        ),
        (
            REMOTE + ":8443/",
            REMOTE + ":8443",
            True,
        ),
    ],
    ids=[
        "CANON-01-ipv4",
        "CANON-02-localhost",
        "CANON-03-ipv6",
        "CANON-04-https",
        "CANON-05-trailing-slash",
        "CANON-06-custom-port",
    ],
)
def test_canonical_origin(url, expected, authenticated):
    username = USER if authenticated else None
    password = PASSWORD if authenticated else None

    origin, auth = build_ollama_connection(
        url,
        username,
        password,
    )

    assert origin == expected

    for path in ("/api/generate", "/api/tags"):
        request_url = httpx.URL(origin + path)

        assert request_url.path == path
        assert request_url.host == httpx.URL(expected).host
        assert request_url.scheme == httpx.URL(expected).scheme
        assert request_url.port == httpx.URL(expected).port
        assert not request_url.query
        assert not request_url.fragment

    assert isinstance(auth, httpx.BasicAuth) == authenticated


@pytest.mark.parametrize(
    "url,username,password",
    [
        (None, USER, PASSWORD),
        ("", USER, PASSWORD),
        (REMOTE + ":", USER, PASSWORD),
        (REMOTE + "//", USER, PASSWORD),
        (REMOTE + "/%2e", USER, PASSWORD),
        ("https://%65xample.invalid", USER, PASSWORD),
        (REMOTE + "\x00", USER, PASSWORD),
        (REMOTE + "\x7f", USER, PASSWORD),
        (REMOTE, " " + USER, PASSWORD),
        (REMOTE, USER, PASSWORD + " "),
        (REMOTE, USER, PASSWORD + "\u00e9"),
        (REMOTE, 123, PASSWORD),
    ],
    ids=[
        "EXTRA-01-none-url",
        "EXTRA-02-empty-url",
        "EXTRA-03-empty-port",
        "EXTRA-04-double-slash",
        "EXTRA-05-encoded-path",
        "EXTRA-06-encoded-host",
        "EXTRA-07-null-character",
        "EXTRA-08-delete-character",
        "EXTRA-09-username-whitespace",
        "EXTRA-10-password-whitespace",
        "EXTRA-11-non-ascii-credential",
        "EXTRA-12-invalid-credential-type",
    ],
)
def test_additional_invalid_configuration(
    url,
    username,
    password,
):
    with pytest.raises(ValueError) as error:
        build_ollama_connection(
            url,
            username,
            password,
        )

    message = str(error.value)

    assert USER not in message
    assert PASSWORD not in message
    assert "ollama.example.invalid" not in message
