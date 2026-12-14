"""Phase 3.1 offline checks with synthetic input only."""
import json
from unittest.mock import Mock

import pytest

from src.cli import main
from src.evaluate import attempt, evaluate
from src.extraction import extract_job
from src.provider import ExtractionError, Groq
from src.schemas import Extraction, JobRequirement, Priority, Source


def selection(term, line=1, **extra):
    return dict({"skills": [term], "line": line, "category": "TECHNICAL_SKILL",
                 "priority": "UNSPECIFIED", "relationship": "SINGLE",
                 "duration": None, "proficiency": None}, **extra)


def test_unicode_qualification():
    job = "• Minimum qualifications—\n2–4 years of Elixir"
    provider = Mock()
    provider.extract.return_value = {"requirements": [
        selection("Elixir", 2, duration="2–4 years", category="EXPERIENCE")]}
    items, _ = extract_job(job, "dynamic", provider)
    assert items[0].priority == "REQUIRED"
    assert items[0].duration == "2–4 years"


@pytest.mark.parametrize("rows,status,n", [
    ([selection("Elixir")], "accepted", 1),
    ([selection("Elixir"), selection("Erlang")], "partial", 1),
    ([selection("Erlang")], "rejected", 0),
])
def test_outcomes(monkeypatch, rows, status, n):
    monkeypatch.setattr(Groq, "extract", lambda *_: {"requirements": rows})
    items, detail = attempt("Elixir", "dynamic")
    assert detail["status"] == status and len(items) == n
    if status != "accepted":
        assert "ungrounded term" in detail["warnings"][-1]


@pytest.mark.parametrize("fallback", [True, False])
def test_failures_excluded(monkeypatch, fallback):
    def extract(*args):
        if not fallback:
            raise ExtractionError("timeout")
        return [JobRequirement("R1", "sql", Priority.REQUIRED)], Extraction("dynamic", fallback=True)

    monkeypatch.setenv("GROQ_API_KEY", "fixture")
    monkeypatch.setattr("src.evaluate.extract_job", extract)
    report = evaluate("dynamic")
    assert report["statuses"] == {"fallback" if fallback else "failed": 15}
    assert report["counts"]["predicted"] == 0
    assert report["counts"]["failures"] == 15
    assert report["counts"]["expected"] == 44 and report["recall"] == 0


def test_unmatched_reference_coverage(monkeypatch):
    def extract(job, *_):
        if not job.startswith("Required skills:\nSQL\n"):
            return [], Extraction("curated")
        source = Source("SQL", 17, 20, Priority.REQUIRED)
        return [JobRequirement("1", "SQL", Priority.REQUIRED, skills=("sql",), sources=(source,)),
                JobRequirement("2", "Unknown", Priority.REQUIRED, skills=("unknown",))], Extraction("curated")

    monkeypatch.setattr("src.evaluate.extract_job", extract)
    report = evaluate("curated")
    assert report["grounding_accuracy"] == 1
    assert report["valid_source_rate"] == .5


def test_usage_allowlist(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "fixture")
    conn = Mock()
    monkeypatch.setattr("src.provider.http.client.HTTPSConnection", lambda *a, **kw: conn)
    response = conn.getresponse.return_value
    response.status = 200
    response.read.return_value = json.dumps({
        "usage": {"total_tokens": 20, "other": "ignored"},
        "choices": [{"finish_reason": "stop", "message": {"content": '{"requirements":[]}'}}]})
    assert attempt("Elixir", "dynamic")[1]["usage"] == {"total_tokens": 20}


def test_cli_modes(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    resume, job = tmp_path / "resume.txt", tmp_path / "job.txt"
    resume.write_text("Skills")
    job.write_text("Python")
    args = ["--resume", str(resume), "--job", str(job), "--format", "json", "--extraction-mode"]
    for mode in ("auto", "curated"):
        assert main(args + [mode]) == 0
        info = json.loads(capsys.readouterr().out)["metadata"]["extraction"]
        assert info["requested_mode"] == mode and info["method"] == "curated"
        assert info["fallback"] == (mode == "auto")
    assert main(args + ["dynamic"]) == 1
    assert "missing" in capsys.readouterr().err
    monkeypatch.setattr(Groq, "extract", lambda *_: {"requirements": [selection("Python")]})
    assert main(args + ["dynamic"]) == 0
    info = json.loads(capsys.readouterr().out)["metadata"]["extraction"]
    assert info["method"] == "dynamic" and not info["fallback"]
