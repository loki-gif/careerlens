import json
from unittest.mock import Mock

import pytest

from src.dynamic_requirement_extraction import concept, validate
from src.evaluate import evaluate
from src.provider import ExtractionError, Groq, RateLimited
from src.rate_limits import RetryPolicy, recovery, seconds
from src.schemas import Priority, Source


@pytest.fixture
def network(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "fixture")
    conn = Mock()
    monkeypatch.setattr("src.provider.http.client.HTTPSConnection", lambda *a, **k: conn)
    sleep = Mock()
    monkeypatch.setattr("src.provider.time.sleep", sleep)
    monkeypatch.setattr("src.provider.time.monotonic", lambda: 0)
    monkeypatch.setattr("src.rate_limits.random.uniform", lambda a, b: 1.25)
    return conn, sleep


def response(status, **headers):
    obj = Mock(status=status)
    obj.getheader.side_effect = headers.get
    obj.read.return_value = json.dumps({"choices": [{"finish_reason": "stop",
        "message": {"content": '{"requirements":[]}'}}]})
    return obj


@pytest.mark.parametrize("raw,want", [
    ("2m59.56s", 179.56), ("7.66s", 7.66), ("200ms", .2),
    ("1h2m3s", 3723), ("-5", None), ("nan", None), ("1m?", None), ("", None)])
def test_reset(raw, want):
    assert seconds(raw) == want


def test_headers(network):
    conn, sleep = network
    conn.getresponse.side_effect = [
        response(429, **{"Retry-After": "3", "x-ratelimit-remaining-tokens": "0",
                         "x-ratelimit-reset-tokens": "7.66s", "private": "ignored"}),
        response(429, **{"Retry-After": "4.2"}), response(200)]
    provider = Groq()
    provider.extract({1: "Required: SQLite"})
    assert [call.args[0] for call in sleep.call_args_list] == [7.66, 4.2]
    assert "private" not in str(provider.events) and "fixture" not in str(provider.events)
    assert recovery({"reset_requests": 123, "remaining_requests": 12}) == 0


def test_invalid_header_jitter_and_budget(network):
    conn, sleep = network
    conn.getresponse.return_value = response(429, **{"Retry-After": "-1"})
    with pytest.raises(RateLimited):
        Groq(RetryPolicy(6, 30, 4)).extract({1: "Rust"})
    assert [call.args[0] for call in sleep.call_args_list] == [1.25, 2.5]
    assert conn.request.call_count == 3


@pytest.mark.parametrize("status,headers", [
    (429, {"Retry-After": "61"}), (429, {"x-ratelimit-remaining-requests": "0"}),
    (401, {}), (403, {}), (400, {})])
def test_stop(network, status, headers):
    conn, sleep = network
    conn.getresponse.return_value = response(status, **headers)
    with pytest.raises(ExtractionError):
        Groq().extract({1: "Go"})
    assert conn.request.call_count == 1
    sleep.assert_not_called()


@pytest.mark.parametrize("options", [dict(max_retries=-1), dict(budget=float("nan")), dict(max_delay=-1)])
def test_bounds(options):
    with pytest.raises(ValueError):
        RetryPolicy(**options)


def test_checkpoint(network, tmp_path, monkeypatch):
    conn, sleep = network
    file = tmp_path / "trial.json"
    conn.getresponse.side_effect = [response(200), response(429)]
    result = evaluate("dynamic", policy=RetryPolicy(0), output=file, request_delay=4)
    assert result["reliability"]["deferred"] == 14
    assert result["reliability"]["rate_limit_failures"] == 1
    assert result["conditional"]["expected"] == 3
    assert result["counts"]["expected"] == 44
    sleep.assert_called_once_with(4)
    assert "fixture" not in file.read_text()
    conn.getresponse.side_effect = None
    conn.getresponse.return_value = response(200)
    again = evaluate("dynamic", output=file, resume=True, retry_failed=True)
    assert conn.request.call_count == 16
    assert again["reliability"]["attempts"] == 16 and again["reliability"]["successful"] == 15
    evaluate("dynamic", output=file, resume=True, retry_failed=True)
    assert conn.request.call_count == 16
    with pytest.raises(FileExistsError):
        evaluate("dynamic", output=file)
    with pytest.raises(ValueError, match="Incompatible"):
        evaluate("dynamic", output=file, resume=True, dataset="holdout")
    monkeypatch.setenv("GROQ_MODEL", "other")
    with pytest.raises(ValueError, match="Incompatible"):
        evaluate("dynamic", output=file, resume=True)


