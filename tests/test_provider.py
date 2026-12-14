import json
import os
from unittest.mock import Mock

import pytest

from src.extraction import extract_job
from src.provider import ExtractionError, Groq


@pytest.fixture
def connection(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "fixture")
    monkeypatch.setenv("GROQ_MODEL", "fixture-model")
    factory = Mock()
    monkeypatch.setattr("src.provider.http.client.HTTPSConnection", factory)
    monkeypatch.setattr("src.provider.time.sleep", Mock())
    return factory.return_value


@pytest.mark.parametrize("status, message, attempts", [
    (401, "authentication", 1), (429, "rate limit", 3), (503, "unavailable", 3),
    (None, "timeout", 3), (400, "rejected", 1)])
def test_failure(connection, status, message, attempts):
    if status:
        connection.getresponse.return_value.status = status
    else:
        connection.getresponse.side_effect = TimeoutError()
    with pytest.raises(ExtractionError, match=message):
        Groq().extract({1: "Docker"})
    assert connection.request.call_count == attempts
    assert connection.close.call_count == attempts


def test_invalid_json(connection):
    response = connection.getresponse.return_value
    response.status = 200
    response.read.return_value = b"{"
    with pytest.raises(ExtractionError, match="Malformed"):
        Groq().extract({1: "Docker"})


def test_strict_request(connection):
    response = connection.getresponse.return_value
    response.status = 200
    response.read.return_value = json.dumps({"choices": [{"finish_reason": "stop",
        "message": {"content": json.dumps({"requirements": []})}}]})
    assert Groq().extract({1: "Benefits"}) == {"requirements": []}
    body = json.loads(connection.request.call_args.args[2])
    assert body["response_format"]["json_schema"]["strict"]
    assert "tools" not in body and body["model"] == "fixture-model"
    assert [m["role"] for m in body["messages"]] == ["system", "user"]


@pytest.mark.skipif(os.getenv("CAREERLENS_LIVE") != "1" or not os.getenv("GROQ_API_KEY"),
                    reason="Explicit opt-in and Groq credentials required")
def test_live_synthetic():
    items, meta = extract_job("Required skills:\nDocker", "dynamic")
    assert meta.method == "dynamic" and any(item.text == "docker" for item in items)
