"""Offline regression tests for safe, actionable AI provider errors."""

import io
import json
import urllib.error

import pytest

from app.analysis import ai_review


def _http_error(status, payload):
    return urllib.error.HTTPError(
        ai_review.RESPONSES_URL,
        status,
        "provider error",
        {},
        io.BytesIO(json.dumps(payload).encode("utf-8")),
    )


@pytest.mark.parametrize(
    ("status", "provider_code"),
    [
        (400, "invalid_json_schema"),
        (401, "invalid_api_key"),
        (429, "insufficient_quota"),
    ],
)
def test_provider_http_status_and_code_are_visible_but_message_hidden(
    monkeypatch, status, provider_code
):
    def fake_urlopen(*args, **kwargs):
        raise _http_error(status, {
            "error": {
                "code": provider_code,
                "message": "PRIVATE PROVIDER DETAILS THAT MUST NOT LEAK",
            }
        })

    monkeypatch.setattr(ai_review.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(ai_review.AIProviderError) as error:
        ai_review._send_openai_request({"model": "gpt-4.1-mini"}, "SECRET_TEST_KEY")

    message = str(error.value)
    assert f"HTTP {status}" in message
    assert provider_code in message
    assert "PRIVATE" not in message
    assert "SECRET_TEST_KEY" not in message


def test_malicious_upstream_code_is_not_reflected(monkeypatch):
    def fake_urlopen(*args, **kwargs):
        raise _http_error(400, {"error": {"code": "secret\nkey=bad"}})

    monkeypatch.setattr(ai_review.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(ai_review.AIProviderError) as error:
        ai_review._send_openai_request({"model": "gpt-4.1-mini"}, "SECRET")
    assert "error_code=unknown" in str(error.value)
    assert "secret" not in str(error.value)


def test_incomplete_response_reports_token_limit():
    with pytest.raises(ai_review.AIProviderError, match="max_output_tokens"):
        ai_review._extract_review_body({
            "status": "incomplete",
            "incomplete_details": {"reason": "max_output_tokens"},
        })


def test_network_failure_does_not_expose_secrets(monkeypatch):
    def fake_urlopen(*args, **kwargs):
        raise urllib.error.URLError("PRIVATE KEY IN INTERNAL MESSAGE")

    monkeypatch.setattr(ai_review.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(ai_review.AIProviderError) as error:
        ai_review._send_openai_request({"model": "gpt-4.1-mini"}, "SECRET")
    assert str(error.value) == "OpenAI network request failed"
