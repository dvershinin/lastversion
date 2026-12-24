"""Tests for OpenAI changelog generation."""

import json
import logging
from unittest import mock

import pytest

from lastversion import ai


@pytest.fixture(autouse=True)
def openai_env(monkeypatch):
    """Set a dummy API key and clear any model override."""
    monkeypatch.setenv("LASTVERSION_OPENAI_API_KEY", "test-key")
    monkeypatch.delenv("LASTVERSION_OPENAI_MODEL", raising=False)


def _response(status_code, bullets=None, text=""):
    """Build a fake OpenAI response.

    Args:
        status_code (int): HTTP status code.
        bullets (list): Bullets to return as the completion.
        text (str): Raw response body.

    Returns:
        mock.Mock: Object mimicking `requests.Response`.
    """
    response = mock.Mock(status_code=status_code, text=text)
    response.json.return_value = {"choices": [{"message": {"content": json.dumps({"bullets": bullets})}}]}
    return response


def _generate(response):
    """Generate a changelog against a fake response.

    Args:
        response (mock.Mock): Response to return from the API.

    Returns:
        tuple: Generated bullets and the request body that was sent.
    """
    with mock.patch.object(ai.requests, "post", return_value=response) as post:
        result = ai.generate_changelog("Fixed a crash", {"repo": "a/b"})
    return result, post.call_args[1]["json"]


def test_default_model_request():
    """The default model is sent with reasoning off, so temperature is accepted."""
    result, body = _generate(_response(200, ["- Fix crash"]))
    assert result == ["Fix crash"]
    assert body["model"] == "gpt-6-luna"
    assert body["reasoning_effort"] == "none"
    assert body["temperature"] == 0.0
    assert body["max_completion_tokens"] == 600
    assert "max_tokens" not in body


def test_older_model_override_omits_reasoning_effort(monkeypatch):
    """Models without reasoning reject `reasoning_effort`, so it is not sent."""
    monkeypatch.setenv("LASTVERSION_OPENAI_MODEL", "gpt-4o-mini")
    _, body = _generate(_response(200, ["Fix crash"]))
    assert body["model"] == "gpt-4o-mini"
    assert "reasoning_effort" not in body


def test_api_error_is_logged(caplog):
    """A rejected request returns None and logs the reason."""
    with caplog.at_level(logging.ERROR, logger="lastversion.ai"):
        result, _ = _generate(_response(404, text="model_not_found"))
    assert result is None
    assert "HTTP 404" in caplog.text
    assert "model_not_found" in caplog.text