def test_interrupt(network, tmp_path):
    conn, _ = network
    file = tmp_path / "interrupted.json"
    conn.getresponse.side_effect = [response(200), KeyboardInterrupt()]
    with pytest.raises(KeyboardInterrupt):
        evaluate("dynamic", output=file)
    assert json.loads(file.read_text())["rows"][0]["status"] == "accepted"
    conn.getresponse.side_effect = None
    conn.getresponse.return_value = response(200)
    evaluate("dynamic", output=file, resume=True)
    assert conn.request.call_count == 16


def test_conditional_and_detail(network, monkeypatch):
    def extract(self, lines):
        if lines.get(2) != "SQL":
            raise ExtractionError("timeout")
        return {"requirements": [selection("SQL", line=2)]}
    monkeypatch.setattr(Groq, "extract", extract)
    report = evaluate("dynamic")
    assert report["conditional"] == {"expected": 3, "precision": 1, "recall": .33333, "f1": .5}
    assert report["recall"] == round(1/44, 5)
    assert report["proficiency_accuracy"] is report["duration_accuracy"] is None
    assert report["counts"]["compounds"] == 4


def selection(text, **extra):
    return dict({"skills": [text], "category": "TECHNICAL_SKILL", "priority": "REQUIRED",
                 "duration": None, "proficiency": None, "relationship": "SINGLE", "line": 1}, **extra)


@pytest.mark.parametrize("term,expected", [
    ("Docker experience", "docker"), ("Knowledge of SQL", "sql"),
    ("Experience with Python", "python"), ("Familiarity with Postgres", "postgresql"),
    ("Incident response experience", "incident response"), ("SQL joins", "sql joins"),
    ("AWS certification", "aws certification"), ("User experience", "user experience"),
    ("Professional experience", "professional experience"), ("Experience", "experience")])
def test_concept(term, expected):
    assert concept(term) == expected


@pytest.mark.parametrize("term,category,expected", [
    ("Excel", "TECHNICAL_SKILL", "TOOL_OR_PLATFORM"),
    ("MongoDB", "TECHNICAL_SKILL", "TOOL_OR_PLATFORM"),
    ("PostgreSQL", "TECHNICAL_SKILL", "TOOL_OR_PLATFORM"),
    ("PyTorch", "TOOL_OR_PLATFORM", "TECHNICAL_SKILL"),
    ("OrchidRuntime", "TOOL_OR_PLATFORM", "TOOL_OR_PLATFORM"),
    ("AWS certification", "CERTIFICATION", "CERTIFICATION")])
def test_taxonomy(term, category, expected):
    source = Source(term, 0, len(term), Priority.REQUIRED)
    assert validate(selection(term, category=category), {1: source}).category == expected


def test_qualifiers_and_group():
    def check(term, **kw):
        src = Source(term, 0, len(term), Priority.REQUIRED)
        return validate(selection(term, **kw), {1: src})
    item = check("Proficiency in JavaScript")
    assert item.text == "javascript" and item.proficiency == "Proficiency"
    item = check("Three years of Python experience", duration="Three years")
    assert item.duration == "Three years" and item.text == "python" and item.category == "EXPERIENCE"
    item = check("Tableau or Power BI", skills=["Tableau", "Power BI"], relationship="ANY_OF")
    assert item.category == "TOOL_OR_PLATFORM" and item.relationship == "ANY_OF"
    assert item.source_text == "Tableau or Power BI"


def test_daily_token_quota(network):
    conn, sleep = network
    limited = response(429)
    limited.read.return_value = json.dumps({"error": {"message": "tokens per day private marker"}})
    conn.getresponse.return_value = limited
    provider = Groq()
    with pytest.raises(RateLimited, match="tokens per day"):
        provider.extract({1: "Rust"})
    sleep.assert_not_called()
    assert "private marker" not in str(provider.events)


def test_no_early_resume(network, tmp_path, monkeypatch):
    conn, sleep = network
    monkeypatch.setattr("src.benchmark.time.time", lambda: 500)
    conn.getresponse.return_value = response(429, **{"Retry-After": "300"})
    file = tmp_path / "test.json"
    evaluate("dynamic", output=file)
    result = evaluate("dynamic", output=file, resume=True, retry_failed=True)
    assert result["reliability"]["deferred"] == 15
    assert conn.request.call_count == 1
    sleep.assert_not_called()


def test_private_data_stays_local(network):
    from src.analysis_service import analyze_texts
    from src.config import AnalysisConfig
    conn, _ = network
    conn.getresponse.return_value = response(200)
    analyze_texts("Built private candidate evidence.", "Python\ncontact test@example.org",
                  config=AnalysisConfig(extraction_mode="dynamic"))
    body = json.loads(conn.request.call_args.args[2])
    assert json.loads(body["messages"][1]["content"]) == {"1": "Python"}


def test_duration_without_named_skill():
    assert concept("Three years of experience") == "three years of experience"
