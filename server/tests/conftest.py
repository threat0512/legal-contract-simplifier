"""Pytest fixtures for server unit and integration tests.

This file provides simple, dependency-light fixtures for unit tests and a
fallback Flask app/client fixture for integration tests. The Flask app
fixture will try to import your application factory (recommended) and if
not present will fall back to a minimal Flask app so integration tests can
still run basic request/response checks.

Add or extend fixtures here as your test suite grows.
"""

from __future__ import annotations

import time
from typing import Any

import pytest


class DummyNltk:
    """Tiny tokenizer used in unit tests to avoid pulling in NLTK itself."""

    def tokenize_words(self, text: str) -> list[str]:
        return [t for t in text.split() if t]


@pytest.fixture
def dummy_nltk() -> DummyNltk:
    """Return a minimal tokenizer for unit tests."""
    return DummyNltk()


@pytest.fixture
def mock_minio_service() -> Any:
    """Return a simple in-memory MinIO-like mock with the small API used in tests.

    Methods implemented: `put_object(object_name, data, content_type=None)`,
    `get_object(object_name)`, `generate_object_name(base_name)` and a
    `client` object exposing `presigned_get_object(bucket, object_name, expires)`.
    """

    storage: dict[str, bytes] = {}

    class MockClient:
        def presigned_get_object(self, bucket: str, object_name: str, expires: int = 3600) -> str:
            # Simple deterministic fake URL
            return f"https://minio.local/{bucket}/{object_name}?sig=fake"

    class MockMinio:
        bucket_name = "test-bucket"
        client = MockClient()

        def put_object(self, object_name: str, data: bytes, content_type: str | None = None):
            storage[object_name] = data

        def get_object(self, object_name: str) -> bytes:
            if object_name not in storage:
                raise FileNotFoundError(object_name)
            return storage[object_name]

        def generate_object_name(self, base_name: str) -> str:
            # Keep it simple and stable for tests
            ts = int(time.time() * 1000)
            return f"{ts}_{base_name}"

    return MockMinio()


@pytest.fixture
def example_pdf_bytes() -> bytes:
    """Return a tiny placeholder bytes object that stands in for a PDF file in unit tests.

    Note: This is NOT a real PDF. For tests that need to exercise PyMuPDF parsing,
    provide a real PDF fixture or mock out PyMuPDF calls.
    """
    return b"%PDF-FAKE\n%placeholder\n"


@pytest.fixture(scope="session")
def flask_app():
    """Provide a Flask app for integration tests.

    Behavior:
    - Try to import `create_app` from the project's `app` package and call it.
    - If not available, fall back to a minimal Flask application.
    - If Flask is not installed, skip integration tests.
    """
    try:
        # Prefer the project's app factory if present
        from app import create_app  # type: ignore

        application = create_app()
    except Exception:
        # Fall back to a minimal Flask app so integration-style tests can run
        try:
            from flask import Flask

            application = Flask(__name__)
            application.config["TESTING"] = True
        except Exception:
            pytest.skip(
                "Flask not installed and project app factory not found; skipping integration tests"
            )

    # Provide app context for session-scoped tests
    with application.app_context():
        yield application


@pytest.fixture
def client(flask_app):
    """Return a Flask test client for integration tests."""
    return flask_app.test_client()


@pytest.fixture
def promptlab_model_registry():
    """Return the default Prompt Lab model registry."""
    from app.ai.promptlab_models import PromptLabModelRegistry

    return PromptLabModelRegistry.default()


@pytest.fixture
def agent_registry():
    """Return the default agent registry."""
    from app.ai.agents import AgentRegistry

    return AgentRegistry.default()


@pytest.fixture
def prompt_registry():
    """Return the default prompt registry."""
    from app.ai.prompts import PromptRegistry

    return PromptRegistry.default()


@pytest.fixture
def fake_ollama_client():
    """
    Very simple fake Ollama client.
    """
    from types import SimpleNamespace

    calls = []

    def chat(model, messages, temperature=0.7, max_tokens=1024):
        calls.append(
            {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
        )
        return "This is a test analysis."

    return SimpleNamespace(chat=chat, calls=calls)


@pytest.fixture
def promptlab_service(
    fake_ollama_client, promptlab_model_registry, prompt_registry, agent_registry
):
    """Create a PromptLabService with simple fake client and real registries."""
    from app.service.promptlab_service import PromptLabService

    return PromptLabService(
        ollama_client=fake_ollama_client,
        model_registry=promptlab_model_registry,
        prompt_registry=prompt_registry,
        agent_registry=agent_registry,
    )
