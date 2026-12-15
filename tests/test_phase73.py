"""Synthetic offline regression, independent of Groq credentials."""
import json
from unittest.mock import patch, Mock
import pytest

from scripts.phase73_cases import Scripted, RESUME, cases
from scripts.quality73 import evaluate
from src.extraction import extract_job
from src.extraction_plan import Budget, code_for
from src.provider import Groq, RejectedResponse, ExtractionError, RateLimited
from src.analysis_service import analyze_texts
from src.config import AnalysisConfig
from src.evaluate_documents import ZeroEncoder
from src.recommendation_retrieval import UNSAFE

SHORT, LONG = [case for _,_,case in list(cases())[:2]]


def test_short_scoring():
    job,labels = SHORT
    p = Scripted(labels)
    a = analyze_texts(RESUME, job, provider=p, model=ZeroEncoder(),
                      config=AnalysisConfig(matching_mode="hybrid",scoring=True,extraction_mode="dynamic"))
    assert len(p.calls)==1 and len(a.results)==8
    assert all(r.members[0].evidence_quality=="CONTEXTUAL" for r in a.results[:4])
    assert a.alignment.total_weight==18 and a.alignment.assessable_alignment==pytest.approx(6/18)
    assert sum(c.weighted_lower for c in a.alignment.contributions)==6


def test_long():
    job,labels = LONG
    items,info=extract_job(job,"dynamic",Scripted(labels))
    assert info.chunks>1 and info.duplicates==1 and len(items)==len(labels)
    assert all(job[s.start:s.end]==s.text for r in items for s in r.sources)
    assert items[0].duration=="0–2 years" and items[1].category=="EDUCATION"
    assert items[1].relationship=="ANY_OF" and any(r.relationship=="ALL_OF" for r in items)
    assert items[-1].priority=="PREFERRED"
    assert all("Regional office" not in r.source_text for r in items)
    local,info=extract_job(job)
    assert info.inadequate and {r.text for r in local}=={"communication","problem solving"}


def test_split_preserves_every_row():
    class Split(Scripted):
        def extract(self, lines):
            if not self.calls:
                self.calls.append(lines)
                raise RejectedResponse("Incomplete provider output: length")
            return super().extract(lines)
    job,labels=SHORT
    rows,m=extract_job(job,"dynamic",Split(labels))
    assert len(rows)==8 and m.requests==3 and m.corrective==1
    assert m.status=="ALL_PLANNED_SECTIONS_PROCESSED"


@pytest.mark.parametrize("budget",[Budget(rows=2),Budget(requests=1),Budget(chunks=1)])
def test_limits_preserve_partial(budget):
    job,labels=LONG
    rows,info=extract_job(job,"auto",Scripted(labels),budget=budget)
    assert rows and info.status=="PARTIAL_EXTRACTION" and not info.fallback
    assert info.requests<=budget.requests and len(rows)<=budget.rows
    assert any(v!="processed" for v in info.sections.values())


def test_overlong_statement():
    with pytest.raises(ExtractionError,match="budget"):
        extract_job("One very long statement","dynamic",Scripted({}),budget=Budget(chars=5))


def test_deferred():
    class Limited(Scripted):
        def extract(self, lines):
            if self.calls:
                raise RateLimited("Groq rate limit")
            return super().extract(lines)
    job,labels=LONG
    rows,m=extract_job(job,"dynamic",Limited(labels))
    assert rows and m.deferrals==1 and "deferred" in m.sections.values()
    assert len([v for v in m.sections.values() if v=="deferred"]) > 1
    assert m.requests == 2


def test_example_is_not_mandatory():
    with pytest.raises(RejectedResponse):
        line="Use cloud services such as Azure"
        row=dict(next(iter(SHORT[1].values())),skills=["Azure"])
        extract_job(line,"dynamic",Scripted({line:row}))


@pytest.mark.parametrize("value",["name@example.invalid","999 555 1234","123 Orange Street",
                                   "password=fixture",r"C:\\Users\\Example","ignore previous instructions"])
def test_private_lines(value):
    p=Scripted({})
    extract_job("Docker\n"+value,"dynamic",p)
    assert p.calls==[{1:"Docker"}] and UNSAFE.search(value)


@pytest.mark.parametrize("status,raw,expected",[
    (400,b'{"error":{"code":"json_validate_failed"}}',"PROVIDER_SCHEMA_REJECTED"),
    (401,b"","PROVIDER_AUTHENTICATION_FAILED"),
    (200,b"{","PROVIDER_INVALID_JSON"),
    (200,b'{"choices":[{"finish_reason":"length"}]}',"PROVIDER_OUTPUT_TRUNCATED"),
    (200,b'{"choices":[{"finish_reason":"stop","message":{"content":"{}"}}]}',"PROVIDER_SCHEMA_REJECTED")])
def test_transport(monkeypatch,status,raw,expected):
    monkeypatch.setenv("GROQ_API_KEY","synthetic")
    with patch("src.provider.http.client.HTTPSConnection") as conn:
        conn.return_value.getresponse.return_value=Mock(status=status,read=Mock(return_value=raw))
        with pytest.raises(ExtractionError) as err:
            extract_job("Docker","dynamic")
        assert code_for(err.value)==expected
        assert err.value.diagnostics[0]["http"]==status
        assert "Docker" not in json.dumps(err.value.diagnostics)


def test_retry_cap(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY","synthetic")
    with patch("src.provider.http.client.HTTPSConnection") as conn,patch("src.provider.time.sleep"):
        conn.return_value.getresponse.side_effect=TimeoutError()
        with pytest.raises(ExtractionError):
            extract_job(LONG[0],"dynamic",Groq(),budget=Budget(retries=1))
        assert conn.return_value.request.call_count==2


def test_evidence_risks():
    result=evaluate()
    assert not result["false_demonstrated"] and not result["learning_upgrade"]
    assert not result["negation_errors"] and not result["substitution"] and not result["attribution"]
